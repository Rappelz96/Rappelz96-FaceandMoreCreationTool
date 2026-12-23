"""Read public GitHub releases without blocking the GUI thread."""
import hashlib
import json
import os
import tempfile
import uuid
import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

from packaging.version import InvalidVersion, Version

_TEXT = json.loads(Path(__file__).with_name('update_messages.json').read_text(encoding='utf-8'))


def update_text(language, key):
    return _TEXT.get(language, {}).get(key, _TEXT['en'].get(key, key))


class UpdateError(Exception):
    pass


CHECK_INTERVAL = 12 * 3600          # seconds between two automatic checks


def stored_check(cfg):
    """The last successful check for the chosen repository and channel, or None."""
    last = cfg.get('update_last_check')
    if (not isinstance(last, dict) or not isinstance(last.get('time'), (int, float))
            or not isinstance(last.get('result'), dict)
            or last.get('repository') != cfg.get('update_repository', '').strip()
            or last.get('beta') != bool(cfg.get('update_prereleases', False))):
        return None
    return last


def check_due(cfg, now):
    last = stored_check(cfg)
    # a time in the future means the clock was changed: check again
    return last is None or not 0 <= now - last['time'] < CHECK_INTERVAL


def remember_check(cfg, result, now):
    cfg['update_last_check'] = {'time': now, 'repository': cfg.get('update_repository', '').strip(),
                                'beta': bool(cfg.get('update_prereleases', False)), 'result': result}


def pending_release(cfg, current):
    """The release found by the last check if it is still newer than the installed version."""
    last = stored_check(cfg)
    if not last or last['result'].get('state') != 'available':
        return None
    try:
        newer = version_number(last['result'].get('version', '')) > version_number(current)
    except (InvalidVersion, TypeError):
        return None
    return last['result'] if newer else None


def repository_name(value):
    value = value.strip().rstrip('/')
    if value.startswith('https://'):
        parsed = urlsplit(value)
        if parsed.netloc.casefold() != 'github.com' or parsed.query or parsed.fragment:
            raise ValueError('Expected a github.com repository')
        value = parsed.path.lstrip('/')
    if value.endswith('.git'):
        value = value[:-4]
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}', value):
        raise ValueError('Expected OWNER/REPOSITORY')
    return value


def version_number(value):
    return Version(re.sub(r'\s+', '', value).removeprefix('v'))


def check_release(repository, current, include_prereleases=True, opener=urlopen):
    repo = repository_name(repository)
    installed = version_number(current)
    request = Request(f'https://api.github.com/repos/{repo}/releases?per_page=100',
                      headers={'Accept': 'application/vnd.github+json',
                               'User-Agent': 'FaceForge-Update-Check',
                               'X-GitHub-Api-Version': '2022-11-28'})
    try:
        with opener(request, timeout=8) as response:
            content = response.read(2 * 1024**2 + 1)
        if len(content) > 2 * 1024**2:
            raise UpdateError('response_too_large')
        data = json.loads(content)
    except HTTPError as ex:
        raise UpdateError('repository_missing' if ex.code == 404 else
                          'rate_limit' if ex.code in (403, 429) else 'network') from ex
    except (OSError, URLError, ValueError) as ex:
        raise UpdateError('network') from ex
    if not isinstance(data, list):
        raise UpdateError('network')
    releases = []
    for release in data:
        if not isinstance(release, dict) or release.get('draft'):
            continue
        tag = release.get('tag_name', '')
        if not isinstance(tag, str):
            continue
        try:
            parsed = version_number(tag)
        except InvalidVersion:
            continue
        if not include_prereleases and (release.get('prerelease') or parsed.is_prerelease):
            continue
        releases.append((parsed, tag, release))
    if not releases:
        return {'state': 'empty'}
    latest, tag, release = max(releases, key=lambda item: (item[0], item[1]))
    asset = next((candidate for candidate in release.get('assets', []) or []
                  if isinstance(candidate, dict) and isinstance(candidate.get('name'), str)
                  and candidate['name'].lower().endswith('-update.zip')
                  and release_asset(candidate.get('browser_download_url'), repo)), None)
    manifest = next((candidate for candidate in release.get('assets', []) or []
                     if isinstance(candidate, dict) and isinstance(candidate.get('name'), str)
                     and candidate['name'].lower().endswith('-update-manifest.json')
                     and release_asset(candidate.get('browser_download_url'), repo)
                     and re.fullmatch(r'sha256:[0-9a-f]{64}', candidate.get('digest') or '')), None)
    return {'state': 'available' if latest > installed else 'current', 'version': tag,
            'url': f'https://github.com/{repo}/releases/tag/{quote(tag, safe="")}',
            'asset': asset['browser_download_url'] if asset else None,
            'filename': asset['name'] if asset else None,
            'digest': asset.get('digest') if asset else None,
            'manifest_asset': manifest['browser_download_url'] if manifest else None,
            'manifest_digest': manifest['digest'] if manifest else None,
            'notes': str(release.get('body') or '')[:12000]}

def release_asset(url, repository):
    if not isinstance(url, str):
        return False
    parsed = urlsplit(url)
    return (parsed.scheme == 'https' and parsed.netloc.casefold() == 'github.com'
            and parsed.path.casefold().startswith('/' + repository.casefold() + '/releases/download/')
            and not parsed.query and not parsed.fragment)


def windows_downloads():
    import ctypes
    from ctypes import wintypes
    folder = (ctypes.c_ubyte * 16).from_buffer_copy(
        uuid.UUID('374DE290-123F-4565-9164-39C4925E467B').bytes_le)
    pointer = ctypes.c_void_p()
    shell = ctypes.windll.shell32
    shell.SHGetKnownFolderPath.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.HANDLE,
                                           ctypes.POINTER(ctypes.c_void_p)]
    if shell.SHGetKnownFolderPath(ctypes.byref(folder), 0, None, ctypes.byref(pointer)) != 0:
        return None
    try:
        return Path(ctypes.wstring_at(pointer))
    finally:
        ctypes.windll.ole32.CoTaskMemFree(pointer)


def download_folder(preferred=None, *, home=None, environment=None, windows=None, lookup=None):
    home = Path(home) if home is not None else Path.home()
    environment = os.environ if environment is None else environment
    windows = os.name == 'nt' if windows is None else windows
    candidates = [Path(preferred).expanduser()] if preferred else []
    if windows:
        try:
            path = (lookup or windows_downloads)()
            if path:
                candidates.append(Path(path))
        except (OSError, AttributeError):
            pass
    else:
        config = Path(environment.get('XDG_CONFIG_HOME') or home / '.config') / 'user-dirs.dirs'
        try:
            text = config.read_text(encoding='utf-8')
            match = re.search(r'^XDG_DOWNLOAD_DIR="([^"]+)"$', text, re.MULTILINE)
            if match:
                candidates.append(Path(match[1].replace('$HOME', str(home))))
        except (OSError, UnicodeError):
            pass
    candidates.extend((home / 'Downloads', home))
    return next((path.resolve() for path in candidates if path.is_dir()), home)


def download_release(result, destination, repository, cancelled=lambda: False, opener=urlopen):
    from .update_installer import MAX_BYTES, InstallerError
    url = result.get('asset')
    name = result.get('filename')
    if not release_asset(url, repository_name(repository)) or not isinstance(name, str) or not re.fullmatch(
            r'[A-Za-z0-9._-]+-Update\.zip', name, re.IGNORECASE):
        raise InstallerError('invalid')
    destination = Path(destination)
    request = Request(url, headers={'User-Agent': 'FaceForge-Updater'})
    with tempfile.NamedTemporaryFile(dir=destination, suffix='.part', delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with opener(request, timeout=30) as response, temporary.open('wb') as stream:
            final = urlsplit(response.geturl())
            if final.scheme != 'https' or final.netloc.casefold() not in {
                'github.com', 'release-assets.githubusercontent.com', 'objects.githubusercontent.com'
            }:
                raise InstallerError('invalid', 'GitHub download redirect')
            total = 0
            digest = hashlib.sha256()
            while chunk := response.read(1024**2):
                if cancelled():
                    raise InstallerError('cancelled')
                total += len(chunk)
                if total > MAX_BYTES:
                    raise InstallerError('invalid', 'download size')
                stream.write(chunk)
                digest.update(chunk)
        declared = result.get('digest')
        if isinstance(declared, str) and declared.startswith('sha256:') and declared[7:] != digest.hexdigest():
            raise InstallerError('invalid', 'GitHub archive digest')
        target = destination / name
        if target.exists():
            target = destination / (uuid.uuid4().hex[:8] + '-' + name)
        os.replace(temporary, target)
        return target
    finally:
        temporary.unlink(missing_ok=True)


def download_selective(result, destination, repository, root, cancelled=lambda: False, opener=urlopen):
    """Use a release manifest when offered, otherwise retain the public ZIP path.

    Reconstruct a normal verified update ZIP locally from matching installed files
    and SHA-256-verified source files at the release tag.
    """
    from zipfile import ZipFile, ZIP_DEFLATED
    from .update_installer import (InstallerError, MAX_BYTES, MAX_JSON, MANIFEST, app_version,
                                   compare_files, manifest_data, inside, version)
    repo = repository_name(repository)
    manifest_url = result.get('manifest_asset')
    if not manifest_url:
        return download_release(result, destination, repo, cancelled, opener)
    digest = result.get('manifest_digest')
    if not release_asset(manifest_url, repo) or not re.fullmatch(r'sha256:[0-9a-f]{64}', digest or ''):
        raise InstallerError('invalid', 'release manifest')
    root = Path(root).resolve()
    name = result.get('filename')
    if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9._-]+-Update\.zip', name, re.I):
        raise InstallerError('invalid', 'update filename')

    def fetch(url, limit, hosts):
        if cancelled():
            raise InstallerError('cancelled')
        request = Request(url, headers={'User-Agent': 'FaceForge-Updater'})
        with opener(request, timeout=30) as response:
            final = urlsplit(response.geturl())
            if final.scheme != 'https' or final.netloc.casefold() not in hosts:
                raise InstallerError('invalid', 'download redirect')
            content = bytearray()
            while block := response.read(1024 * 1024):
                if cancelled():
                    raise InstallerError('cancelled')
                content.extend(block)
                if len(content) > limit:
                    raise InstallerError('invalid', 'download size')
            return bytes(content)

    raw = fetch(manifest_url, MAX_JSON, {'github.com', 'release-assets.githubusercontent.com', 'objects.githubusercontent.com'})
    if hashlib.sha256(raw).hexdigest() != digest[7:]:
        raise InstallerError('invalid', 'release manifest digest')
    data = manifest_data(json.loads(raw), app_version(root / 'FaceForge.pyw'))
    if version(data['version']) != version(result['version']):
        raise InstallerError('invalid', 'release manifest version')
    comparison = compare_files(root, data['files'], cancelled)
    unchanged = set(comparison['unchanged'])
    destination = Path(destination)
    with tempfile.NamedTemporaryFile(dir=destination, suffix='.part', delete=False) as handle:
        temporary = Path(handle.name)
    try:
        total = 0
        with ZipFile(temporary, 'w', compression=ZIP_DEFLATED) as archive:
            archive.writestr(MANIFEST, raw)
            for path, expected in data['files'].items():
                if cancelled():
                    raise InstallerError('cancelled')
                if path in unchanged:
                    content = inside(root, path).read_bytes()
                else:
                    tag = quote(result['version'], safe='')
                    source = f'https://raw.githubusercontent.com/{repo}/{tag}/{quote(path, safe="/")}'
                    content = fetch(source, min(MAX_JSON, MAX_BYTES - total), {'raw.githubusercontent.com'})
                total += len(content)
                if total > MAX_BYTES or hashlib.sha256(content).hexdigest() != expected:
                    raise InstallerError('invalid', path)
                archive.writestr(path, content)
        target = destination / name
        if target.exists():
            target = destination / (uuid.uuid4().hex[:8] + '-' + name)
        os.replace(temporary, target)
        return target
    finally:
        temporary.unlink(missing_ok=True)

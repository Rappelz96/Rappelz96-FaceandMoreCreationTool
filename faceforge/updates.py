"""Read public GitHub releases without blocking the GUI thread."""
import json
import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

from packaging.version import InvalidVersion, Version

_TEXT = json.loads(Path(__file__).with_name('update_messages.json').read_text(encoding='utf-8'))


def update_text(language, key):
    return _TEXT.get(language, _TEXT['en'])[key]


class UpdateError(Exception):
    pass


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
        releases.append((parsed, tag))
    if not releases:
        return {'state': 'empty'}
    latest, tag = max(releases)
    return {'state': 'available' if latest > installed else 'current', 'version': tag,
            'url': f'https://github.com/{repo}/releases/tag/{quote(tag, safe="")}'}

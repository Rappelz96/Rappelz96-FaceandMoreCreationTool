"""Portable teams of FaceForge projects using the existing project archive format."""
import json
import os
from pathlib import Path
import shutil
import stat
from tempfile import TemporaryDirectory
import uuid
from zipfile import ZIP_STORED, ZipFile

from .editor import write_json
from .projects import LIMIT, MANIFEST_LIMIT, Project, hash_file, identifier

FORMAT = 1
METADATA = 'team.json'
MAX_MEMBERS = 512


def team_name(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 160 or any(ord(char) < 32 for char in value):
        raise ValueError('invalid team name')
    return value.strip()


def member_path(project_id):
    return f'projects/{identifier(project_id)}.ffproject'


def export_team(projects, name, destination):
    name = team_name(name)
    projects = tuple(projects)
    destination = Path(destination).resolve()
    if not 1 <= len(projects) <= MAX_MEMBERS:
        raise ValueError('invalid team size')
    if any(destination.is_relative_to(project.path.resolve()) for project in projects):
        raise ValueError('team destination is inside a member project')
    with TemporaryDirectory(prefix='.team-export-', dir=destination.parent) as scratch:
        staging = Path(scratch)
        partial = staging / 'team.ffteam'
        members = {}
        total = 0
        with ZipFile(partial, 'w', compression=ZIP_STORED) as archive:
            for project in projects:
                path = member_path(project.read()['id'])
                if path in members:
                    raise ValueError('duplicate project in team')
                nested = staging / 'member.ffproject'
                project.export(nested)
                total += nested.stat().st_size
                if total > LIMIT - MANIFEST_LIMIT:
                    raise ValueError('team archive exceeds size limit')
                members[path] = hash_file(nested)
                archive.write(nested, path)
                nested.unlink()
            archive.writestr(METADATA, json.dumps({'format': FORMAT, 'name': name, 'members': members},
                                                  ensure_ascii=False))
        os.replace(partial, destination)
    return destination


def import_team(parent, source):
    """Validate all members in staging before exposing a new team folder."""
    parent = Path(parent).resolve()
    parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.team-import-', dir=parent) as scratch, ZipFile(source) as archive:
        scratch = Path(scratch)
        files = archive.infolist()
        names = {entry.filename for entry in files}
        if (not 2 <= len(files) <= MAX_MEMBERS + 1 or len(names) != len(files) or METADATA not in names
                or sum(entry.file_size for entry in files) > LIMIT
                or any(entry.is_dir() or stat.S_ISLNK(entry.external_attr >> 16) for entry in files)):
            raise ValueError('invalid team archive entries')
        if archive.getinfo(METADATA).file_size > MANIFEST_LIMIT:
            raise ValueError('team manifest exceeds size limit')
        metadata = json.loads(archive.read(METADATA))
        if not isinstance(metadata, dict) or type(metadata.get('format')) is not int or metadata['format'] != FORMAT:
            raise ValueError('unsupported team format')
        name = team_name(metadata.get('name'))
        members = metadata.get('members')
        if not isinstance(members, dict) or set(members) != names - {METADATA}:
            raise ValueError('team manifest does not match archive')
        team_id = uuid.uuid4().hex
        team = scratch / team_id
        team.mkdir()
        imported = []
        expanded = 0
        nested = scratch / 'member.ffproject'
        for path, digest in members.items():
            source_id = Path(path).stem
            if path != member_path(source_id):
                raise ValueError('invalid team member path')
            with archive.open(path) as member, nested.open('xb') as target:
                shutil.copyfileobj(member, target, 1024 * 1024)
            if hash_file(nested) != digest:
                raise ValueError('team member SHA-256: ' + source_id)
            with ZipFile(nested) as project_archive:
                expanded += sum(entry.file_size for entry in project_archive.infolist())
            if expanded > LIMIT:
                raise ValueError('expanded team exceeds size limit')
            project = Project.import_archive(team, nested)
            imported.append(project.path.name)
            nested.unlink()
        write_json(team / METADATA, {'format': FORMAT, 'name': name, 'members': imported})
        destination = parent / team_id
        team.rename(destination)
        return destination

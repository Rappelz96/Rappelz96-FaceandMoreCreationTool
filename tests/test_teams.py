import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from faceforge.projects import Project
from faceforge.teams import METADATA, export_team, import_team


class TeamTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.originals = self.root / 'originals'
        self.originals.mkdir()
        self.destination = self.root / 'imports'
        self.archive = self.root / 'team.ffteam'
        self.projects = [Project.create(self.originals, name=name, player=name, player_id=pid,
                                        category='Düsseldorf') for name, pid in
                         [('Émile Laurent', '202744'), ('Marek Nowak', '203302')]]
        for project in self.projects:
            player = project.read()['player_id']
            asset = self.root / f'{player}.bin'
            asset.write_bytes(player.encode())
            digest = project.put(asset, f'out/{player}/#Win/face.fpk')
            state = project.read()
            state['files'][f'out/{player}/#Win/face.fpk'] = digest
            project.save(state)
            project.checkpoint('version', 'Before transfer')
        export_team(self.projects, 'Düsseldorf', self.archive)

    def test_roundtrip_reassigns_identities_and_keeps_members(self):
        imported = import_team(self.destination, self.archive)
        team = json.loads((imported / METADATA).read_text(encoding='utf-8'))
        self.assertEqual(team['name'], 'Düsseldorf')
        self.assertEqual(len(team['members']), 2)
        for original, member in zip(self.projects, team['members']):
            transferred = Project(imported / member)
            before, after = original.read(), transferred.read()
            self.assertNotEqual(before['id'], after['id'])
            for key in ('name', 'player_id', 'files', 'category'):
                self.assertEqual(before[key], after[key])
            for relative, digest in before['files'].items():
                self.assertEqual(original.object_path(digest).read_bytes(),
                                 transferred.object_path(after['files'][relative]).read_bytes())
            self.assertEqual(transferred.checkpoints('version')[0]['name'], 'Before transfer')

    def test_bad_second_member_leaves_no_team_or_partial_import(self):
        broken = self.root / 'bad.ffteam'
        with ZipFile(self.archive) as source, ZipFile(broken, 'w') as destination:
            members = list(json.loads(source.read(METADATA))['members'])
            for entry in source.namelist():
                destination.writestr(entry, b'invalid' if entry == members[1] else source.read(entry))
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            import_team(self.destination, broken)
        self.assertEqual(list(self.destination.iterdir()), [])

    def test_unlisted_entry_and_duplicate_projects_are_rejected(self):
        with ZipFile(self.archive, 'a') as archive:
            archive.writestr('../outside', b'ignored')
        with self.assertRaises(ValueError):
            import_team(self.destination, self.archive)
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            export_team([self.projects[0], self.projects[0]], 'Duplicate', self.root / 'duplicate.ffteam')
        self.assertFalse((self.root / 'duplicate.ffteam').exists())

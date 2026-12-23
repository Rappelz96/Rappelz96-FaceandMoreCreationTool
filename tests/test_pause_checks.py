"""Batch pause and the miniface check."""
import tempfile
import threading
import unittest
from pathlib import Path

from faceforge.miniface_check import check
from faceforge.miniface_studio import miniface_path
from faceforge.pause import Gate


class PauseAndCheckTest(unittest.TestCase):
    def test_gate_waits_until_resumed_or_stopped(self):
        gate, stop, seen = Gate(), threading.Event(), []
        gate.wait(stop)                                   # not paused: returns at once
        self.assertTrue(gate.toggle())
        for release in (gate.toggle, stop.set):
            gate.paused.set()
            waiting = threading.Thread(target=gate.wait, args=(stop, lambda: seen.append(1), 0.01))
            waiting.start()
            waiting.join(0.1)
            self.assertTrue(waiting.is_alive())
            release()
            waiting.join(2)
            self.assertFalse(waiting.is_alive())
        self.assertEqual(seen, [1, 1])

    def test_missing_and_identical_minifaces(self):
        with tempfile.TemporaryDirectory() as folder:
            rows = [{'id': pid, 'out': folder} for pid in ('1', '2', '3', '4')]
            for pid, data in (('1', b'same'), ('2', b'same'), ('3', b'other')):
                path = miniface_path(folder, pid)
                Path(path).parent.mkdir(exist_ok=True)
                path.write_bytes(data)
            missing, same = check(rows)
        self.assertEqual([row['id'] for row in missing], ['4'])
        self.assertEqual([[row['id'] for row in group] for group in same], [['1', '2']])


if __name__ == '__main__':
    unittest.main()

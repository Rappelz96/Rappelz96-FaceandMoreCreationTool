import tkinter as tk
import unittest
from types import SimpleNamespace

from faceforge import performance

GIB = 1024**3


class PresetTests(unittest.TestCase):
    def test_hardware_classes(self):
        for hardware, expected in (((4, 16 * GIB, 8 * GIB, 1920), 'low'),
                                   ((8, 8 * GIB, 0, 1920), 'low'),
                                   ((8, 16 * GIB, 0, 1920), 'balanced'),
                                   ((16, 32 * GIB, 8 * GIB, 1366), 'balanced'),
                                   ((16, 32 * GIB, 8 * GIB, 2560), 'high'),
                                   ((8, 0, 0, 1920), 'balanced')):
            self.assertEqual(performance.pc_class(*hardware), expected, hardware)

    def test_automatic_preset_follows_the_pc_and_choices_are_kept(self):
        fresh = performance.with_preset(None, 'low')
        self.assertEqual((fresh['preset'], fresh['view_quality'], fresh['cache_mb']), ('auto', 'fast', 128))
        self.assertEqual(performance.with_preset(fresh, 'high')['view_quality'], 'best')
        manual = performance.with_preset(dict(fresh, preset='balanced'), 'high')
        self.assertEqual((manual['preset'], manual['view_quality']), ('balanced', 'balanced'))

    def test_settings_from_before_presets(self):
        untouched = performance.with_preset(dict(view_quality='best', cache_mb=256, mode='cpu'), 'balanced')
        self.assertEqual((untouched['preset'], untouched['view_quality'], untouched['mode']), ('auto', 'balanced', 'cpu'))
        changed = performance.with_preset(dict(view_quality='fast', cache_mb=1024), 'high')
        self.assertEqual((changed['preset'], changed['view_quality'], changed['cache_mb']), ('custom', 'fast', 1024))

    def test_detection_reads_this_pc_without_heavy_libraries(self):
        import subprocess, sys
        code = ('import sys; from faceforge import performance as p; print(p.detect_class(1920));'
                "print(any(m in sys.modules for m in ('cv2', 'onnxruntime')))")
        out = subprocess.run([sys.executable, '-B', '-c', code], capture_output=True, text=True, check=True).stdout.split()
        self.assertIn(out[0], performance.PRESETS)
        self.assertEqual(out[1], 'False')

    def test_settings_panel_preset_box(self):
        from faceforge.performance_ui import SettingsPanel
        try:
            window = tk.Tk()
        except tk.TclError:
            self.skipTest('no display')
        window.withdraw()
        try:
            app = SimpleNamespace(t=lambda key, **_: key, pc_class='balanced',
                                  cfg={'performance': performance.with_preset(None, 'balanced')})
            panel = SettingsPanel(window, app)
            self.assertEqual(panel.values()['preset'], 'auto')
            panel.preset.set('perf_preset_low')
            for widget in panel.winfo_children():
                if widget.winfo_class() == 'TCombobox' and str(widget.cget('textvariable')) == str(panel.preset):
                    widget.event_generate('<<ComboboxSelected>>')
            window.update()
            values = panel.values()
            self.assertEqual((values['preset'], values['view_quality'], values['cache_mb']), ('low', 'fast', 128))
            panel.variables['cache_mb'].set(999)
            self.assertEqual(panel.values()['preset'], 'custom')
        finally:
            window.destroy()


if __name__ == '__main__':
    unittest.main()

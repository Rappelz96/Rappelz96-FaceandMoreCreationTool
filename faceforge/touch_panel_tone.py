"""Touch-up panel with the skin-tone check in "Fix faults automatically".

faceforge/touch_panel.py must stay byte-identical to v0.51.0, because the
updaters of 0.50.0 to 0.51.0 refuse to replace a changed copy. Additions to
the panel therefore live here, in a subclass.
"""
from tkinter import messagebox

import numpy as np

from . import commands_more  # noqa: F401 (adds the 0.69 commands to commands.py before the panel uses them)
from .touch_panel import LOG, SKIN, TouchPanel as BasePanel

TONE_LIMIT = 2.0  # per cent of the skin that even_skin_tone would change


class TouchPanel(BasePanel):
    def auto_fix(self):
        """Look for faults that can be measured in the skin texture."""
        if not self.folder:
            return
        from pesfmt.ftex import Ftex
        from tools.touchup import speckle_mask
        source = self.folder.parent / '_original' / self.folder.name / (SKIN + '.ftex')
        patches = 0.0
        try:
            image = np.asarray(Ftex.read(source).image())
            count = int(speckle_mask(image).sum())
            try:
                from faceforge.hairmatch import reference_uvs
                from faceforge.skintone import even_skin_tone
                patches = even_skin_tone(image, reference_uvs(str(self.folder)))[1]['changed']
            except Exception:  # noqa: BLE001 (the head may not give reference points)
                LOG.info('skin tone check skipped', exc_info=True)
        except (OSError, ValueError) as error:
            messagebox.showerror(self.t('tp_auto'), str(error), parent=self.ws.win)
            return
        if count or patches >= TONE_LIMIT:
            self.auto = True
            self.record()
        parts = []
        if count:
            parts.append(self.t('tp_auto_found', n=count))
        if patches >= TONE_LIMIT:
            parts.append(self.t('tp_auto_tone'))
        self.note.configure(text=' '.join(parts) if parts else self.t('tp_auto_none'))

    def apply_command(self, name):
        """Commands that open a window or run a one-click function of the 3D workspace come first; the sliders and
        the rest are handled by the frozen base panel."""
        from . import commands, commands_more  # noqa: F401 (adds the 0.69 commands)
        if name in commands.ACTIONS:
            return getattr(self.ws, commands.ACTIONS[name])()
        return super().apply_command(name)

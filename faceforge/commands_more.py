"""More 3D-workspace commands (version 0.69), added to the command table of commands.py at import.

faceforge/commands.py itself stays as released in v0.50.0: the updaters of 0.50.0 to 0.51.0 refuse to replace a
changed copy of it ("unknown existing file"), so the additions live here."""
from . import commands

NEW = ('warmer', 'cooler', 'ears_bigger', 'mouth_wider', 'mouth_narrower', 'eyes_closer', 'eyes_apart',
       'match_skin', 'auto_fit', 'compare', 'hair_swap')
# commands that open a window or run a one-click function of the 3D workspace (method of the workspace)
ACTIONS = {'match_skin': 'open_skin_match', 'auto_fit': 'auto_fit', 'compare': 'open_photo_compare',
           'hair_swap': 'open_hair_swap'}
# command -> (slider, step)
STEPS = {'warmer': ('skin_warm', 2), 'cooler': ('skin_warm', -2), 'ears_bigger': ('ears', 2),
         'mouth_wider': ('mouth_width_mm', 1), 'mouth_narrower': ('mouth_width_mm', -1),
         'eyes_closer': ('eye_spacing_mm', -1), 'eyes_apart': ('eye_spacing_mm', 1)}

if NEW[0] not in commands.COMMANDS:
    commands.COMMANDS = tuple(commands.COMMANDS) + NEW
    commands.STEPS.update(STEPS)
commands.ACTIONS = ACTIONS

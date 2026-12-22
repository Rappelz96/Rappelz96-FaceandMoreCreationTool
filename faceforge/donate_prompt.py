"""A gentle donation reminder at program start: shown rarely, never on the first launches, switch-off in the dialog.

Settings keys (all optional, stored in settings.json): donate_prompt (True/False), donate_launches (counted starts),
donate_next (show again once the start count reaches this).  The program works the same whatever is chosen.
"""
FIRST_AT = 5          # not before the fifth start, so a new user knows the tool first
LATER_AFTER = 10      # "later": ask again after this many starts
SUPPORT_AFTER = 40    # after the donate button was clicked: leave the user alone for a long while


def count_launch(cfg):
    """Count this start; returns the new count."""
    cfg['donate_launches'] = int(cfg.get('donate_launches', 0) or 0) + 1
    return cfg['donate_launches']


def should_show(cfg):
    if not cfg.get('donate_prompt', True):
        return False
    return int(cfg.get('donate_launches', 0) or 0) >= int(cfg.get('donate_next', FIRST_AT) or FIRST_AT)


def answer(cfg, choice, never=False):
    """Apply the user's choice ('support' or 'later'); never=True switches the reminder off for good."""
    launches = int(cfg.get('donate_launches', 0) or 0)
    if never:
        cfg['donate_prompt'] = False
    cfg['donate_next'] = launches + (SUPPORT_AFTER if choice == 'support' else LATER_AFTER)
    return cfg

"""Guided path from photo to exported face: which steps are done and what comes next."""

# key, page of the sidebar that does the step
STEPS = (('setup', 'settings'), ('photos', 'editor'), ('build', 'editor'), ('refine', 'workspace'), ('export', 'export'))


def progress(setup_missing, photos, built, exported):
    """List of (key, page, done). Photos count as done once faces exist, refining once something was exported."""
    done = {'setup': not setup_missing, 'photos': photos > 0 or built > 0, 'build': built > 0,
            'refine': bool(exported), 'export': bool(exported)}
    return [(key, page, done[key]) for key, page in STEPS]


def next_step(steps):
    """First step that is not done, or None when everything is."""
    return next(((key, page) for key, page, done in steps if not done), None)

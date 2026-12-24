"""The hair editor's fields and rules: the donor list of the Hair Studio, filtered feature by feature.

Only features the library really knows are offered.  It picks among existing hairstyles; it cannot shape new hair."""
from .hair_suggest import category_of

FIELDS = dict(length=('bald', 'buzz', 'short', 'medium', 'long'), texture=('wavy', 'curly'),
              volume=('high_volume', 'normal'), front=('slick_back',), parting=('middle_part', 'side_part'),
              sides=('low_fade', 'fade', 'high_fade', 'undercut'), tied=('ponytail_bun', 'not_tied'))
_WITHOUT = dict(normal='high_volume', not_tied='ponytail_bun')       # values that mean "not that tag"


def locked(choices):
    """Fields that make no sense with the chosen length."""
    length = choices.get('length')
    if length == 'bald':
        return set(FIELDS) - {'length'}
    if length == 'buzz':
        return {'volume', 'tied'}
    return {'tied'} if length == 'short' else set()      # hair can only be tied from medium length on


def tags(record, preferences):
    return set(record['types']) | {category_of(record, preferences)[0]}


def fits(found, choices):
    return all(_WITHOUT[v] not in found if v in _WITHOUT else v in found for v in choices.values())


def counts(records, preferences, choices, field):
    """{value: how many of these hairstyles remain when it is chosen for the field}."""
    found = [tags(r, preferences) for r in records]
    result = {}
    for value in FIELDS[field]:
        wanted = dict(choices, **{field: value})
        wanted = {f: v for f, v in wanted.items() if v and f not in locked(wanted)}
        result[value] = sum(fits(t, wanted) for t in found)
    return result


def options(records, preferences, choices):
    """(choices that stay valid, {field: values that still lead to at least one hairstyle})."""
    found = [tags(r, preferences) for r in records]
    choices = {f: v for f, v in choices.items() if v and f not in locked(choices)}
    offered = {}
    for field in FIELDS:
        values = []
        if field not in locked(choices):
            for value in FIELDS[field]:
                wanted = dict(choices, **{field: value})
                wanted = {f: v for f, v in wanted.items() if f not in locked(wanted)}
                if any(fits(t, wanted) for t in found):
                    values.append(value)
        offered[field] = tuple(values)
    return choices, offered

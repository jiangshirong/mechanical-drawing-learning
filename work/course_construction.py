"""Reusable constructions for supplemental lessons in the unfolded views.

These coordinates use the intersection of the axes as origin: diagram x grows
right, y grows down. The miter has equation y=x. Authors decide the method,
which guides are necessary, and which actions to group into the same beat.
"""
from math import isclose


def projection(point, view):
    x, y, z = point
    return {'front': [-x, -z], 'top': [-x, y], 'side': [y, -z]}[view]


def third_projection(given):
    """Return the missing view, the point, and the actual construction strokes.

    Supply two labelled 2D points for the same spatial point. ``align`` transfers
    width, ``height`` transfers elevation, and ``depth``/``turn`` transfer depth
    via the miter. The strokes may collapse at an axis; use only the nonzero
    strokes needed in the chosen explanation.
    """
    front, top, side = 'front', 'top', 'side'
    checks = {
        frozenset((front, top)): (front, top, 0, side),
        frozenset((front, side)): (front, side, 1, top),
        frozenset((top, side)): (top, side, None, front),
    }
    key = frozenset(given)
    if key not in checks:
        raise ValueError('Supply exactly two of front, top and side')
    first, second, shared, missing = checks[key]
    p, q = list(given[first]), list(given[second])
    if shared is not None and not isclose(p[shared], q[shared], rel_tol=0, abs_tol=1e-6):
        raise ValueError(f'{first} and {second} projections do not align')
    if missing == side:
        result = [q[1], p[1]]
        miter = [q[1], q[1]]
        strokes = {'depth': [q, miter], 'turn': [miter, result], 'height': [p, result]}
    elif missing == top:
        result = [p[0], q[0]]
        miter = [q[0], q[0]]
        strokes = {'turn': [q, miter], 'depth': [miter, result], 'align': [p, result]}
    else:
        result = [p[0], q[1]]
        strokes = {'align': [p, result], 'height': [q, result]}
    return missing, result, strokes


def pose(visibility=1, draw=1):
    return {'visibility': float(visibility), 'draw': float(draw), 'move': [0, 0, 0], 'angle': 0.}


def ordered_frames(show, *, draw=None, hide_first=(), lead=.02):
    """Grow each stroke in order; show the remaining items after the last stroke."""
    if not show:
        return []
    draw = list(show if draw is None else draw)
    end = [key for key in show if key not in draw]
    frames = [{'at': 0., 'parts': {key: pose(0, 0) for key in show}}]
    start = .14 if hide_first else 0.
    if hide_first:
        frames.append({'at': start, 'parts': {key: pose(0) for key in hide_first}})
    slots = len(draw) + bool(end)
    for i, key in enumerate(draw):
        frames.extend([{'at': start + (1-start)*(i+lead)/slots, 'parts': {key: pose(1, 0)}},
                       {'at': start + (1-start)*(i+1)/slots, 'parts': {key: pose()}}])
    if end:
        frames.append({'at': 1., 'parts': {key: pose() for key in end}})
    return frames


def trace_stages(stages, draw, hide=(), final_hide=()):
    """Play successive small constructions within one teaching beat."""
    duration=[max(.48,sum(draw(k) for k in stage)*.29+.23) for stage in stages]
    total=sum(duration)+(.24 if hide else 0)+(.22 if final_hide else 0)
    elapsed=.24 if hide else 0
    frames=[{'at':0.,'parts':{k:pose(0,0) for stage in stages for k in stage}}]
    if hide: frames.append({'at':elapsed/total,'parts':{k:pose(0) for k in hide}})
    for stage,seconds in zip(stages,duration):
        for frame in ordered_frames(stage,draw=[k for k in stage if draw(k)]):
            frames.append({'at':(elapsed+frame['at']*seconds)/total,'parts':frame['parts']})
        elapsed+=seconds
    final={k:pose() for stage in stages for k in stage}
    final.update({k:pose(0) for k in (*hide,*final_hide)})
    return {'duration':total,'keyframes':frames,'parts':final}

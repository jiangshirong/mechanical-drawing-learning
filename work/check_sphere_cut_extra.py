"""Check the authored 2-42 views, including the two coincident hidden edges."""
import json
from hashlib import sha256
from math import isclose

from build_sphere_cut_extra import APP, CHAPTER, SOURCE, R, A, Z, FLOOR_R, WALL_R, END_D, SphereSlotLesson


lesson = SphereSlotLesson()
lesson.teach()
scene,task = lesson.exports()
chapter = json.loads(CHAPTER.read_text(encoding='utf8'))
assert scene == json.loads((APP/chapter['scenes'][scene['id']]).read_text(encoding='utf8'))
assert task == next(t for t in chapter['tasks'] if t['id']==task['id'])
assert sha256(SOURCE.read_bytes()).hexdigest() == scene['provenance']['sha256']
assert len(lesson.body.decompose()) == len(lesson.removed.decompose()) == 1
assert isclose(lesson.whole.volume(),lesson.body.volume()+lesson.removed.volume(),abs_tol=1e-7)
entities = scene['entities']


def stroke(key):
    return entities[key]['paths']['front'][0]


for i,sign in enumerate((-1,1)):
    for name in ('floor','wall'):
        key = f'result_top_{name}_{i}'
        world = entities[key]['world'][0]['points']
        assert stroke(key)['points'] == [lesson.t(x,-y) for x,y,_ in world]
        assert stroke(key)['style']=='solid'
        assert all(isclose(x*x+y*y+z*z,R*R,abs_tol=1e-8) for x,y,z in world)
        if name=='wall':
            assert all(x==sign*A and z>=Z-1e-9 for x,_,z in world)
        else:
            assert all(z==Z and abs(x)<=A+1e-9 for x,_,z in world)
    ledge = stroke(f'result_side_ledge_{i}')
    assert ledge['style']=='solid'
    assert ledge['points'] == [lesson.w(sign*FLOOR_R,Z),lesson.w(sign*END_D,Z)]
    assert stroke(f'result_side_outer_{i}')['points'][0] == lesson.w(sign*R,0)
    assert all(isclose(a,b,abs_tol=1e-8) for a,b in zip(
        stroke(f'result_side_outer_{i}')['points'][-1],ledge['points'][0]))

_,walls,seams = lesson.boundaries()
assert stroke('result_side_wall')['points'] == [lesson.w(-y,z) for _,y,z in walls[0]]
assert stroke('result_side_wall')['style']=='solid'
assert any(z==WALL_R for _,_,z in walls[0])
hidden = stroke('result_side_seam')
assert hidden['style']=='dashed'
for seam in seams:
    assert sorted(lesson.w(-y,z) for _,y,z in seam)==hidden['points']
    for x,y,z in seam:
        assert lesson.t(x,-y) in entities['top_corners']['dots']['front']
        assert lesson.w(-y,z) in entities['side_wall_ends']['dots']['front']
m0,m1 = stroke('miter')['points']
assert m0==lesson.f(R,0) and m1[0]-m0[0]==m1[1]-m0[1]
for key in entities:
    if entities[key]['initial'] or not key.endswith('_h') or key[:-2]+'_v' not in entities:continue
    start,m = stroke(key)['points']
    corner,end = stroke(key[:-2]+'_v')['points']
    assert start[1]==m[1] and m==corner and m[0]==end[0]
    assert isclose(m[0]-m0[0],m[1]-m0[1],abs_tol=1e-8)


def first_top(x,y):
    return lesson.body.ray_cast([x,y,100],[x,y,-100])[0].position[2]


def left_ray(y,z):
    return lesson.body.ray_cast([-100,y,z],[100,y,z])


for y in (-END_D*.8,0,END_D*.8):
    for x in (-A+.05,0,A-.05):
        assert isclose(first_top(x,y),Z,abs_tol=1e-8)
    for x in (-A-.05,A+.05):
        assert first_top(x,y)>Z+.1
    assert left_ray(y,Z)[0].position[0]<-A-.1
for y in (-(END_D+FLOOR_R)/2,(END_D+FLOOR_R)/2):
    assert left_ray(y,Z-.03) and not left_ray(y,Z+.03)
for z in (Z+1,(Z+WALL_R)/2,WALL_R-.25):
    limit=(WALL_R*WALL_R-z*z)**.5
    # Facets of the rendered sphere sit inside the analytical curve.
    assert left_ray(limit-.12,z) and not left_ray(limit+.05,z)
assert not left_ray(0,WALL_R+.05)
print('2-42: source, top and side projections, coincident seams and left-side visibility pass.')

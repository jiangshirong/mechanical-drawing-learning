"""Check 2-30 against closed-solid rays and the paper construction."""
import json
from hashlib import sha256
from math import isclose
from course_geometry import APP
from build_cut_extra import CHAPTER, ID, SCENE, SID, SOURCE, Lesson

lesson = Lesson()
lesson.teach()
scene,task = lesson.exports()
assert scene == json.loads((APP/SCENE).read_text(encoding='utf8'))
assert task == next(t for t in json.loads(CHAPTER.read_text(encoding='utf8'))['tasks'] if t['id']==ID)
assert sha256(SOURCE.read_bytes()).hexdigest()==scene['provenance']['sha256']
assert len(lesson.body.decompose())==1 and scene['solids']['body']['volume']>0

e = scene['entities']
def trace(key): return e[key]['paths']['front'][0]['points']
def screen_depth(point): return point[0]-scene['parameters']['view_origins']['side'][0]
def cut_height(depth):
    # Recover the sloping cut boundary from the printed front outline.
    left, right = trace('front_outline')[5:7]
    return -left[1]-(right[1]-left[1])*(depth/(right[0]-left[0]))

a,b = trace('miter')
assert b[0]-a[0]==b[1]-a[1]>0
assert a in trace('front_outline')
for key in ('bound_l','bound_r','ridge_depth','joint_0','joint_1'):
    head, intersection = trace(key+'_h')
    again, tail = trace(key+'_v')
    assert head[1]==intersection[1] and again==intersection and intersection[0]==tail[0]
    assert isclose(intersection[0]-a[0],intersection[1]-a[1])
    assert scene['parameters']['view_origins']['top'][1]+screen_depth(tail)==head[1]

# At each side depth, the mesh must agree with visibility above and below the visible cut edges.
# y of the space model is reversed in the unfolded left view.
for y in (-28,-22,-18,-9,0,9,18,22,28):
    def intersections(z):return lesson.body.ray_cast([-100,-y,z],[100,-y,z])
    x_min,x_max = -30+abs(y),30-abs(y)
    roof_near=cut_height(abs(y))
    above=intersections(roof_near+.1);below=intersections(roof_near-.1)
    assert above and isclose(above[0].position[0],x_min,abs_tol=1e-5)
    assert below and below[0].position[0]>x_min
    if abs(y)>18:
        roof_far=cut_height(x_max+30)
        assert intersections(roof_far+.15) and not intersections(roof_far-.15)
    else:
        assert intersections(15.1)
    assert isclose(intersections(14.9)[0].position[0],x_min,abs_tol=1e-5)
hidden=trace('side_far_ridge')
assert hidden==[lesson.w(0,47),lesson.w(0,15)] and e['side_far_ridge']['paths']['front'][0]['style']=='dashed'
params=scene['parameters']
assert params['stop']<params['radius']
for z in (15.1,22,34,46.9):
    hits=lesson.body.ray_cast([-100,0,z],[100,0,z])
    assert hits[0].position[0]<30 and isclose(hits[-1].position[0],30,abs_tol=1e-5)
assert sum(len(g['beats']) for g in task['lesson']['groups'])==17
print(f'{SID}: authored output, source hash, transfer alignment, notch silhouette and occlusion pass.')

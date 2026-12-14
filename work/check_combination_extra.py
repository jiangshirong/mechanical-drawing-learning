"""2-45: verify the silhouette and cut-face boundaries against the solid."""
import json
from hashlib import sha256
from math import hypot, isclose, sqrt

from build_combination_extra import APP, CHAPTER, ID, SCENE, SOURCE, Lesson

lesson=Lesson();lesson.teach();scene,task=lesson.exports()
chapter=json.loads(CHAPTER.read_text(encoding='utf8'))
assert scene==json.loads((APP/SCENE).read_text(encoding='utf8'))
assert task==next(t for t in chapter['tasks'] if t['id']==ID)
assert sha256(SOURCE.read_bytes()).hexdigest()==scene['provenance']['sha256']
e=scene['entities'];p=scene['parameters']
l,j,r,b,z=(p[k] for k in ('cone_length','dome_start','shaft_radius','dome_radius','cut_height'))
def pts(key):return e[key]['paths']['front'][0]['points']
def ray(x,y):return lesson.body.ray_cast([x,y,70],[x,y,-70])

tip=e['plan_tip']['dots']['front'][0]
k=e['center_k']['dots']['front'][0]
assert pts('tip_drop')[0]==lesson.f(0,0) and pts('tip_drop')[1][1]>tip[1]
assert tip[0]==pts('tip_drop')[0][0] and pts('result_axis')[0]==tip
assert tip[1]-b>lesson.f(j,-b)[1] and tip[1]==k[1]
assert pts('center_h')[0]==pts('result_axis')[-1] and pts('center_h')[-1][0]>k[0]
assert pts('center_v')==[pts('given_side_axis_v')[0],k]
for key,sign in [('miter',1),('miter_upper',-1)]:
    start,end=pts(key)
    assert start==k and end[0]-k[0]==end[1]-k[1] and sign*(end[0]-k[0])>b

for x in (7,18,23.9,27,51,j-.05,j+.05,j+9,j+24):
    radius=r*x/l if x<l else r if x<j else sqrt(b*b-(x-j)**2)
    assert not ray(x,radius+.04)
    assert ray(x,radius-.04)
    if radius>z:
        depth=sqrt(radius**2-z**2)
        assert isclose(ray(x,depth-.08)[0].position[2],z,abs_tol=.01)
        assert ray(x,depth+.08)[0].position[2]<z

for key in ('result_cone_cut','result_dome_flat','result_dome_outline','result_shaft_cut_0','result_shaft_cut_1'):
    world=e[key]['world'][0]['points']
    assert pts(key)==[lesson.t(x,-y) for x,y,_ in world]
    for x,y,height in world:
        radial=r*x/l if key=='result_cone_cut' else sqrt(max(0,b*b-(x-j)**2)) if '_dome_' in key else r
        assert isclose(hypot(y,height),radial,abs_tol=1e-8)
        assert height==(0 if key.endswith('outline') else z)
for key in e:
    if not key.endswith('_v') or key[:-2]+'_h' not in e or e[key]['initial'] or key=='center_v':continue
    a,m=pts(key);m2,b2=pts(key[:-2]+'_h')
    origin=lesson.turn(0)
    assert m==m2 and a[0]==m[0] and m[1]==b2[1]
    assert isclose(m[0]-origin[0],m[1]-origin[1],abs_tol=1e-8)
for point in e['cone_mid_points']['dots']['front']:
    assert any(all(isclose(a,b,abs_tol=1e-8) for a,b in zip(point,test)) for test in pts('result_cone_cut'))

cut_width=sqrt(r*r-z*z)
for key,x,w in [('cone',l,r),('dome',j,b)]:
    for i,sign in enumerate((-1,1)):
        assert pts(f'result_{key}_join_visible_{i}')==[lesson.t(x,sign*cut_width),lesson.t(x,sign*w)]
    hidden=f'result_hidden_{key}_join'
    assert pts(hidden)==[lesson.t(x,-cut_width),lesson.t(x,cut_width)]
    assert e[hidden]['paths']['front'][0]['style']=='dashed'
    for dx in (-.025,.025):
        assert isclose(ray(x+dx,cut_width*.75)[0].position[2],z,abs_tol=1e-6)
print('2-45: solid silhouette, clipped plane, transfer angles, curve points, joins, and source pass.')

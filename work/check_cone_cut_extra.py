"""Check the two redrawn cone cuts against geometry and visibility."""
import json
from hashlib import sha256
from math import hypot, isclose, sqrt

from build_cone_cut_extra import APP, CHAPTER, SOURCE, ConeLesson
import build_cone_notch_extra as notch


chapter=json.loads(CHAPTER.read_text(encoding='utf8'))
for number in (38,39):
    example=ConeLesson(number);example.teach();scene,task=example.exports()
    assert scene==json.loads((APP/chapter['scenes'][scene['id']]).read_text(encoding='utf8'))
    assert task==next(t for t in chapter['tasks'] if t['id']==task['id'])
    assert sha256(SOURCE.read_bytes()).hexdigest()==scene['provenance']['sha256']
    p=scene['parameters'];e=scene['entities']
    r,h,a=p['radius'],p['height'],-p['vertical_cut_x']
    z_cut=p.get('shelf_z',h*(1-a/r))
    def points(key):return e[key]['paths']['front'][0]['points']
    def from_left(d,z):return example.body.ray_cast([-100,-d,z],[100,-d,z])
    def from_above(x,d):return example.body.ray_cast([x,-d,100],[x,-d,-100])
    assert len(example.body.decompose())==1
    for z in (.11*z_cut,.38*z_cut,.71*z_cut,.93*z_cut):
        rz=r*(1-z/h);turn=sqrt(rz**2-a**2)
        for d in (-turn*.88,0,turn*.88):
            assert isclose(from_left(d,z)[0].position[0],-a,abs_tol=1e-5)
        d=(rz+turn)/2
        assert from_left(d,z)[0].position[0]>-a
        assert not from_left(rz+.1,z)
    m0,m1=points('miter')
    assert m0==example.f(r,0) and m1[0]-m0[0]==m1[1]-m0[1]
    for key in e:
        if e[key]['initial'] or not key.endswith('_h') or key[:-2]+'_v' not in e:continue
        p0,p1=points(key);p2,p3=points(key[:-2]+'_v')
        assert p0[1]==p1[1] and p1==p2 and p2[0]==p3[0]
        assert isclose(p1[0]-m0[0],p1[1]-m0[1],abs_tol=1e-9)
    curves=[k for k in e if k.startswith('result_side_vertical_')]
    for key in curves:
        world=e[key]['world'][0]['points']
        assert all(x==-a and isclose(hypot(x,y),r*(1-z/h),abs_tol=1e-9) for x,y,z in world)
        assert points(key)==[example.w(-y,z) for _,y,z in world]
        assert e[key]['paths']['front'][0]['style']=='solid'
    curve_points=[xy for k in curves for xy in points(k)]
    for key in ['sample_side_points','bottom_side_points']+(['shelf_left_side_points'] if number==38 else ['curve_peak','repeat_side_points']):
        for x,y in e[key]['dots']['front']:
            assert any(isclose(x,u,abs_tol=1e-8) and isclose(y,v,abs_tol=1e-8) for u,v in curve_points),key
    if number==38:
        z,b=p['shelf_z'],p['slope_x_at_shelf']
        upper,lower=points('compare_chord')
        midpoint=e['sample_side_points']['dots']['front'][1]
        assert isclose(midpoint[1],(upper[1]+lower[1])/2,abs_tol=1e-9)
        deviation=midpoint[0]-(upper[0]+lower[0])/2
        assert 0<deviation<.5
        detail_upper,detail_lower=points('compare_detail_chord')
        detail_mid=e['compare_detail_point']['dots']['front'][0]
        assert isclose(detail_mid[1],(detail_upper[1]+detail_lower[1])/2,abs_tol=1e-9)
        detail_deviation=detail_mid[0]-(detail_upper[0]+detail_lower[0])/2
        assert isclose(detail_deviation,28*deviation,abs_tol=1e-8)
        assert isclose((detail_lower[0]-detail_upper[0])/(detail_lower[1]-detail_upper[1]),
                       (lower[0]-upper[0])/(lower[1]-upper[1]),abs_tol=1e-8)
        assert len(example.discarded.decompose())==1
        assert isclose(example.cone.volume(),example.body.volume()+example.discarded.volume(),abs_tol=1e-6)
        for level in (z+.2, .65*h,.9*h):
            x=b*(h-level)/(h-z);radius=r*(1-level/h);limit=sqrt(radius**2-x**2)
            for d in (-limit*.8,0,limit*.8):assert isclose(from_left(d,level)[0].position[0],x,abs_tol=1e-5)
            assert not from_left(limit+.06,level)
        for x,d in ((-a+.1,0),(-5,0),(b*.5,15)):
            assert isclose(from_above(x,d)[0].position[2],z,abs_tol=1e-5)
        assert from_above(b,0)[0].position[2]>z+.5
        assert e['result_top_hidden_chord']['paths']['front'][0]['style']=='dashed'
        assert not from_above(-a-.1,0)
        for key in [k for k in e if k.startswith('result_top_shelf_arc_')]:
            for x,y,height in e[key]['world'][0]['points']:
                assert -a-1e-8<=x<=b+1e-8 and isclose(hypot(x,y),r*(1-z/h),abs_tol=1e-8) and height==z
    else:
        # The unaffected x=0 generators still define the full side silhouette.
        for z in (5,z_cut+.5,h-2):
            radius=r*(1-z/h)
            assert from_left(radius-.03,z) and not from_left(radius+.03,z)
    print(f'2-{number}: author output, source, 45° transfers, curve endpoints and ray visibility pass.')


item=notch.NotchLesson();item.teach();scene,task=item.exports()
assert scene==json.loads((APP/chapter['scenes'][scene['id']]).read_text(encoding='utf8'))
assert task==next(t for t in chapter['tasks'] if t['id']==task['id'])
assert sha256(notch.SOURCE.read_bytes()).hexdigest()==scene['provenance']['sha256']
assert isclose(item.cone.volume(),item.body.volume()+item.discarded.volume(),abs_tol=1e-6)
e=scene['entities']
for key in ('result_top_shelf','result_top_slope','result_side_slope'):
    world=e[key]['world'][0]['points']
    drawing=[item.w(-y,z) if key.startswith('result_side') else item.t(x,-y) for x,y,z in world]
    assert drawing==points(key)
    assert e[key]['paths']['front'][0]['style']=='solid'
    for x,y,z in world:
        assert isclose(hypot(x,y),item.radius(z),abs_tol=1e-8)
        assert isclose(z,notch.Z) if key=='result_top_shelf' else isclose(x,notch.cut_x(z))
top_path=points('result_top_slope')
side_path=points('result_side_slope')
for key in ('shelf','peak','mid_low','axis_cross','mid_high'):
    for view,result in (('top',top_path),('side',side_path)):
        marks=e[f'peak_{view}' if key=='peak' else f'{key}_{view}_points']['dots']['front']
        assert all(any(hypot(x-u,y-v)<1e-7 for u,v in result) for x,y in marks)
m0,m1=points('miter')
assert m0==item.f(notch.R,0) and m1[0]-m0[0]==m1[1]-m0[1]
for key in e:
    if e[key]['initial'] or not key.endswith('_h') or key[:-2]+'_v' not in e:continue
    start,m=points(key);corner,end=points(key[:-2]+'_v')
    assert start[1]==m[1] and m==corner and m[0]==end[0]
    assert isclose(m[0]-m0[0],m[1]-m0[1],abs_tol=1e-8)


def side_ray(y,z):
    return item.body.ray_cast([-100,y,z],[100,y,z])


def top_ray(x,y):
    return item.body.ray_cast([x,y,100],[x,y,-100])


z,b=notch.Z,notch.B
r=item.radius(z);d=sqrt(r*r-b*b)
assert e['result_top_seam']['paths']['front'][0]['style']=='dashed'
assert points('result_top_seam')==[item.t(b,-d),item.t(b,d)]
for y in (-d*.85,0,d*.85):
    assert top_ray(b,y)[0].position[2]>z+1
for x,y in ((-r+.15,0),(-10,15),(-19,3)):
    assert isclose(top_ray(x,y)[0].position[2],z,abs_tol=1e-7)
for level in notch.LEVELS[1:-1]:
    x=notch.cut_x(level);radius=item.radius(level);w=sqrt(radius*radius-x*x)
    for y in (-w*.8,0,w*.8):
        assert isclose(side_ray(y,level)[0].position[0],x,abs_tol=1e-6)
    if x>.1:
        assert not side_ray((radius+w)/2,level)
    elif x<-.1:
        assert side_ray((radius+w)/2,level)[0].position[0]>x
for level in (z-1,notch.PEAK+1):
    assert side_ray(item.radius(level)-.04,level)
    assert not side_ray(item.radius(level)+.04,level)
for i,sign in enumerate((-1,1)):
    assert points(f'result_side_upper_{i}')[1]==item.w(sign*item.radius(notch.AXIS),notch.AXIS)
    assert points(f'result_side_lower_{i}')[1]==item.w(sign*r,z)
print('2-41: connected cut, paired projections, 45° transfers, visible outline changes and hidden seam pass.')

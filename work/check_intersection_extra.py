"""Verify authored sample points, front strokes and solid visibility for 2-46."""
import json
import re
from xml.etree import ElementTree
from hashlib import sha256
from math import cos, hypot, isclose, pi, radians, sin, sqrt

from build_intersection_extra import APP, ARCHIVE, CHAPTER, Example
from drafting_triangle import svg_text


chapter = json.loads(CHAPTER.read_text(encoding='utf8'))
assert {t['id'] for t in chapter['tasks'] if t['id'].startswith('intersection-2-46-')} == {
    f'intersection-2-46-{i}' for i in (2,3,4)
}
for part in (2,3,4):
    example = Example(part)
    example.teach()
    scene,task = example.exports()
    assert scene == json.loads((APP/chapter['scenes'][example.sid]).read_text(encoding='utf8'))
    assert task == next(t for t in chapter['tasks'] if t['id']==example.id)
    assert sha256((ARCHIVE/f'原始照片{1 if part==2 else 2}.jpg').read_bytes()).hexdigest()==scene['provenance']['sha256']
    e = scene['entities']

    def stroke(key):
        return e[key]['paths']['front'][0]

    if part==2:
        tool=e['drawing_triangle']['paper_tool']
        origin=tool['origin']
        svg=(APP/tool['image']).read_text(encoding='utf8')
        assert svg==svg_text()
        boundary=ElementTree.fromstring(svg)[0].attrib['d'].split('Z')[1]
        numbers=[float(n) for n in re.findall(r'-?\d+\.\d+',boundary)]
        vertices=[tuple(numbers[i:i+2]) for i in range(0,len(numbers),2)]
        # Sample the actual exported aperture, independently of the fitting code.
        sampled=[]
        for i in range(0,len(vertices)-1,3):
            a,b,c,d=vertices[i:i+4]
            for k in range(61):
                t=k/60
                sampled.append(tuple((1-t)**3*a[j]+3*(1-t)**2*t*b[j]+3*(1-t)*t*t*c[j]+t**3*d[j] for j in (0,1)))
        def distance_to_rim(x,y):
            return min(hypot(x-u,y-v) for u,v in sampled)
        marks=[]
        for tag in ('upper','middle','lower'):
            beats=example.groups[1]['beats']
            fit=next(b for b in beats if b['id'].endswith(':ruler-fit-'+tag))
            pose=fit['action']['parts']['drawing_triangle']
            angle=radians(pose['angle'])
            points=stroke('template_stroke_'+tag)['points']
            for x,y in points:
                # Inverse rigid motion must put the pencil tip on the physical rim.
                dx=x-origin[0]-pose['move'][0]
                dy=y-origin[1]-pose['move'][1]
                u=(dx*cos(angle)+dy*sin(angle))/tool['scale']
                v=(-dx*sin(angle)+dy*cos(angle))/tool['scale']
                assert distance_to_rim(u,v)<.085
                assert abs(x-example.f(-sqrt(example.R**2-example.a**2+y*y),0)[0])<.07
            for x,y in e['template_edge_'+tag]['tool_edge']['points']:
                assert distance_to_rim(x,y)<.085
            marks.append(points)
        for upper,lower in zip(marks,marks[1:]):
            assert hypot(upper[-1][0]-lower[0][0],upper[-1][1]-lower[0][1])<1e-8
            slope=lambda a,b:(b[0]-a[0])/(b[1]-a[1])
            assert abs(slope(*upper[-2:])-slope(*lower[:2]))<.02
        mid=marks[1]
        i=min(range(len(mid)),key=lambda j:abs(mid[j][1]))
        assert abs(slope(mid[i-1],mid[i+1]))<.015

    m0,m1 = stroke('miter')['points']
    assert m1[0]-m0[0]==m1[1]-m0[1]>0
    for curve in example.curves:
        line = stroke('result_'+curve.key)
        assert (line['style']=='dashed')==curve.hidden
        assert len(line['points'])==(3 if curve.radius==curve.branch else 97)
        for kind,angle in [('sample',.29*pi),('rim',0.),('axis',pi/2)]:
            prefix = f'{curve.key}_{kind}'
            x,y,z = example.world(curve.point(angle))
            f,t,w = example.f(x,z),example.t(x,-y),example.w(-y,z)
            source,pivot = stroke(prefix+'_turn_first')['points']
            bend,witness = stroke(prefix+'_turn_second')['points']
            assert source==(w if part==2 else t)
            assert witness==(t if part==2 else w)
            assert pivot==bend==example.turn(-y)
            assert isclose(pivot[0]-m0[0],pivot[1]-m0[1],abs_tol=1e-8)
            assert stroke(prefix+'_equal_x')['points']==[t,f]
            assert stroke(prefix+'_equal_z')['points']==[w,f]
            assert e[prefix+'_front']['dots']['front']==[f]
            distances = []
            for a,b in zip(line['points'],line['points'][1:]):
                dx,dy = b[0]-a[0],b[1]-a[1]
                fraction = max(0.,min(1.,((f[0]-a[0])*dx+(f[1]-a[1])*dy)/(dx*dx+dy*dy)))
                distances.append(hypot(f[0]-a[0]-fraction*dx,f[1]-a[1]-fraction*dy))
            assert min(distances)<.02
        for i in (13,24,33,59,69,82):
            angle = i*pi/96
            u,v,w = curve.point(angle)
            assert isclose(u*u+v*v,curve.branch**2,abs_tol=1e-8)
            assert isclose(v*v+w*w,curve.radius**2,abs_tol=1e-8)
            x,y,z = example.world([u,-v,w])
            # At the holes that break the silhouette, bracket the ideal curve:
            # the tessellated boundary may lie just inside its analytic location.
            breaks_outline = not curve.hidden and part!=2 and (part==4 or curve.sign<0)
            if breaks_outline:
                outside_z = z+.07*curve.sign
                assert not example.body.ray_cast([x,-100,outside_z],[x,100,outside_z])
                z -= .07*curve.sign
            hits = example.body.ray_cast([x,-100,z],[x,100,z])
            assert hits,(part,curve.key,angle)
            depth = hits[0].position[1]
            if curve.hidden:
                assert depth < y-1,(part,curve.key,y,depth)
            else:
                assert abs(depth-y)<(.58 if breaks_outline else .18),(part,curve.key,y,depth)
    print(f'2-46 ({part}): source, poses, transfer lines and front visibility pass.')

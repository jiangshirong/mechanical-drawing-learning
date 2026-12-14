"""Independent geometry/source checks for the supplemental plane lessons."""
from hashlib import sha256
from math import isclose
import json

from build_plane_extra import APP, ROOT, PLANES, build


def cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def same(a, b):
    return all(isclose(x, y, abs_tol=1e-8) for x, y in zip(a, b, strict=True))


def check():
    listing = json.loads((APP / PLANES).read_bytes())
    assets = [APP / PLANES]
    for i, task in enumerate(listing['tasks'], 11):
        if task['id']=='book-2-7-2':
            continue
        scene_id = task['lesson']['initial']['scene']
        path = APP / listing['scenes'][scene_id]
        assets.extend([path, APP / task['source_image']])
        scene = json.loads(path.read_bytes())
        pts, entities = scene['parameters']['points'], scene['entities']
        a, b, c = [pts[v] for v in 'ABC']
        # Evaluate coplanarity independently of the author's intersections.
        u, v = [[p[j]-a[j] for j in range(3)] for p in (b,c)]
        normal = [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]]
        assert abs(normal[0]) > 1e-6 and abs(normal[1]) > 1e-6 and abs(normal[2]) > 1e-6
        for p in pts.values():
            assert abs(sum(normal[j]*(p[j]-a[j]) for j in range(3))) < 1e-8
        for k in entities:
            assert bool(entities[k]['initial']) == (k in task['lesson']['initial']['parts'])
        for view, component, sign in [('front',2,-1), ('top',1,1)]:
            for name in 'ABC':
                p = pts[name]
                assert same(entities[f'given_{view}_{name}']['dots']['front'][0], [-p[0],sign*p[component]])
        if i == 11:
            d,e,m,n = [pts[k] for k in 'DEMN']
            for name, point, from_pt, to_pt, component, sign in [('d',d,m,d,2,-1), ('e',e,n,e,1,1)]:
                view_ab = [p[:2] for p in (a,b)]
                assert abs(cross(*view_ab,from_pt[:2])) < 1e-8
                xy1, xy2 = [[p[0],p[component]] for p in (from_pt,to_pt)]
                vx, vy = c[0]-b[0], c[component]-b[component]
                assert abs(cross(xy1,xy2,[xy1[0]+vx,xy1[1]+vy])) < 1e-8
                key = 'd_v' if name == 'd' else 'e_h'
                assert same(entities[key]['dots']['front'][0], [-point[0],sign*point[component]])
                assert not entities[key]['initial']
            assert d[0]==c[0] and isclose(d[1],8.3) and same([e[0],e[2]],[58.5,25])
            assert min(a[0],b[0]) < m[0] < max(a[0],b[0]) and n[0] > a[0]
            assert abs(cross(m[:2],d[:2],[m[0]+c[0]-b[0],m[1]+c[1]-b[1]])) < 1e-8
            assert abs(cross(n[::2],e[::2],[n[0]+c[0]-b[0],n[2]+c[2]-b[2]])) < 1e-8
            for dims in ((0,1),(0,2)):
                poly = [[p[j] for j in dims] for p in (a,b,c,d,e)]
                turns = [cross(poly[j-2],poly[j-1],poly[j]) for j in range(5)]
                assert all(t*turns[0]>0 for t in turns), turns
            for key,p,q,view in [('cd_v',c,d,2),('de_v',d,e,2),('de_h',d,e,1),('ea_h',e,a,1)]:
                for actual, pt in zip(entities[key]['paths']['front'][0]['points'], (p,q), strict=True):
                    assert same(actual,[-pt[0],pt[view]*(-1 if view==2 else 1)])
            assert entities['space_edges']['world'][0]['points']==[a,b,c,d,e,a]
        else:
            m,n,k = [pts[v] for v in 'MNK']
            assert a[0]>m[0]>b[0]>n[0]>c[0]
            assert m[0]>k[0]>n[0] and m[1]<k[1]<n[1]
            assert m[2]==n[2]==k[2]==15 and k[1]==20
            assert abs(cross(a[:2],b[:2],m[:2])) < 1e-8
            assert abs(cross(b[:2],c[:2],n[:2])) < 1e-8
            assert abs(cross(m[:2],n[:2],k[:2])) < 1e-8
            assert entities['k_h']['dots']['front']==[[-k[0],20]]
            assert entities['k_v']['dots']['front']==[[-k[0],-15]]
            assert entities['space_K']['world_dots']==[k]
        record = listing['sources'][task['id']]
        assert record['number']==f'2-{i}'
        assert sha256((ROOT / record['original_photo']).read_bytes()).hexdigest()==record['sha256']
    hashes = lambda: {p: sha256(p.read_bytes()).hexdigest() for p in assets}
    before = hashes()
    build()
    assert before == hashes()
    print('Plane supplements: geometry, given/answer projections, source integrity, and reproducible output verified.')


if __name__ == '__main__':
    check()

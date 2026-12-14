"""Solid and orthographic linework for the two dimensioned axonometric exercises."""
from collections import defaultdict
from math import atan2, cos, pi, sin, sqrt

import numpy as np
from build_missing_lines_4_4 import block, prism_xz
from course_geometry import CrossSection, Manifold, circle, cylinder


def support(part):
    owners = {}

    def feature(name, shape):
        shape = shape.as_original()
        owners[shape.original_id()] = name
        return shape

    if part == 2:
        footprint = CrossSection.hull_points([(x+17*cos(a*pi/48),17*sin(a*pi/48))
                                               for x in (-25,25) for a in range(96)])
        body = feature('plate',footprint.extrude(10))
        wedge = Manifold.hull_points([(x,y,z) for x in (-15,15)
                                      for y,z in [(-17,10),(17,10),(17,37),(2,37)]])
        body += feature('riser',wedge)
        body -= feature('slot',block(-6,6,-18,18,25,39))
        holes = [cylinder(6,12,centre=(x,0,-1)) for x in (-25,25)]
    else:
        footprint = CrossSection.hull_points([(x+6*cos(a*pi/48),y+6*sin(a*pi/48))
                                                for x in (-24,24) for y in (-10,10) for a in range(96)])
        body = feature('plate',footprint.extrude(9))
        body += feature('sleeve',cylinder(15,31,centre=(0,0,9)))
        # The rib reaches a height of 24 above the base where its side meets the sleeve.
        junction = sqrt(15**2-3**2)
        end_z = 9+24*(30-13)/(30-junction)
        for s in (-1,1):
            profile=[(s*30,9),(s*13,9),(s*13,end_z)]
            body += feature('rib',prism_xz(profile if s<0 else profile[::-1],-3,3))
        # The near ear protrudes to 20 from the centre plane. The cross bore
        # continues through the sleeve and exits its rear cylindrical surface.
        arch = [(-10,0),(10,0)]+[(10*cos(i*pi/64),17+10*sin(i*pi/64)) for i in range(65)]
        body += feature('ear',prism_xz(arch,-20,0))
        body -= feature('bore',cylinder(5.5,42,centre=(0,0,-1)))
        body -= feature('counter',cylinder(9,6,centre=(0,0,35)))
        body -= feature('pin',cylinder(5.5,44,'y',(0,21,17)))
        holes = [cylinder(3.5,11,centre=(x,y,-1)) for x in (-24,24) for y in (-10,10)]
    for hole in holes:
        body -= feature('holes',hole)
    assert len(body.decompose())==1 and body.volume()>0
    return body,owners


# Screen u, screen v and direction toward the observer. H and W both unfold
# with the front of the part towards increasing paper depth.
VIEWS = {
    'front':np.array([[1,0,0],[0,0,-1],[0,-1,0]]),
    'top':np.array([[1,0,0],[0,-1,0],[0,0,1]]),
    'side':np.array([[0,-1,0],[0,0,-1],[-1,0,0]]),
}
FEATURES = ['plate','riser','sleeve','rib','ear','slot','holes','bore','counter','pin']


def outlines(body, owners):
    """Classify real creases and smooth silhouettes by their parent surfaces.

    Coincident visible/hidden projections are resolved on each supporting
    line before joining the strokes. This also removes tessellation splits.
    """
    mesh=body.to_mesh()
    vertices=np.asarray(mesh.vert_properties,dtype=float)[:,:3]
    faces=np.asarray(mesh.tri_verts)
    tri=vertices[faces]
    normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    normals/=np.linalg.norm(normals,axis=1)[:,None]
    face_names=[]
    for lo,hi,oid in zip(mesh.run_index,mesh.run_index[1:],mesh.run_original_id):
        face_names.extend([owners[oid]]*((hi-lo)//3))
    adjacency=defaultdict(list)
    for i,face in enumerate(faces):
        for a,b in zip(face,np.roll(face,-1)):
            adjacency[tuple(sorted((a,b)))].append(i)
    groups={}
    for view,(u,v,eye) in VIEWS.items():
        lines=defaultdict(list)
        for (a,b),(i,j) in adjacency.items():
            n,m=normals[[i,j]]
            f,g=n@eye,m@eye
            silhouette=f*g < -1e-10 or (abs(f)<1e-8)!=(abs(g)<1e-8)
            if n@m>cos(8*pi/180) and not silhouette:
                continue
            p,q=vertices[[a,b]]
            pa=np.array([p@u,p@v])
            pb=np.array([q@u,q@v])
            length=np.linalg.norm(pb-pa)
            if length<.006:continue
            along=(pb-pa)/length
            if along[0]<-.00001 or abs(along[0])<.00001 and along[1]<0:
                along=-along
            perp=np.array([-along[1],along[0]])
            family=(round(atan2(along[1],along[0]),8),round(pa@perp,5))
            name=max((face_names[i],face_names[j]),key=FEATURES.index)
            def hidden(t):
                pos=p+(q-p)*t
                return bool(body.ray_cast((pos+eye*.009).tolist(),(pos+eye*200).tolist()))
            # Split when another feature comes in front along an edge.
            samples=max(1,int(np.ceil(length/.45)))
            start=0.
            old=hidden(.5/samples)
            def record(t0,t1,h):
                s,e=sorted(((pa+(pb-pa)*t0)@along,(pa+(pb-pa)*t1)@along))
                lines[family].append((round(s,4),round(e,4),h,name))
            for k in range(1,samples):
                t=(k+.5)/samples
                now=hidden(t)
                if now!=old:
                    lo,hi=(k-.5)/samples,t
                    for _ in range(12):
                        mid=(lo+hi)/2
                        if hidden(mid)==old:lo=mid
                        else:hi=mid
                    split=(lo+hi)/2
                    record(start,split,old)
                    start,old=split,now
            record(start,1.,old)
        strokes=defaultdict(list)
        for (angle,d),spans in sorted(lines.items()):
            cuts=sorted({s for lo,hi,*_ in spans for s in (lo,hi)})
            merged=[]
            for lo,hi in zip(cuts,cuts[1:]):
                if hi-lo<.0002:continue
                mid=(lo+hi)/2
                active=[(h,FEATURES.index(name),name) for a,b,h,name in spans if a<=mid<=b]
                if not active:continue
                hidden_flag,_,name=min(active)
                key=(name,'dashed' if hidden_flag else 'solid')
                if merged and merged[-1][0]==key and abs(merged[-1][2]-lo)<.001:
                    merged[-1]=(key,merged[-1][1],hi)
                else:merged.append((key,lo,hi))
            def point(t):
                return (round(t*cos(angle)-d*sin(angle),3),round(t*sin(angle)+d*cos(angle),3))
            for key,lo,hi in merged:
                if hi-lo>.008:strokes[key].append([point(lo),point(hi)])
        groups[view]={key:join_segments(lines) for key,lines in strokes.items()}
    return groups


def join_segments(lines):
    """Rejoin sampled curved edges so hidden-line dashes run continuously."""
    ends=defaultdict(set)
    for i,(a,b) in enumerate(lines):
        for p in (a,b):ends[p].add(i)
    unused=set(range(len(lines)))
    paths=[]
    while unused:
        i=min(unused)
        unused.remove(i)
        path=list(lines[i])
        for _ in range(2):
            while len(ends[path[-1]])==2 and (next_ids:=ends[path[-1]] & unused):
                j=min(next_ids)
                unused.remove(j)
                a,b=lines[j]
                path.append(b if path[-1]==a else a)
            path.reverse()
        paths.append(path)
    return paths


def drawing(part, body, owners):
    views=outlines(body,owners)
    # Projected coaxial rims coincide exactly even when the boolean operation
    # has subdivided their tessellations differently. Keep the visible circle.
    rings={'top':[(x,0,6,'holes',False) for x in (-25,25)]} if part==2 else {
        'front':[(0,-17,5.5,'pin',False),(0,-17,10,'ear',True)],
        'top':[(0,0,r,n,False) for r,n in [(15,'sleeve'),(9,'counter'),(5.5,'bore')]]
              +[(x,y,3.5,'holes',False) for x in (-24,24) for y in (-10,10)]}
    for view,definitions in rings.items():
        for family,paths in views[view].items():
            pieces=[]
            for path in paths:
                for p,q in zip(path,path[1:]):
                    if any(all(abs(np.hypot(a-x,b-y)-r)<.027 and (not upper or b<=y+.01)
                               for a,b in (p,q,((p[0]+q[0])/2,(p[1]+q[1])/2))) for x,y,r,_,upper in definitions):
                        continue
                    pieces.append((p,q))
            views[view][family]=join_segments(pieces)
        for x,y,r,name,upper in definitions:
            views[view].setdefault((name,'solid'),[]).append(circle(r,(x,y),start=pi if upper else 0,end=2*pi))
    if part==3:
        # The two Ø11 bores intersect. In the axial side projection their
        # equal-radius intersection satisfies (z-17)²=y² exactly.
        views['side']['pin','dashed']=[
            [(-15,-17-s*5.5),(-5.5,-17-s*5.5),(5.5,-17+s*5.5),(20,-17+s*5.5)]
            for s in (-1,1)]
    return views

"""Exercises 2-38 and 2-39: transfers and sections of an upright cone."""
import argparse
import json
import shutil
from hashlib import sha256
from math import acos, cos, sin, sqrt, tau
from pathlib import Path

from course_geometry import APP, ROOT, Manifold, Scene, add, add_body, cross, mul, path, sub, tri_quad, unit, write_json
from course_construction import pose
from build_cut_extra import AUX, CHAPTER, INK, ProjectionLesson

SOURCE = ROOT/'学习资料/补充题/圆锥截切2-38与2-39/原始照片.jpg'
R, A, B, Z = 30, 15, 11, 17


def arc(radius, lo, hi, count=96):
    return [[radius*cos(lo+(hi-lo)*i/count),radius*sin(lo+(hi-lo)*i/count)] for i in range(count+1)]


def depth(radius,x):
    return sqrt(max(0,radius**2-x**2))


def cutter(lo, hi):
    return Manifold.hull_points([[x,y,z] for x,z in lo+hi for y in (-R-5,R+5)])


def tube(curves):
    """A legible space highlight centred on each actual cut curve."""
    mesh=[]
    for curve in curves:
        rings=[]
        for i,p in enumerate(curve):
            tangent=unit(sub(curve[min(i+1,len(curve)-1)],curve[max(i-1,0)]))
            ref=[0,0,1] if abs(tangent[2])<.95 else [1,0,0]
            u=unit(cross(tangent,ref));v=cross(tangent,u)
            rings.append([add(p,mul(add(mul(u,cos(j*tau/8)),mul(v,sin(j*tau/8))),.36)) for j in range(8)])
        for a,b in zip(rings,rings[1:]):
            for j in range(8):
                k=(j+1)%8
                mesh.extend(tri_quad(a[j],b[j],b[k],a[k]))
    return mesh


class ConeLesson(ProjectionLesson):
    def __init__(self,number):
        self.number = number
        self.stepped = number==38
        self.height = 68 if self.stepped else 52
        self.id = f'cut-cone-2-{number}'
        self.sid = self.id.replace('-','_')
        self.image = f'assets/course_sources/{self.id}-clean.png'
        self.origins = {'front':[-52,0],'top':[-52,53],'side':[31,0]}
        self.groups, self.guides = [], []
        self.camera = {'yaw':-1.1,'pitch':.5}
        h=self.height
        cone = Manifold.cylinder(h,R,0,256)
        self.cone=cone
        cap = Z if self.stepped else h+2
        low_cut=cutter([(-R-5,-2),(-A,-2)],[(-R-5,cap),(-A,cap)])
        body = cone-low_cut
        if self.stepped:
            upper_cut=cutter([(-R-5,Z),(B,Z)],[(-R-5,h+2),(-2*B/(h-Z),h+2)])
            body -= upper_cut
            self.discarded=cone^(low_cut+upper_cut)
        assert len(body.decompose())==1
        self.body=body
        self.s=Scene(self.sid,views=('front',))
        add_body(self.s,'body',body,project_views=False)
        self.s.data['provenance']={'kind':'user_supplied_supplement','units':'teaching_units',
            'note':'按两题印刷投影重建，无原题尺寸。细点画线为原锥作图参考；铅笔痕迹未采用。',
            'source':SOURCE.relative_to(ROOT).as_posix(),'sha256':sha256(SOURCE.read_bytes()).hexdigest()}
        self.s.data['parameters']=dict(radius=R,height=h,vertical_cut_x=-A,view_origins=self.origins,
                                      **(dict(shelf_z=Z,slope_x_at_shelf=B) if self.stepped else {}))
        self.s.entity('view_names',labels=[dict(view='front',text=t,at=p,size=16,fixed=True,background=False)
            for t,p in [('正面',[-81,-h-11]),('水平',[-81,10]),('侧面',[1,-h-11])]],ink='63757b')

    def radius(self,z): return R*(1-z/self.height)

    def explain_steps(self):
        """Expose the discarded volume and identify the actual cone intersections."""
        r=self.radius(Z)
        a,b=depth(r,A),depth(r,B)
        height=self.height
        add_body(self.s,'uncut',self.cone,visible=False,project_views=False)
        add_body(self.s,'discarded',self.discarded,visible=False,project_views=False,color='839eaf')
        self.camera={'yaw':-1.48,'pitch':.35}
        self.beat('local-cut','沿正视图的折线切去左边的材料。三个平面各只用到一部分。',anchor=['body','discarded'])
        beat=self.groups[-1]['beats'][-1]
        shift=[-25,32,16]
        beat['focus']=[]
        beat['setup']={'parts':{'body':pose(0),'uncut':pose()}}
        beat['action']={'duration':2.1,'keyframes':[
            {'at':0.,'parts':{'body':pose(),'uncut':pose(0),'discarded':pose()}},
            {'at':.72,'parts':{'discarded':{**pose(),'move':shift}}},
            {'at':.97,'parts':{'discarded':{**pose(),'move':shift}}},
        ],'parts':{'discarded':{**pose(0),'move':shift}}}

        upper=[[[0,0,height],[B,d,Z]] for d in (-b,b)]
        shelf=[[[x,y,Z] for x,y in arc(r,sign*acos(B/r),sign*acos(-A/r),48)] for sign in (-1,1)]
        vertical=[[[-A,sign*d,height*(1-sqrt(A*A+d*d)/R)]
                    for d in (a+(depth(R,A)-a)*i/48 for i in range(49))] for sign in (-1,1)]
        panels=[
            [upper[0][0],upper[0][1],upper[1][1]],
            shelf[0]+list(reversed(shelf[1])),
            vertical[0]+list(reversed(vertical[1])),
        ]
        coords=[
            [self.f(0,height),self.f(B,Z)],
            [self.f(-A,Z),self.f(B,Z)],
            [self.f(-A,0),self.f(-A,Z)],
        ]
        offsets=[[-.08,0,-.02],[0,0,.08],[-.08,0,0]]
        colors=['66c4ae','82b6d8','c697cb']
        copy=[
            '斜面只切到台阶为止。它经过锥顶，和原锥面相交，得到两条黄色直线。',
            '水平面只切出这块台阶。它碰到原锥面的边，是两段黄色圆弧。',
            '竖面从台阶往下切。它和原锥面相交，是两段黄色曲线。',
        ]
        self.preview=[]
        old=[]
        for i,(tag,curves) in enumerate(zip(('slope','shelf','vertical'),(upper,shelf,vertical))):
            pts=[add(p,offsets[i]) for p in panels[i]]
            mesh=[q for j in range(1,len(pts)-1) for q in (pts[0],pts[j],pts[j+1])]
            face=self.s.entity('preview_'+tag+'_face',mesh=mesh,visible=False,color=colors[i],role='attention')
            edge=self.s.entity('preview_'+tag+'_edge',mesh=tube(curves),paths={'front':[path(coords[i],width=3.2)]},
                               visible=False,color='ffcf78',ink='ba571e',role='attention')
            self.preview.append((face,edge))
            self.beat('identify-'+tag,copy[i],[face,edge],old,anchor=[face,edge])
            self.groups[-1]['beats'][-1]['focus']=[]
            old=[face,edge]
        seams=[[[x,-d,Z],[x,d,Z]] for x,d in ((B,b),(-A,a))]
        seam=self.s.entity('preview_seams',mesh=tube(seams),visible=False,color='e1e9f0',role='attention')
        self.beat('meaning','三组黄线就是本题要求的截交线。两条白线是切面之间的接缝。',
                  [*[k for pair in self.preview[:2] for k in pair],seam],anchor=[k for _,k in self.preview])
        self.groups[-1]['beats'][-1]['focus']=[]

    def original(self,key,points):
        self.ink(key,points,given=True,style='axis')
        self.s.data['entities'][key]['ink']='77838a'

    def top_arc(self,key,r,a,b,**options):
        return self.ink(key,[self.t(x,y) for x,y in arc(r,a,b)],**options)

    def setup(self):
        f,t,w=self.f,self.t,self.w
        h=self.height
        for k,p in [('front_axis',[f(0,-6),f(0,h+7)]),('top_axis_h',[t(-R-6,0),t(R+8,0)]),
                    ('top_axis_v',[t(0,-R-6),t(0,R+8)]),('side_axis',[w(0,-6),w(0,h+7)])]:
            self.ink(k,p,given=True,style='axis')
        self.original('original_base',[f(-R,0),f(-A,0)])
        self.ink('front_right',[f(0,h),f(R,0),f(-A,0)],given=True)
        if self.stepped:
            self.original('original_generator',[f(-R,0),f(0,h)])
            self.ink('front_cuts',[f(-A,0),f(-A,Z),f(B,Z),f(0,h)],given=True)
            # The photograph already inks an asymmetric portion of the outer arc.
            start,end=-acos(-.40),acos(-.17)
            self.top_arc('top_given_arc',R,start,end,given=True)
            self.original('original_circle',[t(x,y) for x,y in arc(R,end,tau+start)])
        else:
            z=self.height*(1-A/R)
            self.original('original_generator',[f(-R,0),f(-A,z)])
            self.ink('front_cut',[f(-A,0),f(-A,z),f(0,h)],given=True)
            limit=acos(-A/R)
            self.top_arc('top_base_arc',R,-limit,limit,given=True)
            self.original('original_circle',[t(x,y) for x,y in arc(R,limit,tau-limit)])
            d=depth(R,A)
            self.ink('top_base_chord',[t(-A,-d),t(-A,d)],given=True)

    def layout(self,hide=()):
        f,t,w=self.f,self.t,self.w
        h=self.height
        m=self.ink('miter',[f(R,0),self.turn(R+4)],guide=True)
        self.beat('miter','用 45° 三角尺，从正视图右下角向右下画转向线。',[m],hide)
        bound=[k for tag,y in [('back',-R),('front',R)] for k in self.transfer('base_width_'+tag,t(0,y),y,0)]
        lo=self.guide('base_level',f(R,0),w(R,0))
        hi=self.guide('apex_level',f(0,h),w(0,h))
        edge=self.ink('result_side_base',[w(-R,0),w(R,0)])
        apex=self.dots('side_apex',w(0,h))
        if self.stepped:
            # The miter was drawn in its own beat. Keep side setup in one following action.
            self.chain('base-apex','转出底边两端，再把锥顶向右对正。',[[lo,*bound],[edge,hi,apex]],
                       final_hide=bound+[lo,hi])
            return
        self.beat('base-width','俯视图上下两端经 45° 线转到侧面，与底面等高线相交。',[lo,*bound])
        self.beat('base-apex','连出底边。正视图锥顶向右对正，在侧面轴线上标出锥顶。',[edge,hi,apex],bound)
        if not self.stepped:
            contour=[self.ink(f'result_side_outline_{i}',[w(0,h),w(y,0)]) for i,y in enumerate((-R,R))]
            self.beat('outline','竖截平面没有切到侧视轮廓的两条母线，连接锥顶与底边两端。',contour,[hi,lo,apex])

    def level_circle(self,key,z):
        f,t=self.f,self.t
        r=self.radius(z)
        chord=self.guide(key+'_diameter',f(-r,z),f(r,z))
        witnesses=[self.guide(f'{key}_diameter_{i}',f(x,z),t(x,0)) for i,x in enumerate((-r,r))]
        circle=self.top_arc(key+'_circle',r,0,tau,guide=True)
        return [chord,*witnesses,circle]

    def top_pair(self,key,x,z):
        d=depth(self.radius(z),x)
        trace=self.guide(key+'_from_front',self.f(x,z),self.t(x,d))
        marks=self.dots(key+'_top_points',self.t(x,-d),self.t(x,d))
        return trace,marks

    def side_pair(self,key,x,z):
        d=depth(self.radius(z),x)
        traces=[s for i,y in enumerate((-d,d)) for s in self.transfer(f'{key}_turn_{i}',self.t(x,y),y,z)]
        level=self.guide(key+'_level',self.f(x,z),self.w(d,z))
        marks=self.dots(key+'_side_points',self.w(-d,z),self.w(d,z))
        return [level,*traces],marks

    def bottom_cut_pair(self):
        traces,pts=self.side_pair('bottom',-A,0)
        self.beat('bottom-side','俯视图弦的两端经 45° 线转到侧面，定出曲线在底边上的两端。',traces+[pts])
        return traces

    def sample(self,key,z,repeat=False,hide=()):
        circ=self.level_circle(key,z)
        trace,top=self.top_pair(key,-A,z)
        side,mark=self.side_pair(key,-A,z)
        if repeat:
            # Sequential action follows the same construction without an extra stop at each line.
            temporary=[*circ,trace,*side]
            self.beat(key,'在另一高度同法取一对点。',temporary+[top,mark],hide)
        else:
            self.beat(key+'-circle','在正视图任选一个高度。量出原锥在该处的整条横弦，向下投出直径，画辅助圆。',circ,hide)
            self.beat(key+'-top','截平面在俯视图里是一条竖线。与辅助圆相交，得到前后两个点。',[trace,top])
            self.beat(key+'-side','把这两点经 45° 线转到侧面，与所选高度的等高线相交。',side+[mark])
            temporary=[*circ,trace,*side]
        return [*temporary,top]

    def stepped_cut(self):
        f,t,w=self.f,self.t,self.w
        r=self.radius(Z)
        a,b=depth(r,A),depth(r,B)
        preview=[k for pair in self.preview for k in pair]+['preview_seams']
        self.group('top','补俯视图')
        circle=self.level_circle('shelf',Z)
        self.beat('height-circle','延长台阶的水平线，取原锥两侧之间的直径。向下引线，在俯视图画辅助圆。',
                  circle,preview)
        at_right=self.top_pair('inclined',B,Z)
        at_left=self.top_pair('shelf_left',-A,Z)
        self.chain('shelf-pairs','把台阶左右两端分别向下对正。每条线与辅助圆交于两点。',
                   [list(at_right),list(at_left)],circle[:-1])
        gen=[self.ink(f'result_top_generator_{i}',[t(0,0),t(B,y)],world=[[0,0,self.height],[B,-y,Z]])
             for i,y in enumerate((-b,b))]
        arcs=[]
        for i,sign in enumerate((-1,1)):
            pts=arc(r,sign*acos(B/r),sign*acos(-A/r))
            arcs.append(self.ink(f'result_top_shelf_arc_{i}',[t(x,y) for x,y in pts],
                                 world=[[x,-y,Z] for x,y in pts]))
        hidden=self.ink('result_top_hidden_chord',[t(B,-b),t(B,b)],style='dashed')
        self.chain('shelf-edge','右边两点连锥顶，同侧的左右两点沿圆连弧。右边两点间的接缝被锥面挡住，画虚线。',
                   [gen,arcs,[hidden]],final_hide=[at_right[0],at_left[0]])
        self.bottom_cut_pair_top([*at_right,*at_left])

        self.group('side','补侧视图')
        self.layout()
        traces,mark=self.side_pair('inclined',B,Z)
        gen=[self.ink(f'result_side_generator_{i}',[w(0,self.height),w(y,Z)],world=[[0,0,self.height],[B,-y,Z]])
             for i,y in enumerate((-b,b))]
        limits=[k for i,y in enumerate((-r,r)) for k in self.transfer(f'shelf_outer_{i}',t(0,y),y,Z)]
        level=self.guide('shelf_outer_level',f(B,Z),w(r,Z))
        edge=self.ink('result_side_shelf',[w(-r,Z),w(r,Z)])
        lower=[self.ink(f'result_side_lower_{i}',[w(y,Z),w((-1 if y<0 else 1)*R,0)]) for i,y in enumerate((-r,r))]
        self.chain('upper-outline','把两条母线的下端转到台阶高度，再连锥顶。',[traces+[mark],gen],
                   final_hide=[*traces,mark,'side_apex'])
        self.chain('shelf-outline','同一高度，把辅助圆的上下两端转到侧面，补齐下段轮廓。',
                   [[level,*limits],[edge,*lower]],final_hide=[*limits,level,'shelf_circle'])
        self.group('curve','补竖截面的曲线')
        traces,mark=self.side_pair('shelf_left',-A,Z)
        base,base_mark=self.side_pair('bottom',-A,0)
        self.chain('endpoints','沿俯视图切口的竖线，分别把台阶处和底圆处的交点转到侧面。',
                   [traces+[mark],base+[base_mark]],final_hide=traces+base)
        mid=Z*.5
        circ=self.level_circle('sample',mid)
        guide,top=self.top_pair('sample',-A,mid)
        side,mid_mark=self.side_pair('sample',-A,mid)
        self.beat('sample-circle','还需一对中间点。任选一个高度，照前面的方法画辅助圆。',circ)
        self.chain('sample-side','竖截平面与辅助圆的两个交点，转到同一高度，得到一对中间点。',
                   [[guide,top],side+[mid_mark]])
        sampled=depth(self.radius(mid),A)
        end=depth(R,A)
        comparison=self.compare_curve(a,end,mid,sampled)
        self.chain('compare','直尺连两端，只得到灰虚线。实际作出的中间点在它外侧，所以这里要画曲线。',
                   comparison,hide=[*circ,guide,top,*side,'miter'],anchor=comparison[-1])
        self.groups[-1]['beats'][-1]['focus']=[]
        curves=[self.side_curve_segment(f'result_side_vertical_{i}',[sign*v for v in (a,sampled,end)])
                for i,sign in enumerate((-1,1))]
        self.chain('curve','同侧的三个点平滑相连。擦去辅助线，左边的黄线就是三组截交线。',
                   [curves,[k for _,k in self.preview]],hide=[k for group in comparison for k in group],final_hide=[*dict.fromkeys(self.guides),
                    'original_circle','original_base','original_generator'],anchor=curves)

    def compare_curve(self,upper,lower,mid,actual):
        """Compare one branch with its endpoint chord; the detail uses one scale in both axes."""
        w=self.w
        chord_x=lambda z: lower+(upper-lower)*z/Z
        grey='687783'
        chord=self.guide('compare_chord',w(upper,Z),w(lower,0))
        self.s.data['entities'][chord]['ink']=grey
        detail=self.s.entity('compare_card',visible=False,ink='9aa8ac',view='front',patch_rect=[4,12,58,52],
            paths={'front':[path([[4,12],[62,12],[62,64],[4,64],[4,12]],width=1.05)]})
        title=self.s.label('compare_title','右侧中间点放大',[7,20],size=16,fixed=True,visible=False,ink=INK)
        self.s.data['entities'][title]['labels'][0]['background']=False
        self.guides.extend([detail,title])
        zoom=28
        center=chord_x(mid)
        at=lambda x,z:[32+zoom*(x-center),42-zoom*(z-mid)]
        z0,z1=mid-.53,mid+.53
        straight=self.guide('compare_detail_chord',at(chord_x(z1),z1),at(chord_x(z0),z0))
        self.s.data['entities'][straight]['ink']=grey
        curve=self.ink('compare_detail_curve',[at(depth(self.radius(z),A),z) for z in
                       (z1+(z0-z1)*i/32 for i in range(33))],guide=True)
        p=self.dots('compare_detail_point',at(actual,mid))
        self.s.data['entities'][p]['ink']=AUX
        return [[chord],[detail,title],[straight,curve,p]]

    def bottom_cut_pair_top(self,hide):
        d=depth(R,A)
        guide=self.guide('top_base_project',self.f(-A,0),self.t(-A,d))
        dots=self.dots('top_base_contacts',self.t(-A,-d),self.t(-A,d))
        edge=self.ink('result_top_base_chord',[self.t(-A,-d),self.t(-A,d)])
        limit=acos(-A/R)
        rim=self.top_arc('result_top_base_arc',R,-limit,limit)
        self.chain('base-rim','把竖截线下端向下对正，与底圆交两点。连成底面弦，保留右侧圆弧。',
                   [[guide,dots],[edge,rim]],hide=['top_given_arc',*hide],final_hide=[guide,dots])

    def side_curve_segment(self,key,knots):
        samples=[a+(b-a)*i/24 for a,b in zip(knots,knots[1:]) for i in range(24)]+[knots[-1]]
        world=[[-A,-d,self.height*(1-sqrt(A*A+d*d)/R)] for d in samples]
        return self.ink(key,[self.w(-y,z) for _,y,z in world],world=world)

    def simple_cut(self):
        self.group('section','找截交线上的点')
        peak=self.height*(1-A/R)
        height=self.guide('curve_peak_level',self.f(-A,peak),self.w(0,peak))
        dot=self.dots('curve_peak',self.w(0,peak))
        self.beat('peak','正视图中，竖截线与左母线的交点是最高点。向右对正，落在侧面轴线上。',[height,dot])
        ends=self.bottom_cut_pair()
        self.group('curve','补中间点并连线')
        first=self.sample('sample',peak*.47,hide=[height,*ends])
        second=self.sample('repeat',peak*.76,repeat=True,hide=first)
        a,b=sorted(depth(self.radius(z),A) for z in (peak*.47,peak*.76))
        d=depth(R,A)
        curve=self.side_curve_segment('result_side_vertical_curve',[-d,-b,-a,0,a,b,d])
        self.beat('curve','从底边一端经过中间点、最高点，平滑连到另一端。侧视是从切口这边看，整条曲线可见。',[curve],second)
        self.finish([curve])

    def finish(self,anchor):
        # Original silhouettes are printing aids, not hidden edges of the finished solid.
        self.beat('clean','擦去作图线和原锥的参考线，保留成图。',hide=[*dict.fromkeys(self.guides),
                  'original_circle','original_base','original_generator'],anchor=anchor)

    def teach(self):
        self.setup()
        self.group('frame','先认截交线' if self.stepped else '读图与定侧视基准')
        request='求截交线，补画水平、侧面投影。' if self.stepped else '求截交线，补画侧面投影。'
        self.beat('given',request,kind='problem',anchor=['front_right'])
        if self.stepped:
            self.explain_steps()
            self.stepped_cut()
        else:
            self.layout()
            self.simple_cut()

    def exports(self):
        scene=self.s.data
        initial=dict(scene=self.sid,parts={k:pose() for k,e in scene['entities'].items() if e['initial']})
        self.groups[0]['beats'][0]['setup']=initial
        statement=('求圆锥的截交线，完成其水平投影和侧面投影（一）。' if self.stepped else
                   '求圆锥的截交线，完成其侧面投影。')
        task=dict(id=self.id,title=f'2-{self.number} 圆锥截切：'+('补水平、侧面投影' if self.stepped else '补侧面投影'),
            statement=statement,source_questions=[],source_image=self.image,
            lesson=dict(id=self.id,initial=initial,groups=self.groups,characters_per_second=16,busy_policy='finish'))
        return scene,task


def build(course):
    output={}
    for number in (38,39):
        item=ConeLesson(number);item.teach();scene,task=item.exports()
        path=f'assets/course_scenes/{item.sid}.json'
        write_json(APP/path,scene);item.clean_image(task['statement'])
        course['scenes'][item.sid]=path
        course['tasks']=[t for t in course['tasks'] if t['id']!=item.id]+[task]
        output[item.sid]=scene
        print(task['title'],sum(len(g['beats']) for g in item.groups),'beats',flush=True)
    return output


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--source',type=Path)
    raw=args.parse_args().source
    if raw:
        if SOURCE.exists() and SOURCE.read_bytes()!=raw.read_bytes():
            raise SystemExit('Existing archive differs; preserve it for review.')
        if not SOURCE.exists():
            SOURCE.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(raw,SOURCE)
    course=json.loads(CHAPTER.read_text(encoding='utf8'))
    build(course);write_json(CHAPTER,course)

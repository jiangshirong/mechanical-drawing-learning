"""Supplement 2-30: project the two cuts of a square prism."""
import argparse
import json
import shutil
from hashlib import sha256
from math import sqrt
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from course_geometry import APP, ROOT, Manifold, Scene, add_body, path, write_json
from course_construction import ordered_frames, pose, trace_stages

ID = 'cut-prism-2-30'
SID = ID.replace('-', '_')
SOURCE = ROOT/'学习资料/补充题/四棱柱截切2-30/原始照片.jpg'
IMAGE = f'assets/course_sources/{ID}-clean.png'
SCENE = f'assets/course_scenes/{SID}.json'
CHAPTER = APP/'模型/course/intersection_plane.json'
STATEMENT = '根据截切的四棱柱的两面投影，求其侧面投影。'
INK, AUX = '263747', 'b9672d'
# No dimensions are printed. Preserve the drawn proportions, including the notch stopping beyond the middle ridge.
R, H, STOP, FLOOR, HIGH = 30, 60, 12, 15, 47
SLOPE = (HIGH-FLOOR)/(STOP+R)


def roof(x):
    return FLOOR+SLOPE*(STOP-x)


def solid():
    corners = [(-R,0), (0,-R), (R,0), (0,R)]
    prism = Manifold.hull_points([[x,y,z] for x,y in corners for z in (0,H)])
    wedge = Manifold.hull_points([[x,y,z] for x in (-R-5,STOP) for y in (-R-5,R+5)
                                 for z in (FLOOR,roof(x))])
    return prism-wedge


def iso_ink(body):
    """Redraw the printed axonometric reference from the same closed model."""
    mesh = body.to_mesh()
    vertices = np.asarray(mesh.vert_properties,dtype=float)[:,:3]
    edge_faces = {}
    for f in mesh.tri_verts:
        a,b,c = vertices[f]
        normal = np.cross(b-a,c-a)
        normal /= np.linalg.norm(normal)
        for i,j in zip(f,np.roll(f,-1)):
            edge_faces.setdefault(tuple(sorted((i,j))),[]).append(normal)
    pitch = .50  # Match the shallower elevation of the printed reference.
    viewer = np.array([-np.cos(pitch),0,np.sin(pitch)])
    screen = np.array([[0,1,0],[-np.sin(pitch),0,-np.cos(pitch)]])
    for (i,j),normals in edge_faces.items():
        if len(normals)==2 and np.dot(*normals)>.999: continue
        a,b = vertices[i],vertices[j]
        scale = max(1,int(np.ceil(np.linalg.norm(b-a)*4)))
        start = None
        for k in range(scale+1):
            mid = a+(b-a)*(k+.5)/scale
            visible = k<scale and not body.ray_cast((mid+viewer*.015).tolist(),(mid+viewer*500).tolist())
            if visible and start is None: start = k
            if not visible and start is not None:
                yield [(screen@(a+(b-a)*p/scale)).tolist() for p in (start,k)]
                start = None


class ProjectionLesson:
    def xy(self,v,x,y):
        a,b = self.origins[v]
        return [a+x,b+y]

    def f(self,x,z): return self.xy('front',x,-z)
    def t(self,x,y): return self.xy('top',x,y)
    def w(self,y,z): return self.xy('side',y,-z)
    def turn(self,y): return [self.w(y,0)[0],self.t(0,y)[1]]

    def ink(self,key,points,*,given=False,guide=False,style='solid',world=None):
        if guide: self.guides.append(key)
        return self.s.entity(key,paths={'front':[path(points,style,width=1.35 if guide or style!='solid' else 2.1)]},
                             visible=given,ink=AUX if guide else INK,world=[world] if world else [],color='ffc06b',role='attention' if world else '')

    def guide(self,key,a,b): return self.ink(key,[a,b],guide=True,style='dashed')

    def dots(self,key,*points):
        self.guides.append(key)
        return self.s.entity(key,dots={'front':list(points)},visible=False,ink=AUX)

    def group(self,key,title): self.groups.append(dict(id=f'{self.id}:{key}',scene=self.sid,title=title,beats=[]))

    def beat(self,key,copy,show=(),hide=(),*,kind='normal',anchor=None):
        items = self.s.data['entities']
        draw = [k for k in show if items[k].get('paths')]
        focus = list(show if anchor is None else anchor)
        action = {}
        if show or hide:
            action = dict(parts={k:pose() for k in show}|{k:pose(0) for k in hide},
            duration=min(4.5,max(.52,len(draw)*.50+.32*(len(show)>len(draw)))))
        if show: action['keyframes'] = ordered_frames(show,draw=draw,hide_first=hide)
        self.groups[-1]['beats'].append(dict(id=f'{self.groups[-1]["id"]}:{key}',text=copy,scene=self.sid,kind=kind,
            action=action,source_questions=[],anchor=focus,focus=focus,camera=self.camera,
            teaching=dict(learner_question=copy,visual_evidence=list(dict.fromkeys([*show,*hide,*focus])),evidence_scene=self.sid,resolved_uncertainty=copy)))

    def transfer(self,key,xy,depth,height):
        m = self.turn(depth)
        return [self.guide(key+'_h',xy,m),self.guide(key+'_v',m,self.w(depth,height))]

    def chain(self,key,text,stages,hide=(),final_hide=(),anchor=None):
        show=[k for stage in stages for k in stage]
        self.beat(key,text,show,hide,anchor=anchor)
        self.groups[-1]['beats'][-1]['action']=trace_stages(stages,
            lambda k:bool(self.s.data['entities'][k].get('paths')),hide,final_hide)

    def clean_image(self,statement,*,size=(1280,1140),origin=(625,560),title=None):
        image=Image.new('RGB',size,'white')
        d=ImageDraw.Draw(image)
        font=ImageFont.truetype(str(APP/'assets/fonts/msyh.ttc'),34)
        d.text((64,48),title or f'2-{self.number}  '+statement,font=font,fill='#'+INK)
        for e in self.s.data['entities'].values():
            if not e['initial']:continue
            for line in e['paths'].get('front',[]):
                pts=[(origin[0]+5.5*x,origin[1]+5.5*y) for x,y in line['points']]
                color='#'+e['ink']
                if line['style'] in ('axis','dashed'):
                    period,marks = (30,((0,17),(22,25))) if line['style']=='axis' else (22,((0,13),))
                    drawn=0.
                    for (x,y),(u,v) in zip(pts,pts[1:]):
                        length=sqrt((u-x)**2+(v-y)**2)
                        if length==0:continue
                        for i in range(int(drawn//period),int((drawn+length)//period)+1):
                            for first,last in marks:
                                lo=max(0.,i*period+first-drawn);hi=min(length,i*period+last-drawn)
                                if lo<hi:
                                    d.line([(x+(u-x)*t/length,y+(v-y)*t/length) for t in (lo,hi)],fill=color,width=2)
                        drawn+=length
                else:d.line(pts,fill=color,width=4)
        image.save(APP/self.image)


class Lesson(ProjectionLesson):
    id, sid = ID, SID

    def __init__(self):
        self.body = solid()
        self.s = Scene(SID,views=('front',))
        self.s.data['provenance'] = {'kind':'user_supplied_supplement','units':'teaching_units',
            'note':'从印刷的正面、水平和直观图重建。原题未标尺寸；右侧手画草图不作为答案来源。',
            'source':SOURCE.relative_to(ROOT).as_posix(),'sha256':sha256(SOURCE.read_bytes()).hexdigest()}
        self.origins = {'front':[-52,0],'top':[-52,53],'side':[31,0]}
        self.s.data['parameters'] = dict(radius=R,height=H,stop=STOP,floor=FLOOR,roof_at_left=HIGH,view_origins=self.origins)
        add_body(self.s,'body',self.body,project_views=False)
        self.groups = []
        self.guides = []
        self.camera = {'yaw':-1.34,'pitch':.44}
        self.s.entity('view_names',labels=[dict(view='front',text=t,at=p,size=16,fixed=True,background=False)
            for t,p in [('正面',[-80,-71]),('水平',[-80,10]),('侧面',[1,-71])]],ink='63757b')

    def setup(self):
        f,t = self.f,self.t
        self.ink('front_outline',[f(-R,FLOOR),f(-R,0),f(R,0),f(R,H),f(-R,H),f(-R,HIGH),f(STOP,FLOOR),f(-R,FLOOR)],given=True)
        self.ink('front_ridge_upper',[f(0,H),f(0,roof(0))],given=True)
        self.ink('front_ridge_lower',[f(0,FLOOR),f(0,0)],given=True)
        self.ink('top_outline',[t(-R,0),t(0,-R),t(R,0),t(0,R),t(-R,0)],given=True)
        self.ink('top_axis_h',[t(-R-6,0),t(R+8,0)],given=True,style='axis')
        self.ink('top_axis_v',[t(0,-R-5),t(0,R+5)],given=True,style='axis')
        self.ink('top_joint',[t(STOP,-R+STOP),t(STOP,R-STOP)],given=True,style='dashed')

    def teach(self):
        self.setup()
        f,t,w = self.f,self.t,self.w
        self.group('frame','定侧视图宽高')
        self.beat('given','补画侧面投影。',kind='problem',anchor=['front_outline','top_outline'])
        miter = self.ink('miter',[f(R,0),self.turn(R+3)],guide=True)
        angle = self.s.label('miter_angle','45°',[-12,7],size=17,fixed=True,visible=False,ink=AUX)
        self.guides.append(angle)
        self.beat('miter','侧视图还没画。用 45° 三角尺，从正视图右下角向右下画转向线。',[miter,angle])
        left = self.transfer('bound_l',t(0,-R),-R,H)
        right = self.transfer('bound_r',t(0,R),R,H)
        self.beat('width','从俯视图上下两角分别向右引线，到转向线后向上画，定侧视图的两边。',left+right)
        hi = self.guide('level_top',f(R,H),w(R,H));lo = self.guide('level_bottom',f(R,0),w(R,0))
        self.beat('height','从正视图顶、底各向右引水平线，定出侧视图的顶边和底边。',[hi,lo])
        top = self.ink('side_top',[w(-R,H),w(R,H)]);bottom = self.ink('side_bottom',[w(-R,0),w(R,0)])
        self.beat('top-bottom','画顶边、底边。两侧竖棱要等截切位置确定后再画。',[top,bottom],[hi,lo])

        self.group('upper','找斜截面的上边')
        cut_h = roof(0)
        h2 = self.guide('level_upper_corners',f(0,cut_h),w(R,cut_h))
        outer = self.dots('dots_outer',w(-R,cut_h),w(R,cut_h))
        self.beat('outer','从正视图中间竖棱与斜线的交点向右引线，定两侧竖棱的上断点。',[h2,outer])
        center = self.transfer('ridge_depth',t(-R,0),0,HIGH)
        ridge_level = self.guide('level_peak',f(-R,HIGH),w(0,HIGH))
        peak = self.dots('dot_peak',w(0,HIGH))
        self.beat('peak-depth','斜线左端对应俯视图左角。从左角经 45° 线转到侧视图，定竖线。',center,[h2])
        self.beat('peak-height','从正视图斜线左端引等高线，与竖线相交，定出最高的截切点。',[ridge_level,peak])
        self.camera = {'yaw':-1.57,'pitch':.13}
        roof_edges = [self.ink(f'side_roof_{i}',[w(0,HIGH),w(d,cut_h)],world=[[-R,0,HIGH],[0,-d,cut_h]]) for i,d in enumerate((-R,R))]
        self.beat('roof','把最高点与两侧上断点相连，画出斜截面的两条上边。',roof_edges,[*center,ridge_level])
        uprights = [self.ink(f'side_border_u{i}',[w(d,H),w(d,cut_h)]) for i,d in enumerate((-R,R))]
        self.beat('upper-ridges','从顶边画到两个上断点，保留上半段竖棱。',uprights,[*left,*right])

        self.group('lower','补缺口和剩余竖棱')
        floor_guide = self.guide('level_floor',f(STOP,FLOOR),w(R,FLOOR))
        floor_line = self.ink('side_floor',[w(-R,FLOOR),w(R,FLOOR)])
        self.beat('floor','从正视图缺口的水平边向右引等高线，画出侧视图中缺口的下边。',[floor_guide,floor_line])
        q = R-STOP
        back = [k for i,d in enumerate((-q,q)) for k in self.transfer(f'joint_{i}',t(STOP,d),d,FLOOR)]
        contacts = self.dots('dots_joint',w(-q,FLOOR),w(q,FLOOR))
        self.beat('joint','俯视图的竖虚线有两个端点。经 45° 线转到侧面，标出与缺口下边的交点。',back+[contacts])
        inner = [self.ink(f'side_short_{i}',[w(d,cut_h),w(end,FLOOR)],world=[[0,-d,cut_h],[STOP,-end,FLOOR]])
                 for i,(d,end) in enumerate(((-R,-q),(R,q)))]
        self.beat('short-edges','将两个上断点分别连到同侧的交点，补出斜截面的两条短边。',inner,[*back,floor_guide,outer,contacts])
        lows = [self.ink(f'side_border_l{i}',[w(d,FLOOR),w(d,0)]) for i,d in enumerate((-R,R))]
        self.beat('lower-ridges','缺口下边到外底边还有两段竖棱，画成实线。',lows)
        middle = [self.ink('side_near_ridge_u',[w(0,H),w(0,HIGH)],world=[[-R,0,H],[-R,0,HIGH]]),
                  self.ink('side_near_ridge_l',[w(0,FLOOR),w(0,0)],world=[[-R,0,FLOOR],[-R,0,0]])]
        self.beat('near-ridge','俯视图左角是靠近观察者的竖棱。它在侧视图中央，上下各剩一段。',middle,[peak])
        hidden = self.ink('side_far_ridge',[w(0,HIGH),w(0,FLOOR)],style='dashed')
        self.beat('hidden','背面的竖棱也投到中央；缺口范围内被斜面挡住，画成虚线。',[hidden])
        self.beat('clean','擦去辅助线，侧面投影完成。',hide=self.guides,anchor=[floor_line,*inner,*middle])

    def exports(self):
        data = self.s.data
        initial = dict(scene=SID,parts={k:pose() for k,e in data['entities'].items() if e['initial']})
        self.groups[0]['beats'][0]['setup'] = initial
        task = dict(id=ID,title='2-30 四棱柱截切：补侧面投影',statement=STATEMENT,source_questions=[],source_image=IMAGE,
                    lesson=dict(id=ID,initial=initial,groups=self.groups,characters_per_second=16,busy_policy='finish'))
        return data,task

    def clean_image(self):
        image = Image.new('RGB',(1280,1140),'white')
        d = ImageDraw.Draw(image)
        font = ImageFont.truetype(str(APP/'assets/fonts/msyh.ttc'),36)
        d.text((64,46),'2-30  '+STATEMENT,font=font,fill='#'+INK)
        def draw(points,style='solid'):
            if style=='solid':
                d.line([tuple(p) for p in points],fill='#'+INK,width=4)
                return
            a,b = map(np.asarray,points)
            length = np.linalg.norm(b-a)
            unit = (b-a)/length
            pitch,slots = (40,[(0,23),(29,32)]) if style=='axis' else (19,[(0,12)])
            for i in range(0,int(length),pitch):
                for start,end in slots:
                    if i+start<length:d.line([tuple(a+unit*(i+start)),tuple(a+unit*min(i+end,length))],fill='#'+INK,width=2)
        for e in self.s.data['entities'].values():
            if e['initial']:
                for line in e['paths'].get('front',[]):
                    draw([[620+6*x,510+6*y] for x,y in line['points']],line['style'])
        for line in iso_ink(self.body):draw([[955+5.4*x,1008+5.4*y] for x,y in line])
        (APP/IMAGE).parent.mkdir(parents=True,exist_ok=True)
        image.save(APP/IMAGE)


def build(course):
    item = Lesson()
    item.teach()
    scene,task = item.exports()
    write_json(APP/SCENE,scene)
    item.clean_image()
    course['scenes'][SID] = SCENE
    course['tasks'] = [t for t in course['tasks'] if t['id']!=ID]+[task]
    print(task['title'],sum(len(g['beats']) for g in item.groups),'beats',flush=True)
    return {SID:scene}


if __name__=='__main__':
    args = argparse.ArgumentParser()
    args.add_argument('--source',type=Path)
    raw = args.parse_args().source
    if raw:
        if SOURCE.exists() and SOURCE.read_bytes()!=raw.read_bytes():
            raise SystemExit('Existing archive differs; preserve it for review.')
        if not SOURCE.exists():
            SOURCE.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(raw,SOURCE)
    course = json.loads(CHAPTER.read_text(encoding='utf8'))
    build(course)
    write_json(CHAPTER,course)

"""December workbook: shared construction and orthographic layout."""
import json
from hashlib import sha256
from math import pi, sqrt, sin, cos, atan2
from PIL import Image, ImageDraw, ImageFont
from course_geometry import APP, ROOT, Scene, Manifold, CrossSection, cylinder, circle, rect, add_body, write_json, path
from axonometric_supports import outlines, join_segments
from build_cut_extra import ProjectionLesson
from build_missing_lines_4_4 import block, prism_xz
from course_construction import pose

ARCHIVE=ROOT/'学习资料/补充题/习题集1214'
INK='243744'
TEAL='137278'
AUX='d85617'
F,T,S='front','top','side'
VIEWS=[F,T,S]
NAMES={F:'主视图',T:'俯视图',S:'左视图'}


def poly(points,h,z=0):
    return CrossSection([points]).extrude(h).translate((0,0,z))


def oval(a,b,r,z,h):
    return CrossSection.hull_points(circle(r,(a,0))+circle(r,(b,0))).extrude(h).translate((0,0,z))


def arch(r,z,u,v):
    return block(-r,r,u,v,0,z)+cylinder(r,v-u,'y',(0,v,z))


class Lesson(ProjectionLesson):
    def __init__(self,number,name,chapter,photo,body=None):
        self.number,self.chapter=number,chapter
        self.title=number+' '+name
        self.id='book-'+number.replace('（','-').replace('）','').replace(' ','-')
        self.sid=self.id.replace('-','_')
        self.groups,self.guides=[],[]
        self.s=Scene(self.sid,layout='dual' if body is not None else 'paper',views=(F,))
        self.camera=dict(yaw=-.73,pitch=.44)
        src=ARCHIVE/f'{photo}.jpg'
        self.s.data['provenance']=dict(kind='user_supplied_supplement',number=number,source=src.relative_to(ROOT).as_posix(),
            sha256=sha256(src.read_bytes()).hexdigest(),units='mm',note='原图未标尺寸处按印刷比例示意。')
        self.parts=self.s.data['entities']
        self.source='assets/course_sources/'+self.id+'.png'
        self.box=None
        if body is not None:
            assert body.volume()>0 and len(body.decompose())==1,number
            add_body(self.s,'body',body,project_views=False)
        self.group('start','读图')

    def k(self):return 'p'+str(len(self.parts))

    def line(self,points,style='solid',given=False,color=INK,width=None):
        return self.s.entity(self.k(),paths={F:[path(points,style,width=width or (2.1 if style=='solid' else 1.25))]},ink=color,visible=given)

    def label(self,msg,xy,given=False,size=16,color=TEAL):
        return self.s.entity(self.k(),labels=[dict(text=msg,at=xy,view=F,size=size,fixed=True,centered=True)],
                             visible=given,ink=color)

    def ask(self,text):
        self.statement=text
        self.beat('question',text,kind='problem',anchor=[])

    def step(self,text,*stages,clear=(),hide=()):
        key='step'+str(len(self.groups[-1]['beats']))
        stages=[s for s in stages if s]
        if stages:
            self.chain(key,text,stages,hide=hide,final_hide=clear,anchor=stages[-1])
            b=self.groups[-1]['beats'][-1]
            b['focus']=[]
            b['action']['duration']=min(6.,max(1.3,b['action']['duration']))
        else:self.beat(key,text,hide=hide)

    def export(self):
        givens={k:pose() for k,v in self.parts.items() if v['initial']}
        init=dict(scene=self.sid,parts=givens)
        if self.box:init['view_box']=self.box
        self.groups[0]['beats'][0]['setup']=init
        if not any('image' in p for p in self.parts.values()):
            self.preview()
        return self.s.data,dict(id=self.id,title=self.title,statement=self.statement,source_questions=[],
            source_image=self.source,source_statement=self.statement,
            lesson=dict(id=self.id,initial=init,groups=self.groups,characters_per_second=16,busy_policy='finish'))

    def preview(self):
        paths=[p for e in self.parts.values() if e['initial'] for p in e['paths'].get(F,[])]
        xy=[pt for p in paths for pt in p['points']]
        x,y=map(min,zip(*xy));X,Y=map(max,zip(*xy))
        scale=min(1300/max(X-x,1),900/max(Y-y,1))
        def pt(a,b):return (720+(a-(X+x)/2)*scale,570+(b-(Y+y)/2)*scale)
        img=Image.new('RGB',(1440,1100),'white')
        d=ImageDraw.Draw(img)
        font=ImageFont.truetype(str(APP/'assets/fonts/msyh.ttc'),29)
        d.text((28,22),self.number+'  '+self.statement,font=font,fill='#'+INK)
        for p in paths:
            line=[pt(*q) for q in p['points']]
            if p['style'] in ('axis','dashed'):
                for (a,b),(u,v) in zip(line,line[1:]):
                    l=max(1,((u-a)**2+(v-b)**2)**.5)
                    for i in range(0,int(l),20):
                        d.line([(a+(u-a)*j/l,b+(v-b)*j/l) for j in (i,min(l,i+12))],fill='#'+INK,width=2)
            else:d.line(line,fill='#'+INK,width=4 if p['style']=='solid' else 2)
        for e in self.parts.values():
            if e['initial']:
                for t in e.get('labels',[]):d.text(pt(*t['at']),t['text'],fill='#'+INK,font=font,anchor='mm')
        img.save(APP/self.source)


class Views(Lesson):
    # Model constructors use x right, y toward the reader and z up.
    def __init__(self,number,name,chapter,photo,body):
        body=body.mirror((0,1,0)).as_original()
        super().__init__(number,name,chapter,photo,body)
        self.body=body
        x,ny,z,X,nY,Z=body.bounding_box()
        self.x,self.X,self.y,self.Y,self.h=x,X,-nY,-ny,Z
        gap=max(X-x,Z,self.Y-self.y)*.27
        self.ox=X+gap-self.y
        self.oy=gap-self.y
        self.origins={F:(0,0),T:(0,self.oy),S:(self.ox,0)}
        self.s.data['parameters'].update(view_origins=self.origins,bounds=body.bounding_box())
        self.box=[x-7,-Z-7,self.ox+self.Y-x+14,Z+self.oy+self.Y+14]
        self.paths=outlines(body,{body.original_id():'plate'})
        self.miter=None

    def draw(self,v,points,style='solid',given=False,**kw):
        dx,dy=self.origins[v]
        return self.line([(a+dx,b+dy) for a,b in points],style,given,**kw)

    def axis(self,v,a,b,given=True):
        return self.draw(v,[a,b],'axis',given,color='63747d')

    def lines(self,v,style,given=False,select=None):
        chains=self.paths[v].get(('plate',style),[])
        if select:
            chains=join_segments([(a,b) for l in chains for a,b in zip(l,l[1:]) if select(a,b)])
        return [self.draw(v,p,style,given) for p in chains]

    def known(self,*views):
        for v in views:
            for sty in ('solid','dashed'):self.lines(v,sty,True)

    def guide_line(self,a,b):return self.guide(self.k(),a,b)

    def turnline(self):
        a=self.t(self.X,self.y)
        k=self.w(self.y,0)
        p=[k[0],a[1]]
        far=[self.ox+self.Y+2,self.oy+self.Y+2]
        ref=[self.guide_line(a,p),self.guide_line(k,p)]
        self.miter=self.guide_line(self.f(self.X,0),far)
        self.step('横竖间距取相等。俯视上边向右、左视左边向下延长，交点与主视框右下角连成 45° 线。',ref,[self.miter],clear=ref)

    def construct(self,v,text,rows,heights,answer,finish=False):
        stages=[]
        if v==S:
            stages=[[self.guide_line(self.t(x,d),self.turn(d)) for x,d in rows],
                    [self.guide_line(self.turn(d),self.w(d,self.h)) for x,d in rows],
                    [self.guide_line(self.f(x,z),self.w(self.Y,z)) for x,z in heights]]
        if v==T:
            stages=[[self.guide_line(self.w(d,z),self.turn(d)) for d,z in rows],
                    [self.guide_line(self.turn(d),self.t(self.x,d)) for d,z in rows],
                    [self.guide_line(self.f(x,z),self.t(x,self.Y)) for x,z in heights]]
        if v==F:
            stages=[[self.guide_line(self.t(x,d),self.f(x,self.h)) for x,d in rows],
                    [self.guide_line(self.w(d,z),self.f(self.x,z)) for d,z in heights]]
        clear=sum(stages,[])+([self.miter] if finish and self.miter else [])
        self.step(text,*stages,answer,clear=clear)

    def missing(self,v,tip,rows,heights,hidden='',axes=(),more=()):
        self.known(*(w for w in VIEWS if w!=v))
        self.group('build','补'+NAMES[v])
        x,X,y,Y,h=self.x,self.X,self.y,self.Y,self.h
        if v!=F:
            # Establish the two reference edges before constructing their intersection.
            if v==S:
                edges=[self.guide_line(self.f(X,0),self.w(Y,0)),self.guide_line(self.w(y,0),self.w(y,h))]
            else:
                edges=[self.guide_line(self.f(x,0),self.t(x,Y)),self.guide_line(self.t(x,y),self.t(X,y))]
            self.step('主、左视图底边等高，主、俯视图左右对正。留出间距，轻画定位线。',edges)
            self.turnline()
        else:edges=[]
        answer=self.lines(v,'solid')
        concealed=self.lines(v,'dashed')
        self.construct(v,tip,rows,heights,list(axes)+answer,not concealed)
        if concealed:
            r,z=more or ([],[])
            self.construct(v,hidden or '沿观察方向看，被外壁挡住的棱画虚线。',r,z,concealed,True)
        self.step('对照模型检查轮廓和遮挡，擦去定位线。',hide=edges)

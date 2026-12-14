from math import atan2, hypot, sqrt
from hashlib import sha256
from pathlib import Path
import argparse
from PIL import Image, ImageDraw, ImageFont
from course_geometry import (APP, ROOT, Manifold, Scene, add, add_body, circle, circle3,
                             cylinder, mul, path, sub, write_json)
from course_construction import ordered_frames, pose, projection, third_projection

F,T,S='front','top','side'
INK='263747'; GUIDE='b9672d'; ANSWER='1b6081'
SOURCE=ROOT/'学习资料/补充题/基本体表面取点2-26至2-29/原始照片.jpg'
CHAPTER=APP/'模型/course/basic_solids.json'
PROBLEM='补出各点在另外两面上的投影。'
R=24


def proj(p,v):
    return projection([-p[0],p[1],p[2]],v)


def name(k,v,hidden=False):
    base=k.lower()+{F:'′',T:'',S:'″'}[v]
    return '('+base+')' if hidden else base


def point_on(a,b,t):
    return add(a,mul(sub(b,a),t))


class Exercise:
    def __init__(self,number,title,kind,body):
        self.number=number
        self.id='basic-surface-2-'+str(number)
        self.title=f'2-{number} {title}表面取点'
        self.original=f'求{title}表面上 A、B、C 的另两面投影。'
        self.image=f'assets/course_sources/{self.id}-clean.png'
        self.scene=Scene(self.id.replace('-','_'),views=(F,))
        self.sid=self.scene.data['id']
        self.e=self.scene.data['entities']
        self.groups=[]
        self.scene.data['parameters']={'kind':kind,'points':{},'given':{},'hidden_in':{}}
        self.scene.data['provenance']={'kind':'user_supplied_supplement','units':'teaching_units',
            'note':'题图未注尺寸，按印刷比例重绘。','source':SOURCE.relative_to(ROOT).as_posix(),
            'sha256':sha256(SOURCE.read_bytes()).hexdigest()}
        add_body(self.scene,'body',body,project_views=False)
        self.origins={F:(-46,0),T:(-46,68 if kind=='sphere' else 49),S:(36,0)}
        self.scene.data['parameters']['view_origins']=self.origins
        heading_top=31 if kind=='sphere' else 10
        tags=[('正面',-70,-65),('水平',-70,heading_top),('侧面',14,-65)]
        self.scene.entity('views',labels=[{'view':F,'text':text,'at':[x,y],'size':15,'fixed':True,'background':False} for text,x,y in tags],ink='63757b')
        self.miter_ready=False
        self.temp=[]

    def sheet(self,p,v):
        return list(add(p,self.origins[v]))

    def turn(self,p):
        return [self.origins[S][0]+p,self.origins[T][1]+p]

    def stroke(self,key,points,view=None,style='dashed',visible=False,world=None):
        xy=[self.sheet(p,view) for p in points] if view else points
        color=INK if visible else GUIDE
        return self.scene.entity(key,paths={F:[path(xy,style,width=(1.35 if style in ['axis','dashed'] else 2))]},
                                 visible=visible,ink=color,color='eba557',world=[world] if world else [])

    def stroke3(self,key,points,view,style='dashed',visible=False,world=False):
        return self.stroke(key,[proj(p,view) for p in points],view,style,visible,points if world else None)

    def outline(self,view,*lines):
        for i,points in enumerate(lines):
            self.stroke(f'outline_{view}_{i}',points,view,'solid',True)

    def axes(self,view,lo,hi,rx=0,y0=None):
        self.stroke('axis_'+view+'_v',[[0,lo],[0,hi]],view,'axis',True)
        if rx and y0 is not None:
            self.stroke('axis_'+view+'_h',[[-rx,y0],[rx,y0]],view,'axis',True)

    def mark(self,key,view,p,text='',offset=(1.8,-2.2),visible=False,guide=False):
        x,y=self.sheet(p,view)
        labels=[{'view':F,'text':text,'at':[x+offset[0],y+offset[1]],'size':18,'fixed':True,'background':False}] if text else []
        return self.scene.entity(key,visible=visible,dots={F:[[x,y]]},labels=labels,
                                 ink=INK if visible else GUIDE if guide else ANSWER)

    def problem(self):
        self.group('A','求 A 的投影')
        self.beat('given',PROBLEM,kind='problem',anchor=['views'])

    def register(self,k,p,given,hidden=(),offset=(1.8,-2.2)):
        info=self.scene.data['parameters']
        info['points'][k]=p;info['given'][k]=given;info['hidden_in'][k]=list(hidden)
        self.mark(k+'_'+given,given,proj(p,given),name(k,given,given in hidden),offset,True)
        for view in (F,T,S):
            if view!=given:
                delta=(2,5) if view==T and p[1]>=R*.88 else (1.8,-2.2)
                if view==T and p[0]>=R*.75:delta=(-10,-2.7)
                self.mark(k+'_'+view,view,proj(p,view),name(k,view,view in hidden),delta)
        out=add(p,[0,0,3.2])
        if given in hidden:out=add(p,[-1.5,-3,1.9])
        elif S==given and p[1]<0:out=add(p,[-3,-2,2.5])
        if self.number==29:out=mul(p,1.19)
        self.scene.entity(k+'_space',visible=False,color='ffc06b',world_dots=[p],world_labels=[{'text':k,'at':out}])

    def group(self,key,title):
        self.groups.append({'id':self.id+':'+key,'title':title,'scene':self.sid,'beats':[]})

    def point(self,k,title,camera=None):
        self.temp=[]
        self.current=k
        p=self.scene.data['parameters']['points'][k]
        self.camera={'yaw':atan2(p[0],-p[1]) if hypot(*p[:2])>.01 else .65,
                     'pitch':-.35 if self.number==29 and p[2]<0 else .47} if camera is None else camera
        if k!='A':self.group(k,title)

    def beat(self,key,text,show=(),hide=(),kind='normal',anchor=None):
        show=list(show);hide=list(hide)
        strokes=[k for k in show if self.e[k].get('paths')]
        focus=list(show if anchor is None else anchor)
        action={}
        if show or hide:
            action={'parts':{k:pose() for k in show}|{k:pose(0) for k in hide},
                    'duration':min(3.5,max(.48,len(strokes)*.73+.40*bool(len(show)>len(strokes))))}
        if show:action['keyframes']=ordered_frames(show,draw=strokes,hide_first=hide)
        b={'id':self.groups[-1]['id']+':'+key,'text':text,'scene':self.sid,'kind':kind,
           'anchor':focus,'focus':focus,'action':action,'source_questions':[],
           'teaching':{'learner_question':text,'visual_evidence':list(dict.fromkeys([*show,*hide,*focus])),
                       'evidence_scene':self.sid,'resolved_uncertainty':text}}
        if hasattr(self,'camera'):b['camera']=self.camera
        self.groups[-1]['beats'].append(b)

    def guide(self,key,points,view=None,style='dashed'):
        id=self.stroke(self.current+'_'+key,points,view,style)
        self.temp.append(id)
        return id

    def through(self,key,p,other):
        return self.guide(key,[self.sheet(proj(p,v),v) for v in other])

    def link(self,key,p,a,b):
        return self.through(key,p,(a,b))

    def support(self,key,a,b,view,space=False):
        id=self.stroke3(self.current+'_'+key,[a,b],view,world=space)
        self.temp.append(id)
        return id

    def complete_point(self,text,result_view,lines=(),key='result'):
        k=self.current
        self.beat(key,text,[*lines,k+'_'+result_view,k+'_space'])

    def teach_miter(self):
        if self.miter_ready:return ()
        self.miter_ready=True
        info=self.scene.data['parameters']
        kind=info['kind']
        if kind=='pyramid':
            # The rear base vertex projects to these three visible corners.
            vertex=info['vertices']['R']
            front,top,side=(self.sheet(proj(vertex,v),v) for v in (F,T,S))
            meet=[side[0],top[1]]
            horizontal=self.stroke('miter_datum_h',[top,meet])
            vertical=self.stroke('miter_datum_v',[side,meet])
            intersection=self.mark('miter_origin',T,[meet[0]-self.origins[T][0],vertex[1]],guide=True)
            self.beat('miter-datum','从俯视图右上角向右引横线，从侧视图左下角向下引竖线，标出交点。',
                      [horizontal,vertical,intersection])
            self.stroke('miter',[front,meet],style='solid')
            self.stroke('miter_extension',[meet,self.turn(max(p[1] for p in info['vertices'].values())+2)],style='solid')
            self.beat('miter-draw','连接正视图右下角与交点，向右下延长，就是 45° 转向线。',
                      ['miter','miter_extension'],anchor=['miter','miter_origin'])
            temporary=[horizontal,vertical,intersection]
            self.temp.extend(temporary)
            return temporary
        top=self.sheet([0,0],T)
        side=self.sheet([0,-info['height'] if kind=='cone' else 0],S)
        landmarks={
            'cone':('底圆圆心','侧面图的锥顶'),
            'cylinder':('底圆圆心','侧面底边中点'),
            'sphere':('水平图圆心','侧面图圆心')}
        left,upper=landmarks[kind]
        m=self.turn(0);n=self.turn(12);corner=[n[0],m[1]]
        datum=[self.stroke('miter_datum_h',[top,m]),self.stroke('miter_datum_v',[side,m])]
        m_dot=self.mark('miter_origin',T,[m[0]-top[0],0],guide=True)
        self.beat('miter-datum',f'从{left}向右，从{upper}向下，两条线相交。',[*datum,m_dot])
        legs=[self.stroke('miter_equal_h',[m,corner]),self.stroke('miter_equal_v',[corner,n])]
        n_dot=self.mark('miter_second',T,[n[0]-top[0],n[1]-top[1]],guide=True)
        self.beat('miter-equal','从交点向右量一段，再向下量同样长，标出第二点。',[*legs,n_dot])
        self.stroke('miter',[m,self.turn(27)],style='solid')
        self.stroke('miter_extension',[m,self.turn(-27)],style='solid')
        self.scene.entity('miter_angle',visible=False,ink=GUIDE,labels=[
            {'view':F,'text':'45°','at':[m[0]+15,m[1]+11],'size':16,'fixed':True,'background':False}])
        self.beat('miter-draw','过这两点画直线，向两端延长。这条线和横线成 45°。',
                  ['miter','miter_extension','miter_angle'],anchor=['miter','miter_angle'])
        temporary=[*datum,m_dot,*legs,n_dot,'miter_angle']
        self.temp.extend(temporary)
        return temporary

    def transfer(self,p,v1,v2):
        """Use an existing 2D construction route to recover the third projection."""
        k=self.current
        out,_,routes=third_projection({v:proj(p,v) for v in (v1,v2)})
        hidden=self.scene.data['parameters']['hidden_in'][k]
        labels={v:name(k,v,v in hidden) for v in (F,T,S)}
        label=labels[out]
        if out==S:
            hide=self.teach_miter()
            miter=self.turn(p[1]);a=self.guide('depth',[self.sheet(routes['depth'][0],T),miter]);b=self.guide('turn',[miter,self.sheet(routes['turn'][1],S)])
            self.beat('transfer-depth',f'从 {labels[T]} 向右引到 45° 线，再从交点向上画竖线。',[a,b],hide,anchor=[a,b])
            h=self.link('height',p,F,S)
            self.complete_point(f'从 {labels[F]} 引等高线，交竖线得 {label}。',out,[h])
        elif out==T:
            hide=self.teach_miter()
            miter=self.turn(p[1]);a=self.guide('down',[self.sheet(routes['turn'][0],S),miter]);b=self.guide('depth',[miter,self.sheet(routes['depth'][1],T)])
            self.beat('transfer-depth',f'从 {labels[S]} 向下引到 45° 线，再从交点向左画横线。',[a,b],hide,anchor=[a,b])
            align=self.link('align',p,F,T)
            self.complete_point(f'从 {labels[F]} 向下对正，交横线得 {label}。',out,[align])
        else:
            a=self.link('align',p,T,F)
            h=self.link('height',p,S,F)
            self.complete_point(f'从 {labels[T]} 向上对正，与 {labels[S]} 的等高线相交，得 {label}。',out,[a,h])

    def clean(self,note):
        k=self.current
        if k=='C' and self.miter_ready:self.temp.extend(['miter','miter_extension'])
        self.beat('clean',note,hide=tuple(dict.fromkeys(self.temp)),anchor=[k+'_'+x for x in (F,T,S)])

    def exports(self):
        scene=self.scene.data
        path_='assets/course_scenes/'+self.sid+'.json'
        initial={'scene':self.sid,'parts':{k:pose() for k,e in self.e.items() if e['initial']}}
        self.groups[0]['beats'][0]['setup']=initial
        task={'id':self.id,'title':self.title,'statement':self.original,'source_questions':[],'source_image':self.image,
              'lesson':{'id':self.id,'initial':initial,'groups':self.groups,'characters_per_second':16,'busy_policy':'finish'}}
        return path_,scene,task

    def clean_image(self,dest):
        image=Image.new('RGB',(1280,1280 if self.number==29 else 1160),'white');d=ImageDraw.Draw(image)
        fonts=APP/'assets/fonts/msyh.ttc'
        title=ImageFont.truetype(str(fonts),38);label=ImageFont.truetype(str(fonts),28)
        d.text((72,52),f'2-{self.number}  {self.original}',fill='#'+INK,font=title)
        def at(p):return (650+6.6*p[0],596+6.6*p[1])
        for key,e in self.e.items():
            if not e['initial'] or key=='views':continue
            for line in e.get('paths',{}).get(F,[]):
                coords=[at(p) for p in line['points']]
                if line['style']=='axis':
                    a,b=coords;length=hypot(*sub(b,a));i=0
                    while i<length:
                        for start,end in [(i,min(i+25,length)),(i+31,min(i+36,length))]:
                            if start<end:d.line([tuple(point_on(a,b,start/length)),tuple(point_on(a,b,end/length))],fill='#53656e',width=2)
                        i+=42
                else:d.line(coords,fill='#'+INK,width=4)
            for pt in e.get('dots',{}).get(F,[]):
                x,y=at(pt);d.ellipse((x-5,y-5,x+5,y+5),fill='#'+INK)
            for info in e.get('labels',[]):d.text(at(info['at']),info['text'],font=label,fill='#'+INK,anchor='lm')
        image.save(dest)


def reduce_to_top_circle(q,k,p,given,radius=R,why=None,select=None):
    """Transfer the known width/depth to the circle, then resolve visibility."""
    x,y,_=p
    hide=()
    if given==F:
        d=sqrt(max(0,radius**2-x*x))
        a=q.guide('drop',[q.sheet(proj(p,F),F),q.sheet([x,d],T)])
        items=[a]
        roots=[[x,-d],[x,d]]
        text='从 '+name(k,F,k=='A' and q.number==29)+' 向下引线，与圆相交。'
    else:
        hide=q.teach_miter()
        d=sqrt(max(0,radius**2-y*y))
        mid=q.turn(y)
        a=q.guide('down',[q.sheet(proj(p,S),S),mid]);b=q.guide('across',[mid,q.sheet([-d,y],T)])
        items=[a,b]
        roots=[[-d,y],[d,y]]
        text='从 '+name(k,S)+' 向下引到 45° 线，再向左引线，与底圆相交。'
    if d>1e-6:
        for i,pt in enumerate(roots):
            rid=q.mark(k+'_candidate_'+str(i),T,pt,guide=True)
            q.temp.append(rid);items.append(rid)
    else:
        items.append(k+'_'+T)
    q.beat('circle-hit',why or text,items,hide,anchor=items[:2] if given==S else [a])
    if select:
        q.beat('choose',select,[k+'_'+T,k+'_space'],hide=[k+'_candidate_0',k+'_candidate_1'])


def prism():
    l=[-25,-17,0];r=[25,-17,0];n=[0,28,0];s=[0,0,51]
    body=Manifold.hull_points([l,r,n,s])
    q=Exercise(26,'三棱锥','pyramid',body)
    q.scene.data['parameters']['vertices']={'L':l,'R':r,'N':n,'S':s}
    # Match the gap to the right of the front view to the one below it.
    xf,yf=q.sheet(proj(r,F),F)
    _,yt=q.sheet(proj(r,T),T)
    q.origins[S]=(xf+(yt-yf)-proj(r,S)[0],q.origins[F][1])
    for v in (F,T,S):
        if v==F:lines=[[l,s,r,l],[s,n]]
        elif v==T:lines=[[l,r,n,l],[s,l],[s,r],[s,n]]
        else:lines=[[l,s,n,l]]
        q.outline(v,*[[proj(p,v) for p in line] for line in lines])
    a=point_on(l,s,.76);c=point_on(n,s,.25)
    # On the front-right face, at a fixed fraction along a line through the apex.
    bx,by=7.4,6.5
    factor=(by+(n[1]-r[1])*bx/r[0])/n[1]
    foot=[bx/factor,by/factor,0];b=point_on(s,foot,factor)
    q.register('A',a,F,offset=(-7,-2));q.register('B',b,T,(S,));q.register('C',c,S)
    q.problem()
    q.point('A','求 A 的投影',{'yaw':-2.18,'pitch':.50})
    carrier=q.support('edge_top',s,l,T,True);align=q.link('align_a',a,F,T)
    q.complete_point('a′ 在左棱上。向下对正，交同一条棱得 a。',T,[carrier,align],key='on-edge')
    q.transfer(a,F,T);q.clean('保留 a、a″。')
    q.point('B','求 B 的投影',{'yaw':2.18,'pitch':.48})
    foot_t=q.mark('B_foot_top',T,proj(foot,T),'m',guide=True);q.temp.append(foot_t)
    ray=q.support('face_ray',s,foot,T,True)
    q.beat('base-edge','从锥顶的水平投影过 b 画线，交底边于 m。',[ray,foot_t])
    foot_f=q.mark('B_foot_front',F,proj(foot,F),'m′',offset=(2,4),guide=True);q.temp.append(foot_f)
    transfer=q.link('transfer_foot',foot,T,F)
    q.beat('base-front','从 m 向上对正，交正面底边于 m′。',[transfer,foot_f])
    face=q.support('face_front',s,foot,F);up=q.link('up',b,T,F)
    q.complete_point('在正面连锥顶和 m′。从 b 向上对正，交于 b′。',F,[face,up],key='on-face')
    q.transfer(b,F,T);q.clean('B 背向侧面观察方向，侧面投影写作 (b″)。')
    q.point('C','求 C 的投影')
    ridge=q.support('ridge_front',s,n,F,True);level=q.link('level_c',c,S,F)
    q.complete_point('c″ 在前棱上。向左引等高线，交正面中间的棱得 c′。',F,[ridge,level],key='on-ridge')
    q.transfer(c,F,S);q.clean('保留 c′、c。')
    return q


def round_outline(q,h,cone=False):
    for v in (F,S):
        if cone:lines=[[[-R,0],[0,-h],[R,0],[-R,0]]]
        else:lines=[[[-R,0],[-R,-h],[R,-h],[R,0],[-R,0]]]
        q.outline(v,*lines);q.axes(v,-h-6,6)
    q.outline(T,circle(R));q.axes(T,-R-6,R+6,R+7,0)
    q.scene.data['parameters'].update(radius=R,height=h)


def cylindrical():
    h=51;q=Exercise(27,'圆柱体','cylinder',cylinder(R,h));round_outline(q,h)
    x=-.51*R;a=[x,sqrt(R**2-x*x),.78*h];b=[-R,0,.57*h];c=[0,R,.29*h]
    q.register('A',a,F,offset=(-7,-2));q.register('B',b,S);q.register('C',c,S)
    q.problem()
    q.point('A','求 A 的投影')
    reduce_to_top_circle(q,'A',a,F,select='a′ 可见，A 在前半柱，取下方的交点 a。')
    q.transfer(a,F,T);q.clean('保留 a、a″。')
    q.point('B','求 B 的投影')
    reduce_to_top_circle(q,'B',b,S,select='b″ 可见，取圆心左侧的交点 b。')
    q.transfer(b,T,S);q.clean('保留 b、b′。')
    q.point('C','求 C 的投影')
    reduce_to_top_circle(q,'C',c,S,why='从 c″ 经 45° 线转到水平图。横线与底圆相切，切点就是 c。')
    q.transfer(c,T,S);q.clean('保留 c、c′。')
    return q


def conical():
    h=55;q=Exercise(28,'圆锥体','cone',Manifold.cylinder(h,R,0,96));round_outline(q,h,True)
    x,y=.42*R,.42*R;a=[x,y,h*(1-hypot(x,y)/R)]
    x=-.55*R;b=[x,-sqrt(R**2-x*x),0];c=[0,-.33*R,.67*h]
    q.register('A',a,T,(S,),offset=(2,-2));q.register('B',b,T,(F,),offset=(-5,-4));q.register('C',c,S,(F,),offset=(-7,-2))
    q.problem()
    q.point('A','求 A 的投影')
    s=[0,0,h];m=[a[0]*R/hypot(*a[:2]),a[1]*R/hypot(*a[:2]),0]
    radial=q.support('radial',s,m,T,True)
    foot=q.mark('A_m_top',T,proj(m,T),'m',(2,4),guide=True);q.temp.append(foot)
    q.beat('generator-top','从水平图的圆心过 a 画线，交底圆于 m。',[radial,foot])
    drop=q.link('m_align',m,T,F);base=q.mark('A_m_front',F,proj(m,F),'m′',(2,3),guide=True);q.temp.append(base)
    q.beat('generator-base','从 m 向上对正，交正面底边于 m′。',[drop,base])
    gen=q.support('generator_front',s,m,F);align=q.link('a_align',a,T,F)
    q.complete_point('正面连锥顶和 m′。从 a 向上对正，交母线得 a′。',F,[gen,align],key='on-generator')
    q.transfer(a,F,T);q.clean('A 背向侧面观察方向，侧面投影写作 (a″)。')
    q.point('B','求 B 的投影',{'yaw':-.70,'pitch':.44})
    align=q.link('b_base',b,T,F)
    q.complete_point('b 在底圆上。向上对正，交底边得 (b′)。',F,[align],key='on-base')
    q.transfer(b,F,T);q.clean('B 在后半圈，正面投影不可见。')
    q.point('C','求 C 的投影')
    centre=q.support('front_axis',s,[0,0,0],F)
    level=q.link('level_c',c,S,F)
    q.complete_point('c″ 在侧面轮廓母线上。这条母线的正面投影在轴线上，向左引等高线得 (c′)。',F,[centre,level],key='on-axis')
    q.transfer(c,F,S);q.clean('C 在后半锥，正面投影不可见。')
    return q


def spherical():
    q=Exercise(29,'圆球体','sphere',Manifold.sphere(R,96))
    for v in (F,T,S):q.outline(v,circle(R));q.axes(v,-R-5,R+5,R+7,0)
    x,z=-.49*R,.65*R;a=[x,-sqrt(R**2-x*x-z*z),z]
    x=.45*R;b=[x,0,sqrt(R**2-x*x)];z=-.61*R;c=[0,sqrt(R**2-z*z),z]
    q.scene.data['parameters']['radius']=R
    q.register('A',a,F,(F,),offset=(-7,4));q.register('B',b,T,(S,));q.register('C',c,S,(T,))
    q.problem()
    q.point('A','求 A 的投影')
    z=a[2];r=sqrt(R**2-z*z)
    chord=q.guide('chord',[[-r,-z],[r,-z]],F)
    ends=[]
    for i,x in enumerate([-r,r]):
        key=q.mark('A_chord_end_'+str(i),F,[x,-z],guide=True);q.temp.append(key);ends.append(key)
    q.beat('chord','过 (a′) 画水平线。轮廓圆内的这段线就是截面圆的直径。',[chord,*ends],anchor=[chord])
    bounds=[q.guide('bound_'+str(i),[q.sheet([x,-z],F),q.sheet([x,0],T)]) for i,x in enumerate([-r,r])]
    cap=q.stroke('A_section',circle(r),T,world=circle3(r,z));q.temp.append(cap)
    q.beat('section-radius','从弦的两端向下引线。以水平图的球心为圆心，画过两端对应点的小圆。',[*bounds,cap],anchor=[cap])
    reduce_to_top_circle(q,'A',a,F,radius=r,select='括号表示正面不可见。A 在后半球，取上方的交点 a。')
    q.transfer(a,F,T);q.clean('保留 a、a″。')
    q.point('B','求 B 的投影')
    up=q.link('equator_up',b,T,F)
    q.complete_point('b 在横中心线上，且没有括号。向上对正，取正面轮廓圆上半圈的交点 b′。',F,[up],key='on-equator')
    q.transfer(b,F,T);q.clean('B 在右半球，侧面投影写作 (b″)。')
    q.point('C','求 C 的投影')
    level=q.link('level_c',c,S,F)
    q.complete_point('c″ 在侧面轮廓圆上。它对应正面竖中心线，向左引等高线得 c′。',F,[level],key='on-axis')
    q.transfer(c,F,S);q.clean('C 在下半球，水平投影写作 (c)。')
    return q


def build(course):
    """Attach four independent supplemental tasks to the basic-solids chapter."""
    scenes={}
    for q in (prism(),cylindrical(),conical(),spherical()):
        path_,scene,task=q.exports()
        write_json(APP/path_,scene)
        scenes[q.sid]=scene
        (APP/q.image).parent.mkdir(parents=True,exist_ok=True)
        q.clean_image(APP/q.image)
        course['scenes'][q.sid]=path_
        course['tasks']=[item for item in course['tasks'] if item['id']!=task['id']]+[task]
        print(task['title'],sum(len(g['beats']) for g in task['lesson']['groups']),'beats',flush=True)
    return scenes


if __name__=='__main__':
    import json
    import shutil
    parser=argparse.ArgumentParser(description='Build the four basic solid exercises 2-26–2-29')
    parser.add_argument('--source',type=Path)
    args=parser.parse_args()
    if args.source:
        if SOURCE.exists() and SOURCE.read_bytes()!=args.source.read_bytes():
            raise SystemExit('Existing source photo differs; preserve it for review.')
        if not SOURCE.exists():
            SOURCE.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(args.source,SOURCE)
    course=json.loads(CHAPTER.read_text(encoding='utf8'))
    build(course)
    write_json(CHAPTER,course)

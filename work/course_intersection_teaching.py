"""Explain cylinder intersections before constructing the two exam examples."""
import json
from math import cos, pi, sin, sqrt, tau

from build_cone_cut_extra import tube
from course_basic_teaching import anchor
from course_construction import pose, trace_stages
from course_cut_teaching import guide, screen
from course_geometry import APP, Scene, add_body, circle, cylinder, path, write_json

CHAPTER = 'intersection_solids'
INTRO = 'intersection_concept'
INK = 'b35f28'
FRONT = {'yaw':0.,'pitch':0.}
TOP = {'yaw':0.,'pitch':pi/2}


def ring(radius, pipe_radius, sign=1):
    return [[pipe_radius*cos(a),pipe_radius*sin(a),sign*sqrt(radius**2-(pipe_radius*sin(a))**2)]
            for a in (tau*i/192 for i in range(193))]


class Lesson:
    def __init__(self, scene, group, title, source=()):
        self.scene = scene
        self.source = list(source)
        self.group = dict(id=group,title=title,scene=scene.data['id'],beats=[])
        self.camera = {'yaw':-.65,'pitch':.42}

    def beat(self,key,text,stages=(),*,hide=(),clear=(),anchor_ids=None,setup=None,camera=None,kind='normal',action=None):
        shown = [k for stage in stages for k in stage]
        targets = shown if anchor_ids is None else list(anchor_ids)
        entities = self.scene.data['entities']
        if action is None:
            if stages:
                action = trace_stages(stages,lambda k:bool(entities[k]['paths'] or
                                      entities[k].get('sheet_paths') or entities[k]['world']),hide,clear)
            else:
                action = {'duration':.45,'parts':{k:pose(0) for k in hide}} if hide else {}
        beat = dict(id=f'{CHAPTER}:{self.group["id"]}:{key}',scene=self.scene.data['id'],text=text,
                    kind=kind,source_questions=self.source,action=action,focus=[],anchor=targets,
                    camera=self.camera if camera is None else camera,
                    teaching=dict(learner_question=text,visual_evidence=list(dict.fromkeys([*targets,*shown,*hide,*clear])),
                                  evidence_scene=self.scene.data['id'],resolved_uncertainty=text))
        if setup is not None:beat['setup'] = setup
        self.group['beats'].append(beat)

    def initial(self,visible):
        return dict(scene=self.scene.data['id'],parts={k:pose(k in visible) for k in self.scene.data['entities']})


def intro():
    scene = Scene(INTRO,layout='space',views=('front',))
    scene.data['provenance'] = dict(kind='teaching_geometry',units='mm',note='外表面相贯概念示意。')
    radius,small = 25,17
    horizontal = cylinder(radius,64,'x',(-32,0,0))
    vertical = cylinder(small,40,'z',(0,0,0))
    add_body(scene,'horizontal',horizontal,project_views=False,color='6d9cba')
    add_body(scene,'vertical',vertical,project_views=False,color='6ac0af')
    curve = ring(radius,small)
    scene.entity('meeting',world=[curve],visible=False,color='ffd278',role='attention')
    scene.entity('meeting_ink',mesh=tube([curve]),visible=False,color='ffd278',role='attention')
    scene.data['parameters'] = dict(horizontal_radius=radius,vertical_radius=small)
    lesson = Lesson(scene,'meaning','什么是相贯线')
    lesson.camera = {'yaw':-.66,'pitch':.42}
    joined = {'duration':1.6,'keyframes':[
        {'at':0.,'parts':{'vertical':{**pose(),'move':[0,0,25]}}},
        {'at':.90,'parts':{'vertical':pose()}},
    ],'parts':{'vertical':pose()}}
    initial = lesson.initial(['horizontal','vertical'])
    initial['parts']['vertical']['move'] = [0,0,25]
    lesson.beat('context','两根圆柱一横一竖。把竖圆柱降下去，看两张曲面在哪里相遇。',
                setup=initial,anchor_ids=['horizontal','vertical'],action=joined)
    lesson.beat('line','沿两张圆柱面相接处描一圈。这条交线叫相贯线。',[['meeting'],['meeting_ink']])
    lesson.beat('projection','从正面看，面向我们和背向我们的两半，投到同一条弯线上。',
                camera=FRONT,anchor_ids=['meeting'])
    return lesson.group,initial,scene.data


class WorkedExample(Lesson):
    def __init__(self,data,group,title,source):
        scene = Scene(data['id'])
        scene.data = data
        super().__init__(scene,group,title,[source])
        for key in tuple(data['entities']):
            if key.startswith('lesson_'): del data['entities'][key]
        self.is_hole = group=='inner'
        self.cut_camera = {'yaw':-.5,'pitch':.12}
        self.extent = max(radius for radius,_ in data['parameters']['pairs'])+4

    def entity(self,key,**fields):
        return self.scene.entity('lesson_'+key,visible=False,**fields)

    def draw(self,key,view,points,style='solid',ink=INK):
        return self.entity(key,paths={view:[path(points,style)]},ink=ink)

    def mark(self,key,view,*points):
        return self.entity(key,dots={view:list(points)},ink=INK)

    def line(self,key,*points):
        return self.entity(key,sheet_paths=[path(list(points),'dashed')],ink=INK)

    def top_circle(self,key,radius):
        return self.draw(key,'top',circle(radius))

    def side_circle(self,key,radius):
        points = circle(radius) if self.is_hole else [[radius*cos(pi*i/96),-radius*sin(pi*i/96)] for i in range(97)]
        return self.draw(key,'left',points)

    def miter(self):
        extent = self.extent
        pivot = anchor('left',0,'top',0)
        h = self.line('miter_axis_h',screen('top',[0,0]),pivot)
        v = self.line('miter_axis_v',screen('left',[0,0]),pivot)
        m = self.line('miter',anchor('left',-extent,'top',extent),anchor('left',extent,'top',-extent))
        self.beat('miter','从两视图的圆心引横线和竖线。过交点用三角尺画 45° 转向线。',
                  [[h,v],[m]],clear=[h,v],camera=self.cut_camera if self.is_hole else self.camera)
        return m

    def samples(self,tag,radius,r,position,*,show_world=False):
        x,y = r*position[0],r*position[1]
        high = sqrt(radius*radius-y*y)
        heights = (high,-high) if self.is_hole else (high,)
        key = lambda suffix: tag+'_'+suffix
        top = self.mark(key('top'),'top',[x,y])
        pivot = anchor('left',-y,'top',y)
        h = self.line(key('turn_h'),screen('top',[x,y]),pivot)
        bottom = 34 if self.is_hole else 0
        v = self.line(key('turn_v'),pivot,screen('left',[-y,bottom]))
        side = self.draw(key('side_projector'),'left',[[-y,bottom],[-y,-(34 if self.is_hole else 50)]],'dashed')
        side_dots = self.mark(key('side_dots'),'left',*[[-y,-z] for z in heights])
        front = self.line(key('front_projector'),screen('top',[x,y]),screen('front',[x,-(34 if self.is_hole else 50)]))
        levels = [self.line(key('level_'+str(i)),screen('left',[-y,-z]),screen('front',[x,-z])) for i,z in enumerate(heights)]
        front_dots = self.mark(key('front_dots'),'front',*[[x,-z] for z in heights])
        world = [self.entity(key('world'),world_dots=[[x,y,z] for z in heights],color='ffd278',role='attention')] if show_world else []
        stages = [[[top]],[[h],[v],[side],[side_dots]],[[front],levels,[front_dots,*world]]]
        guides = [top,h,v,side,side_dots,front,*levels,*world]
        return stages,guides,front_dots

    def further_points(self,tag,radius,r,hide,camera):
        # End points use depth zero. Centre points use the front/back extrema.
        ends,centre = [self.samples(tag+key,radius,r,position) for key,position in [('end',(-1,0)),('centre',(0,1))]]
        _,clear_end,end_dots = ends
        self.beat('special' if self.is_hole else tag+'-ends',
                  '取俯视圆的最左点。它的前后位置在轴线上，用同样的线求正视端点。',
                  sum(ends[0],[]),hide=hide,clear=clear_end,anchor_ids=[end_dots],camera=camera)
        mirror = self.mark(tag+'_end_mirror','front',*[[r,-z] for z in ((radius,-radius) if self.is_hole else (radius,))])
        axis = self.draw(tag+'_mirror_axis','front',[[0,36 if self.is_hole else 2],[0,-(36 if self.is_hole else 52)]],'axis',ink='74838d')
        spans = [self.draw(tag+'_mirror_'+str(i),'front',[[-r,y],[r,y]],'dashed')
                 for i,y in enumerate((-radius,radius) if self.is_hole else (-radius,))]
        self.beat(tag+'-mirror','从左端点引等高线。在轴线右边等距处，标出右端点。',
                  [[axis],spans,[mirror]],clear=[axis,*spans],camera=camera)
        self.beat('middle' if self.is_hole else tag+'-middle',
                  '再取俯视圆最靠后的一点。它在正视轴线上，定出曲线中间弯到哪里。',
                  sum(centre[0],[]),clear=centre[1],anchor_ids=[centre[2]],camera=camera)
        return [end_dots,mirror,centre[2]]

    def curve(self,tag,R,r,sign,style,color):
        points = ring(R,r,sign)
        # Front and rear halves share this x/height locus. Draw it once.
        front = [[x,-z] for x,_,z in reversed(points[:97])]
        return self.entity(tag,paths={'front':[path(front,style,width=2.2)]},ink=color)

    def identify_holes(self):
        R,r = self.scene.data['parameters']['pairs'][0]
        # Show each bore as a coloured cylinder occupying exactly its share of the cavity.
        vertical = cylinder(r,68,'z',(0,0,-34))
        horizontal = cylinder(R,68,'x',(-34,0,0))
        v = add_body(self.scene,'lesson_hole_vertical_volume',vertical,visible=False,project_views=False,color='6ac0af')
        h = add_body(self.scene,'lesson_hole_horizontal_volume',horizontal,visible=False,project_views=False,color='6d9cba')
        self.scene.data['entities'][v]['role'] = 'attention'
        self.scene.data['entities'][h]['role'] = 'attention'
        top,side = self.top_circle('hole_top_ring',r),self.side_circle('hole_side_ring',R)
        self.beat('vertical-hole','竖孔从上往下钻。绿色圆柱占的是孔的位置，俯视图里看到它的圆口。',
                  [[v],[top]],hide=['body'],camera=self.camera)
        self.beat('horizontal-hole','横孔从左往右钻。侧视图里看到它的圆口。',
                  [[h],[side]],hide=[v],camera=self.camera)
        self.beat('surfaces','暂时拿开前半块材料。上方和下方各有一条孔壁相接的边。',
                  [['cutaway']],hide=[h,top,side],anchor_ids=['cutaway'],camera=self.cut_camera)
        return top,side

    def teaching_inner(self):
        R,r = self.scene.data['parameters']['pairs'][0]
        top,side = self.identify_holes()
        m = self.miter()
        stages,guides,first = self.samples('hole',R,r,(-.8,.6),show_world=True)
        self.beat('one-point','在俯视图的竖孔圆周上取一点。它定下左右和前后位置。',
                  [[top],*stages[0]],camera=self.cut_camera)
        self.beat('both-surfaces','从俯视点向右到转向线，再往上引到侧视图，定下竖线的位置。',
                  stages[1][:-1],hide=[top],camera=self.cut_camera)
        self.beat('side-hits','这条竖线与横孔圆周交于两点，分别给出上、下孔壁的高度。',
                  [[side],stages[1][-1]],camera=self.cut_camera)
        self.beat('front-hits','从俯视的取点向上对正。从侧视的两个交点引等高线，交出正视图的两点。',
                  stages[2],camera=self.cut_camera)
        other = self.further_points('hole',R,r,[side,*guides],self.cut_camera)
        # The first demonstration has a reflected point on each of the two curves.
        heights = [sqrt(R*R-(.6*r)**2),-sqrt(R*R-(.6*r)**2)]
        mirror = self.mark('hole_mid_mirror','front',*[[.8*r,-z] for z in heights])
        self.beat('symmetric-middle','把刚才那对点也补到轴线右边。',[ [mirror] ],camera=self.cut_camera)
        curves = [self.curve(f'hole_curve_{i}',R,r,sign,'dashed','263747') for i,sign in enumerate((1,-1))]
        spatial = [self.entity(f'hole_ring_{i}',mesh=tube([ring(R,r,sign)[:97]]),color='ffd278',role='attention')
                   for i,sign in enumerate((1,-1))]
        self.beat('connect','看孔内上、下两道黄线。刚移走的前半边各有一段对应曲线，正视时前后重合。',
                  [spatial],camera=self.cut_camera)
        self.beat('visible','放回前半块，从正面看。孔壁被挡住，分别用虚线平滑连上排和下排。',
                  [['body'],*[[line] for line in curves]],hide=['cutaway',m,*spatial],
                  clear=[first,mirror,*other],camera=FRONT,anchor_ids=curves)

    def teaching_shell(self):
        pairs = self.scene.data['parameters']['pairs']
        curves = []
        for i,(R,r) in enumerate(pairs):
            tag = 'outer' if i==0 else 'inner'
            top,side = self.top_circle(tag+'_top_ring',r),self.side_circle(tag+'_side_ring',R)
            spatial = self.entity(tag+'_ring',mesh=tube([ring(R,r)[:97] if i else ring(R,r)]),color='ffd278',role='attention')
            if i==0:
                self.beat('surfaces','管子的外壁接在壳的外面。先用俯视的大圆和侧视的外圆弧。',
                          [[top],[side]],camera=self.camera)
                m = self.miter()
            else:
                self.beat('inner-surfaces','移开前半边看管内。求内交线时，换俯视的小圆和侧视的内圆弧。',
                          [['cutaway'],[top],[side]],hide=['body'],camera=self.cut_camera)
            stages,guides,first = self.samples(tag,R,r,(-.8,.6),show_world=True)
            camera = self.camera if i==0 else self.cut_camera
            self.beat('outer-depth' if i==0 else 'inner-points',
                      '在这组俯视圆上取一点，经 45° 线转到侧视图，画一条竖线。',
                      [*stages[0],*stages[1][:-1]],camera=camera)
            self.beat(tag+'-height','竖线和对应的圆弧相交。把高度向左引，与俯视点的向上线相交。',
                      [stages[1][-1],*stages[2]],camera=camera)
            other = self.further_points(tag,R,r,[top,side,*guides],camera)
            mid = self.mark(tag+'_mid_mirror','front',[.8*r,-sqrt(R*R-(.6*r)**2)])
            self.beat('outer-points' if i==0 else 'inner-mid-mirror','把已求的中间点也补到轴线的另一边。',[[mid]],camera=camera)
            curve = self.curve(tag+'_curve',R,r,1,'solid' if i==0 else 'dashed','263747')
            curves.append(curve)
            if i==0:
                self.beat('outer-connect','沿外壁的接缝看一圈。正视能看到前半圈，用实线连外面的点。',
                          [[spatial],[curve]],clear=[first,mid,*other,spatial],camera=self.camera,anchor_ids=[curve,spatial])
            else:
                self.beat('connect','这里能看到内相贯线的后半圈。它和前半圈在正视图里重合。',
                          [[spatial]],camera=self.cut_camera)
                self.beat('visible','放回前半边。从正面看，内交线被挡住，沿内侧的点画虚线。',
                          [['body'],[curve]],hide=['cutaway',spatial,m],clear=[first,mid,*other],
                          camera=FRONT,anchor_ids=curves)

    def build(self):
        # Add the guides before taking the initial-state snapshot.
        self.beat('context','补两圆柱孔相贯线的正面投影。' if self.is_hole else '补内、外相贯线的正面投影。',
                  anchor_ids=['body_front','body'],kind='problem')
        if self.is_hole:self.teaching_inner()
        else:self.teaching_shell()
        self.group['beats'][0]['setup'] = self.initial(['body','body_front','body_top','body_left'])
        return self.group


def apply(course,scenes):
    group,initial,scene = intro()
    concept = course['concept']
    concept['groups'] = [group]
    concept['initial'] = initial
    concept.setdefault('resume_aliases',{}).update({
        f'{CHAPTER}:shell:inner_outer':f'{CHAPTER}:shell:inner-surfaces',
        f'{CHAPTER}:shell:special':f'{CHAPTER}:shell:outer-ends',
        f'{CHAPTER}:shell:middle':f'{CHAPTER}:shell:outer-middle',
    })
    scene_path = f'assets/course_scenes/{INTRO}.json'
    course['scenes'][INTRO] = scene_path
    outputs = {INTRO:scene}
    for name,title,source in [('inner','两圆柱孔相贯','t06-q04'),('shell','内外圆柱面相贯','t05-q04')]:
        id = 'intersection_'+name
        data = scenes[id]
        concept['groups'].append(WorkedExample(data,name,title,source).build())
        outputs[id] = data
    course['beginner_review']['beats'] = [b['id'] for g in concept['groups'] for b in g['beats']]
    for id,data in outputs.items():
        write_json(APP/course['scenes'][id],data)
    return outputs


if __name__=='__main__':
    chapter_path = APP/f'模型/course/{CHAPTER}.json'
    chapter = json.loads(chapter_path.read_text(encoding='utf8'))
    data = {id:json.loads((APP/file).read_text(encoding='utf8')) for id,file in chapter['scenes'].items() if id!=INTRO}
    apply(chapter,data)
    write_json(chapter_path,chapter)

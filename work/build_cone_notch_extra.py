"""Exercise 2-41: two local cuts through an upright cone."""
import argparse
import json
import shutil
from hashlib import sha256
from math import acos, tau
from pathlib import Path

from build_cone_cut_extra import ConeLesson, R, arc, cutter, depth, tube
from build_cut_extra import CHAPTER
from course_construction import pose
from course_geometry import APP, ROOT, Manifold, Scene, add_body, path, write_json

SOURCE = ROOT/'学习资料/补充题/圆锥截切2-41/原始照片.jpg'
H, Z, B, SLOPE = 60, 15, 11.5, .89
PEAK = (R+B+SLOPE*Z)/(SLOPE+R/H)
AXIS = Z+B/SLOPE
LEVELS = [Z, (Z+AXIS)/2, AXIS, (AXIS+PEAK)/2, PEAK]
STATEMENT = '求圆锥的截交线，完成其水平投影和侧面投影（三）。'


def cut_x(z):
    return B-SLOPE*(z-Z)


class NotchLesson(ConeLesson):
    def __init__(self):
        self.number, self.height = 41, H
        self.id = 'cut-cone-2-41'
        self.sid = self.id.replace('-','_')
        self.image = f'assets/course_sources/{self.id}-clean.png'
        self.origins = {'front':[-51,0],'top':[-51,57],'side':[36,0]}
        self.groups, self.guides = [], []
        self.camera = {'yaw':-1.24,'pitch':.36}
        self.cone = Manifold.cylinder(H,R,0,256)
        removed = cutter([(-R-5,Z),(B,Z)],[(-R-5,H+2),(cut_x(H+2),H+2)])
        self.body = self.cone-removed
        self.discarded = self.cone^removed
        assert len(self.body.decompose()) == len(self.discarded.decompose()) == 1
        self.s = Scene(self.sid,views=('front',))
        add_body(self.s,'body',self.body,project_views=False)
        self.s.data['provenance'] = dict(kind='user_supplied_supplement',units='teaching_units',
            note='由印刷线条重建，未注尺寸用教学比例。铅笔线与批注未采用。',
            source=SOURCE.relative_to(ROOT).as_posix(),sha256=sha256(SOURCE.read_bytes()).hexdigest())
        self.s.data['parameters'] = dict(radius=R,height=H,shelf_z=Z,slope_x_at_shelf=B,
            slope_dx_dz=-SLOPE,view_origins=self.origins)
        self.s.entity('view_names',labels=[dict(view='front',text=text,at=at,size=16,fixed=True,background=False)
            for text,at in [('正面',[-81,-H-11]),('水平',[-81,12]),('侧面',[6,-H-11])]],ink='63757b')

    def setup(self):
        f,t,w = self.f,self.t,self.w
        for key,pts in [
            ('front_axis',[f(0,-6),f(0,H+6)]), ('side_axis',[w(0,-7),w(0,H+6)]),
            ('top_axis_h',[t(-R-6,0),t(R+6,0)]), ('top_axis_v',[t(0,-R-6),t(0,R+6)]),
        ]:
            self.ink(key,pts,given=True,style='axis')
        foot,head = f(-self.radius(Z),Z),f(cut_x(PEAK),PEAK)
        self.ink('given_cone_front',[head,f(0,H),f(R,0),f(-R,0),foot],given=True)
        self.ink('given_cut_front',[foot,f(B,Z),head],given=True)
        self.original('original_generator',[foot,head])
        self.top_arc('given_base_circle',R,0,tau,given=True)

    def curves(self):
        r = self.radius(Z)
        angle = acos(B/r)
        shelf = [[x,-y,Z] for x,y in arc(r,angle,tau-angle,128)]
        # Include each constructed height exactly and sample more densely near the apex of the curve.
        levels = [a+(b-a)*(1-(1-i/32)**2) for a,b in zip(LEVELS,LEVELS[1:]) for i in range(32)]+[PEAK]
        branch = [[cut_x(z),depth(self.radius(z),cut_x(z)) if z<PEAK else 0,z] for z in levels]
        slope = [[x,-y,z] for x,y,z in branch]+list(reversed(branch[:-1]))
        return shelf,slope

    def read_cut(self,shelf,slope):
        add_body(self.s,'uncut',self.cone,visible=False,project_views=False)
        add_body(self.s,'discarded',self.discarded,visible=False,project_views=False,color='839eaf')
        self.beat('remove','正视图的两条截线围出切口。看圆锥左边挖去的这块。',anchor=['body'])
        beat = self.groups[-1]['beats'][-1]
        beat['focus'] = []
        beat['setup'] = {'parts':{'body':pose(0),'uncut':pose()}}
        moved = {**pose(),'move':[-42,18,12]}
        beat['action'] = {'duration':2.1,'keyframes':[
            {'at':0.,'parts':{'body':pose(),'uncut':pose(0),'discarded':pose()}},
            {'at':.76,'parts':{'discarded':moved}},
            {'at':.98,'parts':{'discarded':moved}},
        ],'parts':{'discarded':{**moved,'visibility':0}}}
        edge_ids = []
        for name,curve,p,copy in (
            ('shelf',shelf,[self.f(-self.radius(Z),Z),self.f(B,Z)],'水平切面与锥面相交，得到黄色圆弧。'),
            ('slope',slope,[self.f(B,Z),self.f(cut_x(PEAK),PEAK)],'斜切面与锥面相交，得到另一条曲线。'),
        ):
            edge = self.s.entity('preview_'+name,mesh=tube([curve]),paths={'front':[path(p,width=3.1)]},
                visible=False,color='ffcf78',ink='ba571e',role='attention')
            self.beat('identify-'+name,copy,[edge],edge_ids,anchor=[edge])
            edge_ids.append(edge)
        d = depth(self.radius(Z),B)
        seam = self.s.entity('preview_seam',mesh=tube([[[B,-d,Z],[B,d,Z]]]),dots={'front':[self.f(B,Z)]},visible=False,
                            color='e4eff3',role='attention')
        self.beat('identify-seam','高亮直线是两个切面的接缝。它在正视图里投成折角上的一点。',[seam],edge_ids)
        return [*edge_ids,seam]

    def side_frame(self,hide):
        f,t,w = self.f,self.t,self.w
        miter = self.ink('miter',[f(R,0),self.turn(R+4)],guide=True)
        self.beat('miter','用 45° 三角尺，从正视图右下角向右下画转向线。',[miter],hide)
        directions = [self.transfer('base_'+tag,t(0,d),d,0) for tag,d in [('back',-R),('front',R)]]
        highest = self.guide('apex_level',f(0,H),w(0,H))
        bottom = self.guide('base_level',f(R,0),w(R,0))
        base = self.ink('result_side_base',[w(-R,0),w(R,0)])
        apex = self.dots('side_apex',w(0,H))
        self.chain('base','转出底边两端。锥顶向右对正到侧视轴线。',
                   [[bottom],*directions,[base],[highest,apex]],final_hide=[bottom,highest,*sum(directions,[])])

    def pair(self,name,z):
        guides = self.level_circle(name,z)
        down,top = self.top_pair(name,cut_x(z),z)
        transfers,side = self.side_pair(name,cut_x(z),z)
        equal,*rays = transfers
        return [guides,[down,top],[equal],rays[:2],rays[2:],[side]], [*guides,down,*transfers]

    def projections(self,shelf,slope):
        r = self.radius(Z)
        d = depth(r,B)
        stages,temp = self.pair('shelf',Z)
        self.chain('shelf-points','在切口底边的高度作辅助圆。把折角向下投，与圆交于两点。',stages[:2])
        circle = 'shelf_circle'
        self.chain('shelf-transfer','这两点经 45° 线转到侧视图，与切口等高线相交。',stages[2:],
                   final_hide=[key for key in temp if key!=circle])
        horizontal = self.ink('result_top_shelf',[self.t(x,-y) for x,y,_ in shelf],world=shelf)
        self.chain('shelf-arc','沿辅助圆画左侧长圆弧，连到刚找到的两点。',[[horizontal]],
                   final_hide=[circle,'shelf_top_points'])
        seam = self.ink('result_top_seam',[self.t(B,-d),self.t(B,d)],style='dashed')
        self.beat('hidden-seam','两点之间是切面接缝。从上看被上方锥体挡住，画虚线。',[seam])
        self.groups[-1]['beats'][-1]['camera'] = {'yaw':0,'pitch':1.55}

        self.group('slope','斜截线取点')
        high = self.guide('peak_level',self.f(cut_x(PEAK),PEAK),self.w(0,PEAK))
        down = self.guide('peak_down',self.f(cut_x(PEAK),PEAK),self.t(cut_x(PEAK),0))
        top_peak = self.dots('peak_top',self.t(cut_x(PEAK),0))
        side_peak = self.dots('peak_side',self.w(0,PEAK))
        self.chain('peak','斜截线与左母线相交处最高。向下、向右对正，两个投影都落在各自的轴线上。',
                   [[down,top_peak],[high,side_peak]],final_hide=[down,high])
        z = LEVELS[1]
        stages,temp = self.pair('mid_low',z)
        self.chain('middle-pair','在斜截线内任选一个高度。按该处直径画辅助圆，再向下投出这一对点。',stages[:2])
        self.chain('middle-transfer','同一高度的两点，经 45° 线转到侧视图。',stages[2:],final_hide=temp)
        stages,temp = self.pair('axis_cross',AXIS)
        self.chain('axis-cross','再取斜截线与正视轴线的交点。它转到侧视图的两条原锥母线上。',stages,final_hide=temp)
        stages,temp = self.pair('mid_high',LEVELS[3])
        self.chain('upper-pair','在上半段同法再取一对点。',stages,final_hide=temp)
        top = self.ink('result_top_slope',[self.t(x,-y) for x,y,_ in slope],world=slope)
        side = self.ink('result_side_slope',[self.w(-y,z) for _,y,z in slope],world=slope)
        self.beat('top-slope','从一端经过中间点和最高点，平滑连到另一端。',[top])

        self.group('finish','完成侧视图')
        self.beat('side-slope','侧视图也平滑连线。从切口这边看，整条曲线可见。',[side])
        shelf_side = self.ink('result_side_shelf',[self.w(-r,Z),self.w(r,Z)])
        shelf_height = self.guide('shelf_height',self.f(B,Z),self.w(r,Z))
        shelf_ends = [self.dots('shelf_width_side',self.w(-r,Z),self.w(r,Z))]
        orbit = [self.transfer('shelf_rim_'+tag,self.t(0,y),y,Z) for tag,y in [('back',-r),('front',r)]]
        self.chain('side-shelf','把水平圆弧最宽的两点转到侧视图，连出水平切口的横边。',
                   [[shelf_height],*orbit,shelf_ends,[shelf_side]],final_hide=[shelf_height,*sum(orbit,[]),*shelf_ends])
        upper = [self.ink(f'result_side_upper_{i}',[self.w(0,H),self.w(y*self.radius(AXIS),AXIS)]) for i,y in enumerate((-1,1))]
        lower = [self.ink(f'result_side_lower_{i}',[self.w(y*R,0),self.w(y*r,Z)]) for i,y in enumerate((-1,1))]
        self.chain('side-outline','上面连锥顶，下面连底边。横边到原母线交点之间，由斜截线作轮廓。',
                   [upper,lower],anchor=[side,*upper,*lower])
        self.beat('clean','擦去辅助线，保留成图。',hide=[*dict.fromkeys(self.guides),'original_generator'],
                  anchor=[horizontal,top,side])

    def teach(self):
        self.setup()
        shelf,slope = self.curves()
        self.group('read','先认截交线')
        self.beat('given','求截交线，补画水平、侧面投影。',kind='problem',anchor=['given_cut_front'])
        preview = self.read_cut(shelf,slope)
        self.group('shelf','作水平截线')
        self.side_frame(preview)
        self.projections(shelf,slope)

    def exports(self):
        scene = self.s.data
        initial = dict(scene=self.sid,parts={k:pose() for k,e in scene['entities'].items() if e['initial']})
        self.groups[0]['beats'][0]['setup'] = initial
        task = dict(id=self.id,title='2-41 圆锥截切：补水平、侧面投影',statement=STATEMENT,
            source_questions=[],source_image=self.image,
            lesson=dict(id=self.id,initial=initial,groups=self.groups,characters_per_second=16,busy_policy='finish'))
        return scene,task


def build(course):
    item = NotchLesson()
    item.teach()
    scene,task = item.exports()
    relative = f'assets/course_scenes/{item.sid}.json'
    write_json(APP/relative,scene)
    item.clean_image(task['statement'])
    course['scenes'][item.sid] = relative
    course['tasks'] = [t for t in course['tasks'] if t['id']!=item.id]+[task]
    print(task['title'],sum(len(g['beats']) for g in item.groups),'beats',flush=True)
    return {item.sid:scene}


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source',type=Path)
    raw = parser.parse_args().source
    if raw:
        if SOURCE.exists() and SOURCE.read_bytes()!=raw.read_bytes():
            raise SystemExit('Existing archive differs; preserve it for review.')
        if not SOURCE.exists():
            SOURCE.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(raw,SOURCE)
    course = json.loads(CHAPTER.read_text(encoding='utf8'))
    build(course)
    write_json(CHAPTER,course)

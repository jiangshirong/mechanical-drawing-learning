"""Read the supplied gearbox drawing and construct its visible D projection."""
import json
from collections import defaultdict
from hashlib import sha256
from math import pi

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from axonometric_supports import outlines
from build_cut_extra import ProjectionLesson
from course_construction import pose
from course_geometry import APP, ROOT, CrossSection, Manifold, Scene, add_body, circle, cylinder, rect, write_json

SOURCE = ROOT/'学习资料/补充题/传动箱读图8-9/原始照片.jpg'
CHAPTER = APP/'模型/course/part_drawing.json'
ID = 'read-gearbox-8-9'
READ, DRAW = 'read_gearbox_8_9', 'draw_gearbox_8_9_d'
IMAGE = f'assets/course_sources/{ID}-clean.png'
STATEMENT = '回答七问。按原图比例画向视图 D，省略细虚线。'
TITLE = '8-9（2）读传动箱零件图'


def sheet():
    with Image.open(SOURCE) as original:
        image = original.convert('L').transform((1600,1080), Image.Transform.QUAD,
                  (486,40,454,1123,2083,1100,2024,9),Image.Resampling.BICUBIC)
    values = np.asarray(image,dtype=float)
    background = np.asarray(image.filter(ImageFilter.GaussianBlur(18)),dtype=float)
    clean = Image.fromarray(np.uint8(np.clip(255-2.65*np.maximum(0,background-values-3),0,255)))
    erase = ImageDraw.Draw(clean)
    erase.rectangle((30,64,146,115),fill=255)
    erase.rectangle((1460,885,1595,951),fill=255)
    clean.save(APP/IMAGE)
    return clean


def gearbox():
    """Teaching reconstruction from sections and outside views, with smooth holes."""
    owners = {}

    def mark(shape, name):
        result = shape.as_original()
        owners[result.original_id()] = name
        return result

    def rounded(width, height, radius, a, b):
        return CrossSection.square((width-2*radius,height-2*radius),True).offset(radius,
                          circular_segments=48).translate((a,b))

    def along_x(section, start, length):
        # (local width, local height, extrusion) -> (x, y, z).
        return section.extrude(length).rotate((90,0,90)).translate((start,0,0))

    # Radial profile of the upright housing. The sloping shoulder rises to
    # the Ø68 top land; the base retains the Ø87 outside diameter.
    profile = CrossSection([[(0,0),(42,0),(43.5,1.5),(43.5,60.5),(42.8,62.5),
                             (40.6,64.4),(34,65),(34,68),(0,68)]])
    body = mark(profile.revolve(circular_segments=96),'plate')
    body += mark(along_x(rounded(81,50,4,0,40),-57,57),'riser')
    opening = along_x(rounded(66,34,3,0,40),-59,66)
    chamber = cylinder(36,34,centre=(0,0,23))
    body -= mark(opening+chamber,'slot')
    body -= mark(cylinder(21,15,centre=(0,0,55)),'bore')
    body -= mark(cylinder(34,25,centre=(0,0,-1)),'bore')
    body += mark(cylinder(19,6,'y',(-38,-36.5,40)),'ear')
    body -= mark(cylinder(10,15,'y',(-38,-30,40)),'pin')
    body -= mark(cylinder(7,14,'y',(-38,47,40)),'pin')
    body -= mark(cylinder(11.5,4,'y',(-38,34,40)),'pin')
    bevel=Manifold.cylinder(1.5,10,11.5,circular_segments=96).rotate((90,0,0)).translate((-38,-41,40))
    body -= mark(bevel,'pin')
    for u,v in [(0,15),(15,0),(0,-15),(-15,0)]:
        body -= mark(cylinder(2.1,7,'y',(-38+u,-37,40+v)),'holes')
    for y in [-37,37]:
        for z in [19,61]:
            body -= mark(cylinder(1.65,9,'x',(-58,y,z)),'holes')
    for x,y in [(28,0),(0,28),(-28,0),(0,-28)]:
        body -= mark(cylinder(2.5,14,centre=(x,y,56)),'holes')
    for r,inside in [(2.5,33),(4,36.5)]:
        for start in (-46,inside):
            body -= mark(cylinder(r,46-inside,'x',(start,0,7.5)),'counter')
        for start in (-inside,46):
            body -= mark(cylinder(r,46-inside,'y',(0,start,7.5)),'counter')
    assert len(body.decompose()) == 1 and body.volume() > 0
    return body, owners


class Exercise(ProjectionLesson):
    def __init__(self):
        self.id = ID
        self.sid = READ
        self.s = Scene(READ,layout='paper',views=('front',))
        self.groups,self.guides = [],[]
        self.camera = dict(yaw=-.75,pitch=.46)
        self.provenance = dict(kind='user_supplied_supplement',source=SOURCE.relative_to(ROOT).as_posix(),
                               sha256=sha256(SOURCE.read_bytes()).hexdigest(),units='mm')
        self.s.data['provenance'] = dict(self.provenance,note='用户照片经透视校正及局部亮度校正。')
        self.s.entity('figure',image=IMAGE,rect=[0,0,160,108],ink='263747')

    def reading(self):
        def read(key,text,box,marks):
            previous = list(self.s.data['entities'])
            reveal = []
            for i,(x,y,w,h) in enumerate(marks):
                reveal.append(self.ink(f'{key}_{i}',rect(x,y,w,h),guide=True))
            self.beat(key,text,reveal,[p for p in previous if p!='figure'],anchor=reveal)
            self.groups[-1]['beats'][-1]['setup'] = dict(view_box=box)

        self.group('views','认四个图形')
        self.beat('question',STATEMENT,kind='problem',anchor=[])
        read('title','① 标题栏写着「传动箱」，材料是 HT150，比例为 1∶1.5。',
             [90,87,71,24],[(116,97.7,29,7)])
        read('count','① 数一数，共有四个图形。上面是主视和左视，下面是俯视和局部视图 A。',
             [-2,5,118,103],[(7.5,7,66,42),(68,13,44,34),(6,50,50,57),(82,54,25,19)])
        read('front','① 主视是全剖视图。剖切穿过箱体，斜线标出切到的箱壁，中间留白是内腔。',
             [5,7,70,44],[(19.5,19.1,8.1,2.6),(49.3,21.6,3.1,12.3)])
        read('plan','① 俯视用局部剖视。左端两处剖开露出孔壁，波浪线外保留外形。',
             [4,49,61,57],[(19,66,15.4,3.4),(19,89.9,14.8,3.6)])
        read('side','① 左视用普通视图，画出了矩形开口和周围的安装孔。',
             [68,11,47,39],[(82.5,21.5,22.2,10.8)])
        read('a','② A 是局部视图。俯视图下方的 A 箭头定方向，小圆图只画箭头所指的圆形凸缘。',
             [17,52,94,55],[(24.8,103.7,4.5,3.7),(88,55,14,18)])

        self.group('details','读螺孔、K 线和粗糙度')
        read('m4','③ 左视开口的四个角各有一孔，标记 4×M4-7H。因此 M4-7H 有四个。',
             [67,12,48,38],[(68.5,33.8,11.5,4.1),(81,19.8,25.5,14.2)])
        read('m6','③ 俯视标注 4×M6-7H，表示上端面有四个等分螺孔。',
             [11,51,49,51],[(47.5,61.6,8.6,5),(36.1,69,13,21)])
        read('k','④ K 是矩形内腔侧壁与圆筒内壁之间的过渡线。',
             [15,15,49,26],[(33.1,22.1,3.6,9.2)])
        read('fine','⑤ 对照标注尖端。上部 Ø42H7 和下部 Ø68H7 的圆柱孔面要求最细，标注均为 Ra 1.6。',
             [6,6,67,45],[(41.8,7.3,3.7,6.5),(27,32.5,10,3.7)])
        read('coarse','⑤ 图中最大的 Ra 是 12.5。下部小孔、所指外表面和技术要求中的倒角面均取这个值。',
             [8,25,63,26],[(39.7,34.5,8.1,3.5),(52,34.5,10.5,9)])
        read('m5position','⑥ A 中四个 M5-7H 孔的中心落在 Ø30±0.25 的分布圆上，每隔 90° 一个。',
             [77,51,36,24],[(89.3,60.4,11.5,11.4),(82.5,70,9,2.5)])
        read('m4position','⑥ 四个 M4-7H 孔用矩形孔距定位。左视横向为 74±0.25，竖向为 42±0.25。',
             [68,11,47,39],[(74.6,20.4,3.2,13.1),(81.9,40.2,23.7,2.2)])
        self.group('direction','认清 D 的方向')
        read('direction','⑦ 在左视图右边找到 D。沿箭头向左看，方向与主视相同。现在画完整箱体的外形。',
             [67,12,50,38],[(109.5,24,3.6,3.3)])

    def construct_d(self):
        self.sid = DRAW
        self.s = Scene(DRAW,views=('front',))
        self.guides.clear()
        self.s.data['provenance'] = dict(self.provenance,note='向视图按印刷剖视、视图 A 及左视推构，未标外形细节用教学近似。')
        self.s.data['parameters'] = dict(orientation=[0,1,0],original_scale=[1,1.5],
                                         overall_height=68,main_diameter=87,offset_left=57,
                                         boss_position=[-38,40],m5_pitch_diameter=30)
        body,owners = gearbox()
        add_body(self.s,'body',body,project_views=False)
        projection = outlines(body,owners)['front']
        visible = {key:lines for (key,style),lines in projection.items() if style=='solid'}
        self.camera = dict(yaw=-.60,pitch=.35)
        self.group('draw','画向视图 D')
        self.beat('solid','先在模型上找到朝向自己的圆形凸缘和下部小孔。转到正视，就能和 D 的轮廓对照。')
        self.groups[-1]['beats'][-1]['setup'] = dict(scene=DRAW,parts={'body':pose()},view_box=[-67,-81,123,92])
        self.camera = dict(yaw=0.,pitch=0.)
        name = self.s.label('name','D',[6,-75],size=19,fixed=True,visible=False,ink='263747')
        vert = self.ink('axis_main',[[0,5],[0,-72]],style='axis')
        limits = self.guide('height',[-61,-68],[47,-68])
        bottom = self.guide('bottom',[-61,0],[47,0])
        self.chain('locate','先画主孔轴线和底边，向上取总高 68。纸上按 1∶1.5 换算，每 3 mm 实长画 2 mm。',
                   [[name],[vert],[bottom,limits]])

        shapes = defaultdict(list)
        for part,lines in visible.items():
            for i,points in enumerate(lines):
                # Use clean analytic strokes for the four identical screw
                # holes and the two exposed circular openings.
                cx,cy=-38,-40
                if part in ['pin','ear','holes','counter']:
                    if part=='pin': continue
                    if part=='counter' and all(abs(x)<4.1 for x,y in points): continue
                    if part=='holes' and all(min(np.hypot(x-a,y-b) for a,b in
                         [(cx+15,cy),(cx-15,cy),(cx,cy+15),(cx,cy-15)])<3 for x,y in points):
                        continue
                if part=='ear' and all(abs(np.hypot(x-cx,y-cy)-19)<.1 for x,y in points):
                    continue
                shapes[part].append(self.ink(f'd_{part}_{i}',points))
        self.chain('outline','从主视照取高度，外宽对照俯视。先画圆筒外缘，再接左侧箱体。',[
                   shapes['plate']+shapes['counter'],shapes['riser']+shapes['ear'],shapes['slot']+shapes['bore']+shapes['holes']],
                   final_hide=[bottom,limits])
        center = self.dots('port_center',[-38,-40])
        reach = self.guide('center_height',[-62,-40],[-38,-40])
        plumb = self.guide('center_offset',[-38,4],[-38,-40])
        flange = self.ink('d_flange',circle(19,(-38,-40)))
        bore = self.ink('d_bore',circle(10,(-38,-40)))
        self.chain('port','从主轴向左量 38，从顶面向下量 28，定圆心。按 A 画 Ø38 凸缘，按俯视画 Ø20 孔。',
                   [[reach,plumb],[center],[flange],[bore]],final_hide=[reach,plumb,center])
        mouth=self.ink('d_mouth',circle(11.5,(-38,-40)))
        far=self.ink('d_far',circle(7,(-38,-40)))
        self.chain('rims','对照模型：大孔外侧有一圈孔口边，透过大孔还能看见背面 Ø14 的小孔。',[[mouth],[far]])
        pitch = self.ink('pitch',circle(15,(-38,-40)),style='axis')
        axes=[self.ink('port_axis_h',[[-60,-40],[-16,-40]],style='axis'),
              self.ink('port_axis_v',[[-38,-62],[-38,-18]],style='axis')]
        screw_centers = [(-38+x,-40+y) for x,y in [(0,-15),(15,0),(0,15),(-15,0)]]
        marks = self.dots('d_screw_centers',*screw_centers)
        screws = [self.ink('d_screw'+str(i),circle(2.1,xy)) for i,xy in enumerate(screw_centers)]
        major = [self.ink('d_thread'+str(i),circle(2.5,xy,start=pi/8,end=13*pi/8),style='thin') for i,xy in enumerate(screw_centers)]
        self.chain('screws','在 Ø30 的分布圆上定四个孔心。螺纹孔用粗实线小圆和约四分之三圈的细实线表示。',[
                   [pitch,*axes],[marks],screws,major],final_hide=[marks])
        small_axis = self.guide('small_level',[-17,-7.5],[0,-7.5])
        hole = [self.ink(f'd_lower_{r}',circle(r,(0,-7.5))) for r in [2.5,4]]
        lower_axis=self.ink('lower_axis',[[-6,-7.5],[6,-7.5]],style='axis')
        self.chain('lower','下部小孔与主轴对正，孔心比底面高 7.5。按主视标注画可见的孔口与沉孔。',[
                   [small_axis],hole,[lower_axis]],final_hide=[small_axis])
        self.beat('final','保留从 D 方向能看见的边和中心线，细虚线省略。',
                  hide=[p for p in self.guides if p!=pitch],anchor=[])

    def export(self):
        sheet()
        self.reading()
        read = self.s.data
        self.construct_d()
        initial = dict(scene=READ,parts={'figure':pose()},view_box=[-2,-2,164,112])
        self.groups[0]['beats'][0]['setup'] = initial
        return [read,self.s.data],dict(id=ID,title=TITLE,statement=STATEMENT,source_questions=[],source_image=IMAGE,
                lesson=dict(id=ID,initial=initial,groups=self.groups,characters_per_second=16,busy_policy='finish'))


def build(course):
    scenes,task = Exercise().export()
    for scene in scenes:
        sid = scene['id']
        dst = f'assets/course_scenes/{sid}.json'
        course['scenes'][sid] = dst
        write_json(APP/dst,scene)
    course['tasks'] = [row for row in course['tasks'] if row['id']!=ID]+[task]
    return {s['id']: s for s in scenes}


if __name__ == '__main__':
    chapter=json.loads(CHAPTER.read_text(encoding='utf8'))
    build(chapter)
    write_json(CHAPTER,chapter)

"""Fit one rigid drafting template to the visible 2-46 (2) front curve."""
from math import atan2, cos, degrees, pi, radians, sin

from course_construction import pose
from drafting_triangle import OUTLINE, RECT, SVG, rim


# A single fixed scale relates the photographed ruler to the undimensioned
# exercise. Only translation and rotation may change between pencil strokes.
SCALE = .8670724468078292
JOIN_1, JOIN_2 = -6.504564297608797, 11.040639072351778
PARKED = (68., -6., 0.)


def tangent(t):
    a,b = rim(t-.00002),rim(t+.00002)
    return degrees(atan2(b[1]-a[1],b[0]-a[0]))


def transform(setting, local):
    dx,dy,angle=setting
    a=radians(angle)
    x,y=local
    return dx+SCALE*(x*cos(a)-y*sin(a)), dy+SCALE*(x*sin(a)+y*cos(a))


def fit(t, point, heading):
    angle=(heading-tangent(t))%360
    x,y=transform((0,0,angle),rim(t))
    return point[0]-x,point[1]-y,angle


def rim_parameter(setting, y, interval):
    lo,hi=interval
    assert transform(setting,rim(lo))[1]<=y<=transform(setting,rim(hi))[1]
    for _ in range(42):
        t=(lo+hi)/2
        if transform(setting,rim(t))[1]<y:lo=t
        else:hi=t
    return (lo+hi)/2


MIDDLE = fit(13.02070170670457,(0.,0.),90)
INTERVALS = {'upper':(2.,10.),'middle':(9.,17.8),'lower':(3.,9.)}


def fit_at_join(t, y):
    j=rim_parameter(MIDDLE,y,INTERVALS['middle'])
    return fit(t,transform(MIDDLE,rim(j)),MIDDLE[2]+tangent(j))


UPPER = fit_at_join(8.042201349071146,JOIN_1)
LOWER = fit_at_join(5.421474386999455,JOIN_2)


def tool_pose(setting, visibility=1):
    x, y, angle = setting
    return dict(visibility=visibility, draw=1, move=[x, y, 0], angle=angle)


def rim_point(origin, setting, y, interval):
    local=rim(rim_parameter(setting,y,interval))
    x,ry=transform(setting,local)
    return [origin[0]+x,origin[1]+ry]


def context_parts(example):
    return [k for k in example.s.data['entities']
            if k.startswith(('given_top_', 'given_side_')) or k in ('miter', 'view_names')]


def teach_template(example, curve, dots, result):
    project = lambda a: example.project(example.world(curve.point(a)), 'front')
    center = project(pi/2)
    source_points = [project(a*pi) for a in (0, .29, .5, .71, 1)]
    sheet = example.s
    tool = sheet.entity('drawing_triangle', visible=False, paper_tool=dict(
        image=SVG, source_photo='学习资料/教具/三角曲线板/实物照片.jpg',
        origin=center, scale=SCALE, local_rect=RECT, outline=[list(p) for p in OUTLINE]))
    labels = sheet.entity('template_points', visible=False, ink='9a4f24', labels=[
        dict(view='front', text=n, at=[x+1.6,y+.6], size=18, fixed=True, background=False)
        for n,(x,y) in zip('①②③④⑤', source_points)])

    def step(key, text, parts, duration, anchors, frames=()):
        example.beat(key, text, anchor=anchors)
        beat = example.groups[-1]['beats'][-1]
        beat.update(display_layout='paper', focus=[])
        beat['teaching']['visual_evidence'] = list(dict.fromkeys([*parts,*anchors]))
        beat['action'] = dict(parts=parts, duration=duration, keyframes=list(frames))
        return beat

    intro = step('ruler-intro', '看镂空左侧的大弯。绿色这一小段，等会儿贴到①、②上。',
                 {tool:tool_pose(PARKED),'template_edge_upper':pose()}, 1.15, [labels,'template_edge_upper'],
                 [dict(at=.4,parts={tool:tool_pose(PARKED),'template_edge_upper':pose(1,0)})])
    intro['setup'] = dict(view_box=[center[0]-59,-69,209,244],
                          parts={k:pose(0) for k in context_parts(example)} |
                                {tool:tool_pose(PARKED,0), labels:pose()})
    sections = [
        ('upper', UPPER, -20, JOIN_1, -20, JOIN_1+2.6,
         '转动尺子，让这段绿边贴住①、②，顺着它看向③。',
         '按住尺子，从①描过②。趁尺边还合适，先停笔。'),
        ('middle', MIDDLE, JOIN_1, JOIN_2, JOIN_1-3.5, JOIN_2+2.2,
         '挪动尺子，让尺边贴住红色线尾，再对准③。',
         '从停笔处接画，一笔经过③。③最靠右，笔尖经过这里时竖直向下。'),
        ('lower', LOWER, JOIN_2, 20, JOIN_2-3.5, 20,
         '再转一次尺子。贴住红色线尾，同时对准④、⑤。',
         '从线尾接画，经过④，收到⑤。'),
    ]
    strokes = []
    last_edge = None
    previous_setting = None
    previous_interval = None
    for tag, setting, start, end, edge_start, edge_end, fit_text, trace_text in sections:
        interval=INTERVALS[tag]
        first,last=(rim_parameter(setting,y,interval) for y in (edge_start,edge_end))
        edge=sheet.entity('template_edge_'+tag,visible=False,ink='0a8779',tool_edge=dict(
            owner=tool, points=[list(rim(first+(last-first)*i/48)) for i in range(49)]))
        stroke = example.ink('template_stroke_'+tag, [
            rim_point(center,setting,start+(end-start)*i/48,interval) for i in range(49)])
        sheet.data['entities'][stroke]['pencil_tip'] = True
        strokes.append(stroke)
        remove_edge = {last_edge:pose(0)} if last_edge else {}
        tail = {}
        if previous_setting:
            overlap = example.ink('template_overlap_'+tag,[
                rim_point(center,previous_setting,start-3.5+3.5*i/12,previous_interval) for i in range(13)])
            sheet.data['entities'][overlap].update(ink='b14943')
            sheet.data['entities'][overlap]['paths']['front'][0]['width'] = 3.4
            tail = {overlap:pose()}
        stationary = {tool:tool_pose(setting)}
        movement=step('ruler-fit-'+tag, fit_text, {**remove_edge, **stationary, **tail, edge:pose()}, 2.25,
             [edge,*tail], [dict(at=.13,parts={**remove_edge,**tail,edge:pose()}),dict(at=.25,parts={})])
        if tag=='upper':
            movement['action']['view_box']=[center[0]-60,-55,154,120]
        step('ruler-trace-'+tag, trace_text, {stroke:pose(),**{k:pose(0) for k in tail}}, 2.25, [stroke],
             [dict(at=0.,parts={stroke:pose(1,0),**{k:pose(0) for k in tail}})])
        last_edge = edge
        previous_setting = setting
        previous_interval = interval
    finish = {k:pose(0) for k in [*dots,*strokes,labels,last_edge]}
    lifted=tool_pose((LOWER[0]+28,LOWER[1]-16,LOWER[2]),0)
    step('outer_upper-draw', '移开尺子。这条相贯线从正面可见，画实线。',
         {**finish,tool:lifted,result:pose()}, 1.1, [result],
         [dict(at=.02,parts={last_edge:pose(0)}),dict(at=.83,parts={tool:lifted}),
          dict(at=.99,parts={})])


def restore_views(example, beat):
    beat['setup'] = dict(view_box=[], parts={k:pose() for k in context_parts(example)})

"""The geometry vocabulary before the first cutting exercise."""
import json

from course_construction import pose
from course_geometry import APP, Manifold, Scene, add_body, tri_quad, write_json

CHAPTER = 'intersection_plane'
SCENE = 'cut_concept'
GROUP = 'meaning'


def geometry():
    scene = Scene(SCENE,layout='space',views=('front',))
    outline_xy = [(-24,-18),(24,-18),(24,18),(-24,18)]
    z = lambda x: 25+.375*x
    rim = [[x,y,z(x)] for x,y in outline_xy]
    bottom = [[x,y,0] for x,y in outline_xy]
    top = [[x,y,54] for x,y in outline_xy]
    add_body(scene,'prism',Manifold.hull_points(bottom+top),project_views=False)
    add_body(scene,'retained',Manifold.hull_points(bottom+rim),visible=False,project_views=False)
    add_body(scene,'removed',Manifold.hull_points(rim+top),visible=False,project_views=False,color='7394a9')
    plane = [[x,y,z(x)] for x,y in [(-35,-28),(35,-28),(35,28),(-35,28)]]
    scene.entity('cutting_plane',world=[plane+[plane[0]]],mesh=tri_quad(*plane),
                 opacity=.42,color='68d6c7',visible=False,role='attention')
    # The two emphasis layers lie just above the matching closed mesh face.
    lift = lambda offset: [[x,y,h+offset] for x,y,h in rim]
    scene.entity('section_face',mesh=tri_quad(*lift(.08)),visible=False,
                 color='61bcab',role='attention')
    border = lift(.18)
    scene.entity('intersection',world=[border+[border[0]]],visible=False,
                 color='ffcb77',role='attention')
    # A narrow strip keeps the finished boundary legible at small window sizes.
    inner = [[.972*x,.972*y,z(.972*x)+.18] for x,y,_ in rim]
    scene.entity('intersection_ink',mesh=sum((tri_quad(border[i],border[(i+1)%4],inner[(i+1)%4],inner[i])
                 for i in range(4)),[]),visible=False,color='ffc164',role='attention')
    scene.data['parameters'] = {'plane_height_at_centre':25,'plane_x_slope':.375,'section_vertices':rim}
    scene.data['provenance'] = {'kind':'teaching_geometry','units':'mm','note':'独立概念示意；截面与截交线来自同一个斜截平面。'}
    return scene.data


def apply(course):
    scene = geometry()
    path = f'assets/course_scenes/{SCENE}.json'
    course['scenes'][SCENE] = path
    write_json(APP/path,scene)
    concept = course['concept']
    initial = {'scene':SCENE,'parts':{k:pose(e['initial']) for k,e in scene['entities'].items()}}
    camera = {'yaw':.58,'pitch':.55}

    def beat(key,text,anchor,action=None,**fields):
        action = action or {}
        return dict(id=f'{CHAPTER}:{GROUP}:{key}',scene=SCENE,kind='normal',text=text,
                    action=action,focus=[],anchor=anchor,source_questions=[],camera=camera,**fields,
                    teaching=dict(learner_question=text,visual_evidence=anchor,evidence_scene=SCENE,
                                  resolved_uncertainty=text))

    shift = [0,-5,23]
    cut = {'duration':1.65,'keyframes':[
        {'at':0.,'parts':{'prism':pose(0),'cutting_plane':pose(0),'retained':pose(),'removed':pose()}},
        {'at':.99,'parts':{'removed':{**pose(),'move':shift}}},
    ],'parts':{'removed':{**pose(0),'move':shift}}}
    beats = [
        beat('context','用一个平面切过棱柱，会留下什么？',['prism'],setup=initial),
        beat('plane','穿过棱柱的这张浅绿色平面，叫截平面。',['cutting_plane'],
             {'duration':.8,'parts':{'cutting_plane':pose()}}),
        beat('section','移开切掉的部分，露出的绿色平面区域叫截面。',['section_face'],
             {**cut,'parts':{**cut['parts'],'section_face':pose()}}),
        beat('line','截面周围的黄色边界叫截交线。它是截平面和立体原来表面的交线。',['intersection'],
             {'duration':1.4,'keyframes':[{'at':0.,'parts':{'intersection':pose(1,0)}},
                                        {'at':.86,'parts':{'intersection':pose()}}],
              'parts':{'intersection':pose(),'intersection_ink':pose()}}),
    ]
    # Preserve every existing example's start when advancing from the new scene.
    concept['groups'] = [dict(id=GROUP,title='什么是截交线',scene=SCENE,beats=beats),
                         *(g for g in concept['groups'] if g['id']!=GROUP)]
    concept['initial'] = initial
    if 'beginner_review' in course:
        course['beginner_review']['beats'] = [*(b['id'] for b in beats),
            *(id for id in course['beginner_review']['beats'] if not id.startswith(f'{CHAPTER}:{GROUP}:'))]
    return {SCENE:scene}


if __name__=='__main__':
    path = APP/f'模型/course/{CHAPTER}.json'
    course = json.loads(path.read_text(encoding='utf8'))
    apply(course)
    write_json(path,course)

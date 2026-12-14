"""Construct the miter from the two given views in the sloped-body lesson."""
import json

from course_basic_teaching import anchor, trace_in_order
from course_cut_teaching import guide, screen
from course_geometry import APP, Scene, path, write_json
from course_pedagogy import Review, normalize


def apply(course, scene):
    sheet = Scene(scene['id'])
    sheet.data = scene
    params = scene['parameters']
    half_depth = params['depth_bottom'] / 2
    width = 2 * half_depth
    # Left view x and unfolded top view y both increase towards the front.
    # The back of the part is the left edge of the future side view.
    start = anchor('left', -half_depth, 'top', half_depth)
    end = anchor('left', half_depth, 'top', -half_depth)
    top_corner = screen('top', [params['length'] / 2, half_depth])
    # Extend past K so a real length of the ruler leg can line up with the guide.
    reference_end = anchor('left', -half_depth + width/4, 'top', half_depth)
    guide(sheet, 'miter_reference', top_corner, reference_end, ink='74838d')
    scale = width / 91  # Leg of the drafting triangle in its native SVG coordinates.
    ruler = 'miter_set_square'
    sheet.entity(ruler, visible=False, paper_tool=dict(
        image='assets/icons/drafting_curve_triangle.svg', sheet_origin=start,
        local_rect=[-scale, -92*scale, 94*scale, 94*scale],
        outline=[[0,-width],[width,-width],[0,0]]))
    sheet.entity('miter_start', visible=False, sheet_mark=dict(at=start, text='K'), ink='b25d26')
    scene['entities'].pop('corner_miter', None)  # Draw new pencil ink on top of the plastic edge.
    sheet.entity('corner_miter', visible=False, pencil_tip=True, ink='74838d',
                 sheet_paths=[path([start, end], 'thin')])
    x, _, z = params['method_corner']
    # Extend the height line across the side view. Its end must not give away p″.
    guide(sheet, 'height_carrier', screen('front',[x,-z]), screen('left',[half_depth,-z]))

    review = Review({'combination':course}, {scene['id']:scene})
    group = review.group('combination', 'slope')
    new_steps = ('miter-start', 'miter-place', 'miter-draw')
    group['beats'][:] = [b for b in group['beats'] if b['id'].rsplit(':',1)[-1] not in new_steps]
    start_step = review.add('combination','slope','miter-start',
        '俯视图上边向右延长，在空白处选 K。侧视图左边界在 K 正上方。',
        after='parts', action=trace_in_order(['miter_reference','miter_start'],1.6),
        focus=['miter_reference','miter_start'])
    start_step['anchor'] = ['miter_start']
    def ruler_pose(dx, dy, angle, visible):
        return dict(move=[dx,dy,0], angle=angle, visibility=visible, draw=1.)
    fitted = ruler_pose(0,0,90,1)
    place_step = review.add('combination','slope','miter-place',
        '三角尺的直角边贴住水平线，45° 尖角对准 K，斜边朝右下。',
        after='miter-start', focus=[ruler,'miter_start'], action=dict(
            duration=1.65, parts={ruler:fitted}, keyframes=[
                dict(at=0.,parts={ruler:ruler_pose(-4,-10,79,0)}),
                dict(at=.22,parts={ruler:ruler_pose(-4,-10,79,1)})]))
    done = dict(visibility=1.,draw=1.)
    draw_step = review.add('combination','slope','miter-draw',
        '按住尺子，从 K 沿斜边向右下画细线。其余点也用这条 45° 线转向。',
        after='miter-place', focus=['corner_miter'], action=dict(duration=2.4,
            keyframes=[dict(at=0.,parts={'corner_miter':dict(visibility=1.,draw=0.)}),
                       dict(at=.78,parts={'corner_miter':done}),
                       dict(at=.86,parts={ruler:fitted})],
            parts={'corner_miter':done,ruler:ruler_pose(0,-3,90,0)}))
    depth = review.beat('combination:slope:point-depth')
    depth.update(text='从 p 向右画到 45° 线，再向上画。与 p′ 的等高线相交，得到 p″。',
                 action=trace_in_order(['corner_depth','depth_carrier','derived_corner'],2.8),
                 focus=['corner_depth','depth_carrier','derived_corner'], anchor=['derived_corner'])
    clear = review.beat('combination:slope:outer')['action']['parts']
    clear.update({key:dict(visibility=0.) for key in ('miter_start','miter_reference')})
    # Regenerate the same teaching metadata as the upstream concept author,
    # without renormalizing other groups or the independent exam solutions.
    changed = dict(group, beats=[start_step,place_step,draw_step,depth])
    normalize(Review({'combination':{'concept':{'groups':[changed]}}},review.scenes))
    course['beginner_review']['beats'] = [b['id'] for g in course['concept']['groups'] for b in g['beats']]


if __name__ == '__main__':
    chapter = APP/'模型/course/combination.json'
    scene_file = APP/'assets/course_scenes/combination_slope.json'
    course, scene = [json.loads(p.read_text(encoding='utf8')) for p in (chapter,scene_file)]
    apply(course, scene)
    write_json(chapter, course)
    write_json(scene_file, scene)

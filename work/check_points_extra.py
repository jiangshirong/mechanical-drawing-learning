"""Independent projection and source checks for the photographed 2-2 problem."""
from copy import deepcopy
import hashlib
import json
from math import dist

from build_points_extra import APP, AXON, KNOWN, ORTHO, POINTS, SOURCE, SOURCE_IMAGE, TASK, axon


def main():
    config = json.loads((APP / '模型/points_questions.json').read_text(encoding='utf8'))
    task = config['tasks'][0]
    scenes = {key: json.loads((APP / path).read_text(encoding='utf8')) for key, path in config['scenes'].items()}
    checks = []
    def check(name, ok):
        checks.append({'check': name, 'passed': bool(ok)})
    e = scenes[ORTHO]['entities']
    expected = {
        'A': {'front': [-44, -40], 'side': [48, -40], 'top': [-44, 48]},
        'B': {'front': [-20, -27], 'top': [-20, 0], 'side': [0, -27]},
        'C': {'front': [0, -18], 'side': [22, -18], 'top': [0, 22]},
        'D': {'top': [0, 29], 'side': [29, 0], 'front': [0, 0]},
    }
    for key, views in expected.items():
        missing = next(v for v in views if v not in KNOWN[key])
        for view in KNOWN[key]:
            data = e[f'given_{key}_{view}']
            check(f'{key} given {view} preserves printed position', data['dots']['front'][0] == views[view] and data['initial'] == 1)
        check(f'{key} third projection correct and initially hidden', e['answer_' + key]['dots']['front'][0] == views[missing]
              and e['answer_' + key]['initial'] == 0)
        check(f'{key} 3D point and diagram share coordinates', e['space_' + key]['world_dots'] == [POINTS[key]])
        check(f'{key} axonometric point from same 3D position', dist(scenes[AXON]['entities']['axon_' + key]['dots']['left'][0], axon(POINTS[key])) < 1e-9)
    check('A horizontal lies at both construction guides', e['guide_A_depth']['paths']['front'][0]['points'][-1] == [-44, 48]
          and e['guide_A_align']['paths']['front'][0]['points'][-1] == [-44, 48])
    check('C turn is on 45 degree line', e['guide_C_drop']['paths']['front'][0]['points'][-1] == [22, 22])
    check('C horizontal lies on YH', e['guide_C_depth']['paths']['front'][0]['points'][-1] == [0, 22])
    check('B belongs to V, C to W, D to Y', POINTS['B'][1] == 0 and POINTS['C'][0] == 0 and POINTS['D'][0] == POINTS['D'][2] == 0)
    axes = [axon([1, 0, 0]), axon([0, 1, 0]), axon([0, 0, 1])]
    check('axonometric directions are equally scaled and 120 degrees apart',
          all(abs(sum(x*x for x in p)-1) < 1e-9 for p in axes)
          and all(abs(sum(a*b for a, b in zip(axes[i], axes[j]))+.5) < 1e-9 for i,j in ((0,1),(1,2),(0,2))))
    beats = [b for g in task['lesson']['groups'] for b in g['beats']]
    check('38 stable unique beats in five groups', len(beats) == len({b['id'] for b in beats}) == 38 and len(task['lesson']['groups']) == 5)
    check('all known objects ready with question', task['lesson']['initial'] == beats[0]['setup'])
    stable = deepcopy(task['lesson']['initial'])
    for b in beats:
        setup = b.get('setup')
        if setup:
            stable = deepcopy(setup)
        states = [*b.get('action', {}).get('keyframes', []), b.get('action', {})]
        for change in states:
            for key, pose in change.get('parts', {}).items():
                check(b['id'] + ' valid entity ' + key, key in scenes[stable['scene']]['entities'])
                stable['parts'][key].update(pose)
        if b['id'] == TASK + ':a-clean':
            check('A result survives cleanup', stable['parts']['answer_A']['visibility'] == 1 and stable['parts']['space_A']['visibility'] == 1)
            check('later answers remain hidden', all(stable['parts']['answer_' + key]['visibility'] == 0 for key in 'BCD'))
    check('final scene contains all four completed points', all(stable['parts']['axon_' + k]['visibility'] == 1 for k in POINTS))
    check('final construction routes removed', all(p['visibility'] == 0 for k,p in stable['parts'].items() if k.startswith(('route_', 'measure_'))))
    source = config['sources'][TASK]
    check('raw upload archived with matching hash', hashlib.sha256(SOURCE.read_bytes()).hexdigest() == source['sha256'])
    check('question uses clean diagram asset', task['source_image'] == SOURCE_IMAGE and (APP / SOURCE_IMAGE).is_file())
    check('question retains original task requirements', '第三投影和直观图' in task['source_statement'])
    check('unmeasured distances labelled teaching scale', '无题给尺寸' in source['scale_basis'])
    report = APP / 'qa/points-extra-geometry.json'
    report.write_text(json.dumps(checks, ensure_ascii=False, indent=2), encoding='utf8')
    bad = [c for c in checks if not c['passed']]
    print(json.dumps({'checks': len(checks), 'failures': bad}, ensure_ascii=False))
    assert not bad, bad


if __name__ == '__main__':
    main()

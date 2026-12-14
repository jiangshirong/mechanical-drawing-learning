"""Verify the published map against the author files and an isolated rebuild."""
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile
import json

from build_navigation import APP, build, load


def timeline(courses):
    """Compare state on both sides of a split or join, including animated waypoints."""
    result=defaultdict(list)
    for course in courses:
        lesson=course['concept']
        state=lesson['initial']
        for group in lesson['groups']:
            for beat in group['beats']:
                action=beat.get('action',{})
                for patch in [beat.get('setup',{}),*action.get('keyframes',[]),action]:
                    if patch.get('scene',state['scene'])!=state['scene']:
                        state=dict(scene=patch['scene'],parts={})
                    state=dict(scene=state['scene'],view_box=patch.get('view_box',state.get('view_box',[])),
                               parts=state['parts']|patch.get('parts',{}))
                    result[beat['id']].append(state)
    return result


def tasks(courses):
    return Counter(json.dumps(t,sort_keys=True) for c in courses for t in c['tasks'])


def main():
    files=APP/'模型'
    registry=load(files/'course_registry.json')
    chapters=registry['chapters']
    graph=load(APP/'assets/knowledge_map.json')
    assert len(graph['groups'])==5 and len(chapters)==len(graph['nodes'])==13
    assert [n['id'] for n in graph['nodes']]==list(chapters)
    for edge in graph['edges']:
        assert chapters[edge['from']]['order']<chapters[edge['to']]['order']
    original=[load(f) for f in (files/'course').glob('*.json')]
    output=[]
    for n in graph['nodes']:
        c=chapters[n['id']]
        assert n['sections']==c['sections'] and n['tasks']==c['tasks']
        if c['legacy']: continue
        course=load(APP/c['course'])
        assert len(course['concept']['groups'])==c['sections']
        assert len(course['tasks'])==c['tasks']
        for item in course['observations']:
            stem=item.get('preview',n['id']+'-'+item['id'])
            assert (APP/'assets/observation_previews'/f'{stem}.png').is_file(),stem
        if 'topics' in course:
            assert [k for t in course['topics'] for k in t['tasks']]==[t['id'] for t in course['tasks']]
        output.append(course)
    assert tasks(original)==tasks(output)
    assert timeline(original)==timeline(output)
    with TemporaryDirectory() as directory:
        temp=Path(directory)
        targets=[Path('模型/course_registry.json'),Path('assets/knowledge_map.json')]
        targets.extend(Path(chapters[k]['course']) for k in registry['reorganized'])
        for f in [*files.glob('course/*.json'),*files.glob('*_learning.json'),*files.glob('*_questions.json'),files/'line_practice.json']:
            target=temp/f.relative_to(APP)
            target.parent.mkdir(parents=True,exist_ok=True)
            copyfile(f,target)
        build(temp)
        for name in targets:
            assert (temp/name).read_bytes()==(APP/name).read_bytes(),name
    print('Navigation verified:',len(chapters),'chapters,',sum(c['sections'] for c in chapters.values()),
          'sections,',sum(c['tasks'] for c in chapters.values()),'entries,',len(timeline(output)),'shared-player beats')


if __name__=='__main__':
    main()

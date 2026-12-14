"""Check photo coverage and rebuild all December exercises in isolation."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from unittest.mock import patch

import build_workbook as author
import workbook_lesson as lesson
import workbook_details as details

APP = author.APP
SOURCE = lesson.ARCHIVE
BATCH = 'qa/workbook-cases.json'


def read(file):
    return file.read_text(encoding='utf8')


def data(file):
    return json.loads(read(file))


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def photos():
    files = {
        'axonometric-2':[1], 'axonometric-3':[2], 'line-frontal-2-6':[28],
        'book-2-7-1':[29,39], 'book-2-7-2':[30,39],
        'plane-pentagon-2-11':[31], 'plane-point-by-distances-2-12':[32],
        **{f'basic-surface-2-{i}':[33] for i in range(26,30)},
        'cut-prism-2-30':[34], 'book-2-32':[35,36,40], 'book-2-33':[37,40],
        'book-2-34':[38,41], 'book-2-36':[42], 'combination-4-2-1':[43],
        **{f'book-4-{n}-{i}':[41+n] for n in range(5,9) for i in range(1,5)},
        **{f'book-4-9-{i}':[50 if i<=2 else 51] for i in range(1,5)},
        'book-5-2-1':[53], 'book-5-2-2':[53], 'book-6-8':[54], 'book-6-9':[54],
        'book-6-10':[55], 'book-7-1-1':[56], 'book-7-1-2':[56], 'book-7-3':[57]
    }
    assert len(files)==45
    assert {i for numbers in files.values() for i in numbers} == {int(p.stem) for p in SOURCE.glob('*.jpg')} - {52}
    return files


def rebuild(chapters, expected):
    with TemporaryDirectory() as tmp, ExitStack() as stack:
        root=Path(tmp)
        for f in [*chapters, 'assets/fonts/msyh.ttc']:
            (root/f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(APP/f,root/f)
        for f in ['qa','assets/course_scenes','assets/course_sources']:
            (root/f).mkdir(parents=True, exist_ok=True)
        for mod in [author,lesson,details]:
            stack.enter_context(patch.object(mod,'APP',root))
        # Rebuild from chapters without the new tasks, including legacy sources.
        for f in chapters:
            course=data(root/f)
            course['tasks']=[t for t in course['tasks'] if not t['id'].startswith('book-')]
            for key in [k for k in course['scenes'] if k.startswith('book_')]:
                del course['scenes'][key]
            if f.name in author.FILES.values():
                for key in [k for k in course['sources'] if k.startswith('book-')]:
                    del course['sources'][key]
            author.write_json(root/f,course)
        author.build()
        for f in [*chapters,BATCH]:
            assert data(root/f)==data(APP/f),f
        for f in expected:
            assert digest(root/f)==digest(APP/f),f


def main(source=None):
    rows=photos()
    if source:
        originals=list(source.glob('*.jpg'))
        assert len(originals)==30
        for p in originals:
            number=p.stem if p.stem.isdigit() else p.stem.split('_')[-2]
            assert digest(p)==digest(SOURCE/(number+'.jpg')),p
    cases=data(APP/BATCH)
    assert len(cases)==34 and {r['id'] for r in cases}=={k for k in rows if k.startswith('book-')}
    chapters=data(APP/'模型/course_registry.json')['chapters']
    seen=set()
    changed=set()
    output=[]
    report=['# 机械制图题目收录清单','',
            '从「知识图谱」进入对应章节，选择「题目」。同一题的多张照片共用一个入口。照片编号为原文件名的数字，微信图片取末尾 611 前的编号。','',
            '30 张照片，45 道不同小题。新增 34 道，更新 2 道，沿用 9 道。按要求跳过第 44、45 页的 4-10 标注尺寸题。','',
            '| 章节 | 题目 | 照片编号 | 收录情况 |','|---|---|---|---|']
    for key,c in chapters.items():
        f=Path(c['supplement'] if c['legacy'] else c['course'])
        if not (APP/f).exists():continue
        course=data(APP/f)
        for t in course['tasks']:
            k=t['id']
            if k not in rows:continue
            assert k not in seen,k
            seen.add(k)
            s=course['scenes'][t['lesson']['initial']['scene']]
            scene=data(APP/s)
            assert (APP/t['source_image']).is_file(),k
            status='沿用'
            if k.startswith('book-'):
                case=next(r for r in cases if r['id']==k)
                beats=[b for g in t['lesson']['groups'] for b in g['beats']]
                assert case['chapter']==key and len(beats)==case['beats']
                assert len({b['id'] for b in beats})==len(beats)
                assert scene['provenance']['sha256']==digest(SOURCE/f'{rows[k][0]}.jpg')
                assert (scene['layout']=='dual') == (not k.startswith('book-7-'))
                output.extend([s,t['source_image']])
                source_key=case['source_chapter']
                changed.add(Path('模型')/author.FILES.get(source_key,f'course/{source_key}.json'))
                status='新增'
            elif k.startswith('axonometric-'):
                assert scene['parameters']['scale']==[1,1]
                assert t['statement']=='根据右下角的立体轴测图，用1:1比例画出立体的三视图。'
                status='更新题干和编号'
            report.append(f"| {c['title']} | {t['title']} | {'、'.join(map(str,rows[k]))} | {status} |")
    assert seen==set(rows),set(rows)-seen
    assert len(output)==68
    rebuild(changed,output)
    report.extend(['','4-3（3）的照片未标主视方向，演示取正对横孔的方向。未标尺寸的形体依印刷比例重建，个别内部结构按已有视图推定。',''])
    (APP/'qa/习题集收录清单.md').write_text('\n'.join(report),encoding='utf8')
    print('45 unique tasks verified. All 34 new scenes and images reproduced.')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path)
    main(parser.parse_args().source)

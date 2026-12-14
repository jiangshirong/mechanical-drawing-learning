"""Generate workbook lessons after the legacy question authors have run."""
import json
from course_geometry import APP, write_json
import workbook_views, workbook_details
from build_navigation import task_destination

FILES={'line':'line_questions.json','plane':'plane_extra_questions.json'}


def build(only=None):
    courses={}
    tasks=[]
    if only:
        batches=[[workbook_views.classify({'line':1,'plane':2}[only])]]
    else:
        batches=[workbook_views.exercises(),workbook_details.exercises()]
    for exercises in batches:
        for exercise in exercises:
            scene,task=exercise.export()
            chapter=exercise.chapter
            if chapter not in courses:
                file=APP/'模型'/FILES.get(chapter,f'course/{chapter}.json')
                courses[chapter]=(file,json.loads(file.read_text(encoding='utf8')))
            course=courses[chapter][1]
            target=f'assets/course_scenes/{exercise.sid}.json'
            write_json(APP/target,scene)
            course['scenes'][exercise.sid]=target
            if chapter in FILES:course['sources'][exercise.id]=scene['provenance']
            course['tasks']=[row for row in course['tasks'] if row['id']!=task['id']]+[task]
            tasks.append(dict(chapter=task_destination(chapter,exercise.id)[0],source_chapter=chapter,id=exercise.id,title=exercise.title,beats=sum(len(g['beats']) for g in exercise.groups)))
    for file,course in courses.values():write_json(file,course)
    if not only:write_json(APP/'qa/workbook-cases.json',tasks)
    print(len(tasks),'tasks,',sum(t['beats'] for t in tasks),'beats')


if __name__=='__main__':
    import course_axonometric_layout as ax
    chapter=json.loads(ax.CHAPTER.read_text(encoding='utf8'))
    ax.build(chapter)
    write_json(ax.CHAPTER,chapter)
    build()
    from build_navigation import build as publish
    publish()

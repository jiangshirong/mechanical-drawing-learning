# 课程核验 / Course checks

在仓库根目录安装编写依赖并执行检查。运行现成课程无需重新生成文件。

    python -m pip install -r requirements-authoring.txt
    python work/check_exam_course.py
    python work/check_navigation.py
    python work/check_workbook.py

课程检查包括几何和内容，导航检查核对入口与章节。习题集检查按原始题图核对 45 道去重题目，其中 34 道新增题在隔离目录重新生成。需要重新生成课程时运行 python work/build_exam_course.py，该命令会更新课程文件。

Run the checks above to validate geometry, navigation and workbook reconstruction. Rebuilding the course with python work/build_exam_course.py overwrites generated course files. Screenshots are indexed in [screenshots.json](screenshots.json).

from pathlib import Path
import json, os, subprocess, sys, shutil, zipfile

root = Path("work/win-qa").resolve()
root.mkdir(exist_ok=True)
src = Path("机械制图学习")
app = Path("work/window-fixed")
for suffix in ["exe", "pck"]:
    shutil.copyfile(app / ("机械制图学习." + suffix), root / ("机械制图学习." + suffix))
with zipfile.ZipFile(app / "course.zip") as z, zipfile.ZipFile(
    root / "course.zip", "w"
) as dst:
    for n in z.namelist():
        data = z.read(n)
        if n == "window_controls.gd":
            data = (
                (src / n)
                .read_bytes()
                .replace(
                    b"return DisplayServer.screen_get_usable_rect(get_window().current_screen)",
                    b"return Rect2i(-6200,-6200,1560,940)",
                )
                .replace(
                    b"get_window().mode = Window.MODE_MAXIMIZED",
                    b"get_window().position = _work_area().position;get_window().size = _work_area().size",
                )
            )
        if n == "main.gd":
            pos = data.index(b"\n", data.index(b'print("LEARNING_READY'))
            data = (
                data[:pos]
                + b'\n\tif "--window-controls" in OS.get_cmdline_user_args():\n\t\tawait load("res://qa/window_controls_check.gd").new().run(self)\n\t\tget_tree().quit()\n\t\treturn'
                + data[pos:]
            )
        dst.writestr(n, data)
    for name in [
        "qa/window_controls_check.gd",
        "qa/course_beginner_runner.gd",
        "qa/navigation_check.gd",
        "line_practice_check.gd",
    ]:
        txt = (
            (src / name)
            .read_text("utf8")
            .replace('res://qa/"+file', 'user://"+file')
            .replace('res://qa/navigation-"+qa', 'user://navigation-"+qa')
            .replace(
                "await RenderingServer.frame_post_draw",
                "await r.get_tree().process_frame;RenderingServer.force_draw()",
            )
        )
        dst.writestr(name, txt)
for suite in sys.argv[1:]:
    folder = root / suite
    folder.mkdir(exist_ok=True)
    p = subprocess.run(
        [
            root / "机械制图学习.exe",
            "--position",
            "-6000,-6000",
            "--audio-driver",
            "Dummy",
            "--log-file",
            folder / "run.log",
            "--",
            "--qa",
            "--qa-beginner",
            "--" + suite,
        ],
        cwd=root,
        env=dict(os.environ, APPDATA=str(folder)),
        capture_output=True,
        timeout=65,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    print(p.returncode, p.stdout.decode()[-1700:], p.stderr.decode()[:800], flush=True)
    if suite == "navigation":
        checks = json.loads(next(folder.rglob("navigation-normal.json")).read_bytes())[
            "checks"
        ]
        print(len(checks), [x for x in checks if not x["passed"]][:6])

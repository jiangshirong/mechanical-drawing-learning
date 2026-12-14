from pathlib import Path
import ctypes as c, ctypes.wintypes as w, subprocess, os, sys, time, zipfile, shutil, tempfile

u = c.windll.user32
u.SetProcessDPIAware()
app = Path("work/window-fixed")
src = Path("机械制图学习")
root = Path("work/win-qa").resolve()
root.mkdir(exist_ok=True)
for ext in ["pck", "exe"]:
    shutil.copyfile(app / ("机械制图学习." + ext), root / ("机械制图学习." + ext))
with zipfile.ZipFile(app / "course.zip") as z, zipfile.ZipFile(
    root / "course.zip", "w"
) as dst:
    for n in z.namelist():
        data = z.read(n)
        if n == "main.gd":
            pos = data.index(b"\n", data.index(b'print("LEARNING_READY'))
            data = (
                data[:pos]
                + b'\n\tawait load("res://qa/window_real_check.gd").new().run(self)\n\tget_tree().quit()\n\treturn'
                + data[pos:]
            )
        dst.writestr(n, data)
    for n in ["qa/window_real_check.gd", "line_practice_check.gd"]:
        dst.write(src / n, n)
home = Path(tempfile.mkdtemp(dir=root))
userdata = home / "Godot/app_userdata/机械制图学习"
proc = subprocess.Popen(
    [
        root / "机械制图学习.exe",
        "--position",
        "-6000,-6000",
        "--audio-driver",
        "Dummy",
        "--",
        "--qa",
        "--qa-beginner",
    ],
    cwd=root,
    env=dict(os.environ, APPDATA=str(home)),
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    creationflags=subprocess.CREATE_NO_WINDOW,
)
sizes = []
try:
    for tag in ["before", "large", "small"]:
        stamp = userdata / (tag + ".txt")
        for i in range(500):
            if stamp.exists() and stamp.stat().st_size:
                break
            if proc.poll() != None:
                break
            time.sleep(0.02)
        if not stamp.exists():
            break
        handle = w.HWND(int(stamp.read_text()))
        pid = w.DWORD()
        u.GetWindowThreadProcessId(handle, c.byref(pid))
        assert pid.value == proc.pid
        rect = w.RECT()
        u.GetWindowRect(handle, c.byref(rect))
        pos = (rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top)
        u.GetClientRect(handle, c.byref(rect))
        sizes.append(pos)
        print(tag, pos, "client", rect.right, rect.bottom, flush=True)
    log = proc.communicate(timeout=8)[0].decode()
    print(log, flush=True)
    assert len(sizes) == 3 and sizes[0] == sizes[2] == (240, 150, 1440, 900)
    assert "RESTORED true" in log and "ERROR:" not in log
finally:
    if proc.poll() is None:
        proc.kill()

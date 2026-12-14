"""Prepare a compact Windows project, then pack it or feed it to oss_release."""

import argparse, json, re, shutil, zipfile, tempfile, subprocess
from pathlib import Path
from oss_release import inventory, digest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "机械制图学习"
ENGINE = ROOT / "work/tools/windows_release_x86_64.exe"
SHA = "d34d36f3be1a6c49c56525ae86469b92e4f417ddf0b43cf00dd80c385c4b0562"
FONT = """[gd_resource type="SystemFont" format=3]

[resource]
font_names = PackedStringArray("Microsoft YaHei", "Microsoft YaHei UI", "Noto Sans CJK SC", "SimHei")
"""


def prepare(stage):
    stage.mkdir(parents=True)
    registry = json.loads((SRC / "模型/course_registry.json").read_bytes())
    courses = {c["course"] for c in registry["chapters"].values()}
    files = inventory(SRC)
    for path, sha in files.items():
        if (
            path.endswith((".cmd", ".glb", ".png", ".svg", "_check.gd"))
            or path == "render_bench.gd"
        ):
            continue
        if (
            path.startswith(("模型/course/", "模型/navigation/"))
            and path not in courses
        ):
            continue
        if path.startswith("模型/course_") and path != "模型/course_registry.json":
            continue
        data = (SRC / path).read_bytes()
        if digest(data) != sha:
            raise ValueError("Source changed: " + path)
        if path == "project.godot":
            data = re.sub(
                rb'(?m)^(_mcp_game_helper=|enabled=PackedStringArray\("res://addons/).*$',
                b"",
                data,
            )
        if path.endswith(".gd"):
            data = data.replace(
                b"res://assets/fonts/msyh.ttc", b"res://system_font.tres"
            )
        if path.endswith(".json"):
            # Preserve every numeric literal, including the last decimal place.
            compact = re.sub(
                rb'"(?:[^"\\]|\\.)*"|\s+',
                lambda m: m[0] if m[0].startswith(b'"') else b"",
                data,
            )
            if json.loads(compact) != json.loads(data):
                raise ValueError(path)
            data = compact
        out = stage / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    (stage / "system_font.tres").write_text(FONT, encoding="utf8")
    (stage / ".compact").write_text("1", encoding="ascii")
    print("Prepared", len(inventory(stage)), "files", flush=True)


def pack(stage, dest):
    if not (stage / ".compact").exists() or digest(ENGINE.read_bytes()) != SHA:
        raise ValueError(
            "Expected compact staging tree and Windows 4.7.2 release template"
        )
    dest.mkdir(parents=True)
    shutil.copyfile(ENGINE, dest / "机械制图学习.exe")
    with tempfile.TemporaryDirectory() as tmp:
        boot = Path(tmp)
        (boot / ".godot").mkdir()
        (boot / ".godot/global_script_class_cache.cfg").write_text("list=[]\n")
        project = (stage / "project.godot").read_text("utf8")
        (boot / "project.godot").write_text(
            project.replace("[autoload]", '[autoload]\nCompactBoot="*res://boot.gd"'),
            encoding="utf8",
        )
        (boot / "boot.gd").write_text(
            """extends Node
func _init():
    if not ProjectSettings.load_resource_pack(OS.get_executable_path().get_base_dir().path_join("course.zip")):
        OS.alert("请将 course.zip 与程序放在同一目录。")
        get_tree().quit(1)
""",
            encoding="utf8",
        )
        subprocess.run(
            [
                SRC / "runtime/godot.exe",
                "--headless",
                "--script",
                ROOT / "tools/compact_boot.gd",
                "--",
                boot,
                (dest / "机械制图学习.pck").resolve(),
                (dest / "Godot-LICENSE.txt").resolve(),
            ],
            check=True,
            timeout=30,
        )
    paths = list(inventory(stage))
    if (stage / "release.json").exists():
        paths.append("release.json")
    with zipfile.ZipFile(
        dest / "course.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9
    ) as z:
        for name in paths:
            z.writestr(name, (stage / name).read_bytes())
    print("Pack", dest, flush=True)


def archive(dest):
    with zipfile.ZipFile(
        dest.with_suffix(".zip"), "x", zipfile.ZIP_DEFLATED, compresslevel=9
    ) as z:
        for name in [
            "机械制图学习.exe",
            "course.zip",
            "机械制图学习.pck",
            "Godot-LICENSE.txt",
        ]:
            z.write(dest / name, "机械制图学习/" + name)
    print("Download", dest.with_suffix(".zip").stat().st_size, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", type=Path)
    ap.add_argument("--pack", type=Path)
    ap.add_argument("--archive", action="store_true")
    opt = ap.parse_args()
    if opt.pack:
        pack(opt.stage, opt.pack)
        if opt.archive:
            archive(opt.pack)
    else:
        prepare(opt.stage)

from pathlib import Path
import subprocess, shutil, tempfile, struct, zipfile, sys, os
import pefile
from PIL import Image
from compact_windows import ROOT, SRC, ENGINE, SHA, digest

editor = ROOT / "work/tools/rcedit-x64.exe"


def assemble(folder, out, bundled_patch=0):
    if not 0 <= bundled_patch <= 65535:
        raise ValueError("Invalid embedded patch number")
    version = f"1.0.{bundled_patch}"
    if (
        digest(ENGINE.read_bytes()) != SHA
        or digest(editor.read_bytes())
        != "3e7801db1a5edbec91b49a24a094aad776cb4515488ea5a4ca2289c400eade2a"
    ):
        raise ValueError("Check Godot and rcedit versions")
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        shutil.copyfile(folder / "Godot-LICENSE.txt", root / "Godot-LICENSE.txt")
        if bundled_patch:
            # Keep the original signing baseline unchanged. Only this full EXE
            # skips installed overlays already incorporated into its resources.
            with zipfile.ZipFile(folder / "course.zip") as src, zipfile.ZipFile(
                root / "course.zip", "w", zipfile.ZIP_DEFLATED
            ) as dest:
                for name in src.namelist():
                    data = src.read(name)
                    if name == "oss_update.gd":
                        for old, new in (
                            (
                                b"var current := 0",
                                f"var current := {bundled_patch}".encode(),
                            ),
                            (b"if version <= 0:", b"if version <= current:"),
                        ):
                            if data.count(old) != 1:
                                raise ValueError("Unexpected update bootstrap")
                            data = data.replace(old, new)
                    dest.writestr(name, data)
        else:
            shutil.copyfile(folder / "course.zip", root / "course.zip")
        with zipfile.ZipFile(root / "course.zip") as z:
            project = z.read("project.godot").decode()
            assert "release.json" in z.namelist()
        (root / "project.godot").write_text(
            project.replace(
                "[autoload]", '[autoload]\nCompactBoot="*res://boot.gd"'
            ).replace(
                "[application]", '[application]\nconfig/version="' + version + '"'
            ),
            encoding="utf8",
        )
        (root / ".godot").mkdir()
        (root / ".godot/global_script_class_cache.cfg").write_text("list=[]\n")
        (root / "boot.gd").write_text(
            """extends Node
func _init():
    if not ProjectSettings.load_resource_pack("res://course.zip"):
        push_error("Course archive unavailable")
""",
            encoding="utf8",
        )
        pck = root / "app.pck"
        subprocess.run(
            [
                SRC / "runtime/godot.exe",
                "--headless",
                "--script",
                ROOT / "tools/portable_pack.gd",
                "--",
                root,
                pck,
                SRC / "assets/icons/drafting-mark.svg",
            ],
            check=True,
            timeout=30,
        )
        exe = root / "app.exe"
        shutil.copyfile(ENGINE, exe)
        Image.open(root / "icon.png").save(
            root / "icon.ico", sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)]
        )
        subprocess.run(
            [
                editor,
                exe,
                "--set-icon",
                root / "icon.ico",
                "--set-file-version",
                version,
                "--set-product-version",
                version,
                "--set-version-string",
                "ProductName",
                "机械制图学习",
                "--set-version-string",
                "FileDescription",
                "机械制图学习",
                "--set-version-string",
                "OriginalFilename",
                "机械制图学习.exe",
                "--set-version-string",
                "CompanyName",
                "",
                "--set-version-string",
                "InternalName",
                "MechanicalDrawing",
            ],
            check=True,
        )
        # Godot locates its embedded resource pack through the reserved pck section.
        with pefile.PE(str(exe), fast_load=True) as pe:
            header = next(
                s for s in pe.sections if s.Name.rstrip(b"\0") == b"pck"
            ).get_file_offset()
        data = pck.read_bytes()
        with exe.open("r+b") as f:
            f.seek(0, 2)
            f.write(bytes(-f.tell() % 8))
            start = f.tell()
            f.write(data)
            f.write(struct.pack("<Q4s", len(data), b"GDPC"))
            f.seek(header + 8)
            f.write(struct.pack("<I", 8))
            f.seek(header + 16)
            f.write(struct.pack("<II", len(data) + 12, start))
        home = root / "test"
        home.mkdir()
        p = subprocess.run(
            [exe, "--headless", "--quit-after", "8"],
            cwd=root,
            capture_output=True,
            timeout=20,
            env=dict(os.environ, APPDATA=str(home)),
        )
        print(p.returncode, p.stdout[:500], p.stderr[:700])
        if p.returncode or b"LEARNING_READY" not in p.stdout or p.stderr:
            raise RuntimeError("Standalone boot failed")
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("xb") as f:
            f.write(exe.read_bytes())
        print(out.stat().st_size, digest(out.read_bytes()))


if __name__ == "__main__":
    assemble(
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        int(sys.argv[3]) if len(sys.argv) > 3 else 0,
    )

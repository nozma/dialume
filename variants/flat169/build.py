"""Build the level 16.9 mm variant against the shared MX design in a temporary tree."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
project = here.parents[1]
smooth = Path("variants/straight/smooth")
mini = smooth.parent / "a1-mini"


def prepare(tree, source):
    for folder in ("scripts", "hardware", "layout", "variants/straight"):
        shutil.copytree(source / folder, tree / folder,
                        ignore=shutil.ignore_patterns("__pycache__", "*.glb", "*.stl", "*.png", "work"))
    for name in ("work", "mechanical", "preview", smooth / "render-work"):
        (tree / name).mkdir(exist_ok=True)
    for side in ("left", "right"):
        guide = Path("mechanical") / f"{side}-glp-guide.stl"
        shutil.copyfile(source / guide, tree / guide)
    subprocess.run(["git", "apply", "--no-index", "--whitespace=error", str(here / "flat.patch")],
                   cwd=tree, check=True)


def generate(tree):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", DIALUME_CLOSURE="1", DIALUME_THUMB="1")
    env.pop("PYTHONOPTIMIZE", None)
    env["PYTHONPATH"] = os.pathsep.join(str(tree / folder) for folder in
                                         ("scripts", smooth, smooth.parent / "bridge"))

    def run(script, *args, folder=Path(".")):
        subprocess.run([sys.executable, script, *args], env=env, cwd=tree / folder, check=True)

    for script in ("mechanics", "ball_trial", "split_fit", "mx_peg_fit"):
        run(f"scripts/{script}.py")
    run("scripts/pcba_fit.py", "--full")
    run("verify.py", "--generate", folder=smooth)
    run("verify.py", folder=smooth)
    run("scripts/usb_access.py")
    run("split.py", folder=mini)
    run("recheck.py", folder=mini)
    run("scripts/appearance.py", "angle", "side")
    run("scripts/makehtml.py")
    for folder, renderer, viewer in [(smooth, "visual.py", "preview.py"), (mini, "diagram.py", "viewer.py")]:
        run(renderer, folder=folder)
        run(viewer, folder=folder)


def collect(tree, target):
    def copy(src, dst):
        out = target / dst
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(tree / src, out)

    for side in ("left", "right"):
        for part in ("tray", "cover", "trim", "plate", "seat-test", "ball-trial-base", "ball-trial-top", "port-test"):
            file = f"{side}-{part}.stl"
            copy(f"mechanical/{file}", f"split/{file}")
    for ext in ("html", "glb"):
        copy(f"preview/Dialume-Rev1E2.{ext}", f"split/flat.{ext}")
        copy(smooth / f"smooth.{ext}", f"straight/flat.{ext}")
    for part in ("tray", "cover"):
        copy(smooth / f"smooth-{part}.stl", f"straight/{part}.stl")
    copy(mini / "A1-mini.html", "a1-mini/flat.html")
    for file in (tree / mini / "STL").rglob("*.stl"):
        copy(file, Path("a1-mini") / file.relative_to(tree / mini))
    for view in ("side", "angle"):
        copy(f"work/views/{view}.png", f"{view}.png")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="flat169-") as tmp:
        root = Path(tmp)
        prepare(root, project)
        generate(root)
        collect(root, here)

"""Collect installed dependency license notices for the portable Windows bundle."""
from importlib.metadata import distribution, distributions, PackageNotFoundError
from pathlib import Path
import shutil
import sys

dest = Path(sys.argv[1])
dest.mkdir(parents=True, exist_ok=True)
winrt_names=sorted({d.metadata["Name"] for d in distributions() if d.metadata.get("Name","").lower().startswith("winrt")})
for name in ("hidapi", "PyAudioWPatch", "pyinstaller", "Pillow", "pygame", "soundfile", "numpy", "cffi", "pycparser", *winrt_names):
    try:
        dist = distribution(name)
    except PackageNotFoundError:
        continue
    folder = dest / name
    folder.mkdir(exist_ok=True)
    (folder / "METADATA.txt").write_text(dist.read_text("METADATA") or "", encoding="utf-8")
    for index,item in enumerate(dist.files or []):
        lower = str(item).lower()
        if any(x in lower for x in ("license", "licence", "copying", "notice", "copyright")) and dist.locate_file(item).is_file():
            path = folder / (str(index) + "-" + Path(item).name)
            shutil.copy2(dist.locate_file(item), path)
base = Path(sys.base_prefix)
if (base / "LICENSE.txt").is_file():
    shutil.copy2(base / "LICENSE.txt", dest / "Python-LICENSE.txt")
for path in (base / "tcl").glob("*/license.terms"):
    shutil.copy2(path, dest / (path.parent.name + "-license.terms"))
(dest / "README.txt").write_text(
    "FuryTS61 UNO's original code is MIT licensed. Third-party software retains its own licenses. "
    "The included metadata and license files identify bundled HIDAPI, PyAudioWPatch/PortAudio, "
    "PyInstaller bootloader, pygame/SDL, SoundFile/libsndfile, NumPy, Python and Tcl/Tk. No proprietary keyboard firmware is bundled.\n",
    encoding="utf-8")

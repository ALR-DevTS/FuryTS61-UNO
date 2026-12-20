"""App-private font loading, without administrative or global font installation."""
from pathlib import Path
import ctypes
import ctypes.util
import atexit
import os
import sys

ASSETS=Path(__file__).resolve().parent/"assets"
FONT_DIR=ASSETS/"fonts"
FONT_FILES=("Tektur-Regular.ttf","Tektur-Bold.ttf")
_registered=False

def register_fonts():
    """Register the bundled fonts before Tk starts. Return False on fallback."""
    global _registered
    if _registered:return True
    fonts=[FONT_DIR/name for name in FONT_FILES]
    if not all(p.is_file() for p in fonts):return False
    try:
        if sys.platform=="win32":
            gdi=ctypes.WinDLL("gdi32",use_last_error=True)
            add=gdi.AddFontResourceExW;add.argtypes=[ctypes.c_wchar_p,ctypes.c_uint,ctypes.c_void_p];add.restype=ctypes.c_int
            remove=gdi.RemoveFontResourceExW;remove.argtypes=add.argtypes
            loaded=[]
            for p in fonts:
                if add(str(p),0x10,None)>0:loaded.append(p)
            if loaded:
                atexit.register(lambda:[remove(str(p),0x10,None) for p in loaded])
            _registered=bool(loaded)
        elif sys.platform.startswith("linux"):
            lib=ctypes.util.find_library("fontconfig")
            if not lib:return False
            fc=ctypes.CDLL(lib)
            fc.FcInit.restype=ctypes.c_int
            fc.FcConfigGetCurrent.restype=ctypes.c_void_p
            fc.FcConfigAppFontAddFile.argtypes=[ctypes.c_void_p,ctypes.c_char_p]
            fc.FcConfigAppFontAddFile.restype=ctypes.c_int
            fc.FcConfigBuildFonts.argtypes=[ctypes.c_void_p];fc.FcConfigBuildFonts.restype=ctypes.c_int
            if not fc.FcInit():return False
            cfg=fc.FcConfigGetCurrent()
            if not cfg:return False
            results=[fc.FcConfigAppFontAddFile(cfg,os.fsencode(p)) for p in fonts]
            if any(results):_registered=bool(fc.FcConfigBuildFonts(cfg))
    except (OSError,AttributeError,TypeError):
        return False
    return _registered

def ui_family(families):
    return next((f for f in families if f.casefold()=="tektur"),"TkDefaultFont")

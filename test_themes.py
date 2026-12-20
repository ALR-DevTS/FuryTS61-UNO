"""Interface theme and profile migration tests, no display or hardware required."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import furyrgb as f

def main():
    assert f.DEFAULT_THEME == "Fury Command"
    assert len(f.THEMES) == 11
    for name, (palette, accent, accent2, is_light, is_retro) in f.THEMES.items():
        f.apply_theme(name)
        assert (f.BG, f.PANEL, f.CARD, f.CARD2, f.LINE, f.FG, f.MUTED, f.HOVER, f.CANVAS_BG, f.BOARD_BG) == palette
        assert (f.ACCENT, f.ACCENT2, f.IS_LIGHT, f.IS_RETRO) == (accent, accent2, is_light, is_retro)
        assert all(len(f.color(c)) == 3 for c in (*palette, accent, accent2))
    f.apply_theme("Retro Blocks")
    assert f.IS_LIGHT and f.IS_RETRO
    f.apply_theme("Violeta")
    assert not f.IS_LIGHT and not f.IS_RETRO
    old_config = f.CONFIG
    try:
        with TemporaryDirectory() as d:
            f.CONFIG = Path(d) / "profile.json"
            assert f.saved_theme() == f.DEFAULT_THEME
            f.CONFIG.write_text(json.dumps({"theme":"Fury Rojo"}))
            assert f.saved_theme() == f.DEFAULT_THEME
            for name in f.THEMES:
                f.CONFIG.write_text(json.dumps({"theme":name,"theme_revision":f.THEME_REVISION}))
                assert f.saved_theme() == name
            f.CONFIG.write_text(json.dumps({"theme":"Invalid","theme_revision":f.THEME_REVISION}))
            assert f.saved_theme() == f.DEFAULT_THEME
    finally:
        f.CONFIG = old_config
    assert len(f.STYLES) == 86
    assert (Path(__file__).parent / "assets" / "logo.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    print("PASS: 11 themes, selection persistence, migration, logo PNG and 86 effects.")

if __name__ == "__main__":
    main()

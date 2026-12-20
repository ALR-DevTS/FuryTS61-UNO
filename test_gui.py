"""Real Tk smoke test. Run in a graphical session or using xvfb-run on Linux."""
import tempfile
from pathlib import Path
import furyrgb as f

def main():
    with tempfile.TemporaryDirectory() as d:
        f.CONFIG=Path(d)/"profile.json"
        f.apply_theme(f.DEFAULT_THEME)
        studio=f.Studio(demo=True,theme=f.DEFAULT_THEME)
        try:
            for size in ("1120x660","1366x768"):
                studio.root.geometry(size);studio.root.update()
                assert studio.home.winfo_ismapped()
                assert studio.product_photo is not None
                assert not studio.editor_surface.winfo_ismapped()
                studio.show_page("Iluminación");studio.root.update()
                assert studio.editor_surface.winfo_ismapped()
                assert not studio.stage.winfo_ismapped()
                assert studio.unit>35,studio.unit
                studio.toggle_paint_focus();studio.root.update()
                assert studio.stage.winfo_ismapped()
                studio.toggle_paint_focus()
                for name in f.Studio.EDITOR_PAGES[1:]:
                    studio.show_page(name);studio.root.update()
                    assert studio.stage.winfo_ismapped()
                studio.show_page("Inicio");studio.root.update()
                assert studio.home.winfo_ismapped()
        finally:
            studio.executor.shutdown(wait=True,cancel_futures=True)
            studio.song.stop();studio.media.stop();studio.root.destroy()
    print("PASS: Tk dashboard, picture, page switching and enlarged painting canvas.")

if __name__=="__main__":main()

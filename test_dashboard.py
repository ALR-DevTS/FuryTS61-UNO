"""Offline dashboard state routing and bundled asset tests."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from PIL import Image
import furyrgb as f
import ui_assets

class Var:
    def __init__(self,val=None):self.val=val
    def get(self):return self.val
    def set(self,v):self.val=v

def main():
    assert f.Studio.PAGES[0]=="Inicio"
    assert f.Studio.EDITOR_PAGES==f.Studio.PAGES[1:]
    assert ui_assets.ui_family(["Arial","Tektur"])=="Tektur"
    assert ui_assets.ui_family(["Arial"])=="TkDefaultFont"
    for name in ui_assets.FONT_FILES:
        assert (ui_assets.FONT_DIR/name).read_bytes()[:4]==b"\x00\x01\x00\x00"
    assert "SIL OPEN FONT LICENSE" in (ui_assets.FONT_DIR/"OFL.txt").read_text()
    with Image.open(ui_assets.ASSETS/"keyboard.png") as im:
        assert im.mode=="RGBA" and im.width>im.height*2
        assert im.getchannel("A").getextrema()==(0,255)
        assert im.getpixel((0,0))[3]==0
    home=SimpleNamespace(dashboard_effect=Var(),dashboard_fps=Var(),mode=Var("Música"),
        style_name=Var("Espectro"),game_style=Var("FNF gamer"),sent_fps=27.5,
        live_preview=["#ff0000"]*61,palette=["#000000"]*61,brightness=Var(50),
        home_colors=[Mock() for _ in range(15)])
    f.Studio.update_dashboard(home)
    assert f.tr("Espectro") in home.dashboard_effect.get()
    assert "28" in home.dashboard_fps.get()
    for sw in home.home_colors:sw.config.assert_called_once_with(bg="#800000")
    home.mode.set("Editor");f.Studio.update_dashboard(home)
    assert home.dashboard_fps.get()==f.tr("Sin animación en curso")
    # Home and the editor are mutually exclusive; switching pages does not stop playback.
    studio=SimpleNamespace(pages={name:Mock() for name in f.Studio.EDITOR_PAGES},editor_surface=Mock(),
        stage=Mock(),home=Mock(),root=Mock(),nav={name:(Mock(),Mock()) for name in f.Studio.PAGES},
        page_heights={name:180 for name in f.Studio.EDITOR_PAGES},update_dashboard=Mock(),
        update_paint_layout=Mock(),refresh_idx=Mock(),update_cursor=Mock(),mode=Var("Música"))
    f.Studio.show_page(studio,"Inicio")
    studio.home.grid.assert_called_once();studio.stage.grid_remove.assert_called_once()
    studio.editor_surface.grid_remove.assert_called_once()
    assert studio.mode.get()=="Música"
    for name in f.Studio.EDITOR_PAGES:
        f.Studio.show_page(studio,name)
        assert studio.page==name
        studio.pages[name].pack.assert_called_once_with(fill="both",expand=True)
    assert studio.mode.get()=="Música"
    print("PASS: Home routing, actual app/FPS state, color strip, OFL fonts and transparent keyboard image.")

if __name__=="__main__":main()

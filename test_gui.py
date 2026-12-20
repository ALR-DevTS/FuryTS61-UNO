"""Real Tk smoke test. Run in a graphical session or using xvfb-run on Linux."""
import tempfile
from pathlib import Path
import furyrgb as f
from unittest.mock import patch
import startup_setup as setup
import i18n

def wizard_smoke(config):
    import tkinter as tk
    from tkinter import ttk
    real_tk=tk.Tk
    errors=[]
    def descend(w):
        for child in w.winfo_children():
            yield child
            yield from descend(child)
    def factory(accept):
        def make():
            root=real_tk()
            def interact():
                try:
                    if not accept:
                        next(w for w in descend(root) if isinstance(w,tk.Button) and w.cget("text")==i18n.tr("Salir")).invoke()
                        return
                    fields=lambda:[w for w in descend(root) if isinstance(w,ttk.Combobox)]
                    assert len(fields())==3
                    fields()[0].current(1);fields()[0].event_generate("<<ComboboxSelected>>")
                    root.update()
                    fields()[1].current(1);fields()[1].event_generate("<<ComboboxSelected>>")
                    root.update()
                    fields()[2].current(1);fields()[2].event_generate("<<ComboboxSelected>>")
                    root.update()
                    checkbox=next(w for w in descend(root) if isinstance(w,tk.Checkbutton));checkbox.invoke()
                    proceed=next(w for w in descend(root) if isinstance(w,tk.Button) and w.cget("text")==i18n.tr("Continuar"))
                    assert proceed.cget("state")=="normal";proceed.invoke()
                except Exception as exc:
                    errors.append(exc);root.destroy()
            root.after(120,interact)
            root.after(5000,root.destroy) # watchdog if UI event doesn't complete
            return root
        return make
    with patch.object(tk,"Tk",factory(False)):
        assert not setup.run_wizard(config,f.THEMES,f.DEFAULT_THEME,f.THEME_REVISION,"en",f.DEFAULT_THEME,f.ASSETS,demo=True)
    assert not setup.complete(config)
    with patch.object(tk,"Tk",factory(True)):
        assert setup.run_wizard(config,f.THEMES,f.DEFAULT_THEME,f.THEME_REVISION,"en",f.DEFAULT_THEME,f.ASSETS,demo=True)
    assert not errors,errors
    assert setup.complete(config) and setup.appearance(config)=="Negro"
    assert i18n.saved_language(config)=="es"

def main():
    with tempfile.TemporaryDirectory() as d:
        f.CONFIG=Path(d)/"profile.json"
        wizard_smoke(f.CONFIG)
        i18n.set_language("en")
        f.apply_theme(f.DEFAULT_THEME)
        studio=f.Studio(demo=True,theme=f.DEFAULT_THEME)
        try:
            assert studio.product_variant.get()=="Negro"
            studio.product_variant.set("Blanco");studio.keyboard_variant_changed()
            assert setup.appearance(f.CONFIG)=="Blanco" and studio.product_source is not None
            studio.product_variant.set("Negro");studio.keyboard_variant_changed()
            assert setup.appearance(f.CONFIG)=="Negro" and studio.product_source is not None
            import io
            from PIL import Image
            from now_playing import Track
            out=io.BytesIO();Image.new("RGB",(64,64),"red").save(out,"PNG")
            studio.media.track=Track("Test song","Artist","Player",True,artwork=out.getvalue())
            studio.update_media();assert studio.media_cover_photo is not None
            studio.media.track=None;studio.update_media();assert studio.media_cover_photo is None
            def descendants(widget):
                for child in widget.winfo_children():
                    yield child
                    yield from descendants(child)
            studio.sound_settings();studio.root.update()
            assert studio.sound_dialog.winfo_exists()
            assert len(studio.sound_selector.cget("values"))==8
            assert not studio.sound_session.active
            studio.select_key_sound(f.tr("Pop"))
            assert studio.sound_choice.get()=="Pop"
            studio.sound_dialog.destroy()
            studio.configure_fnf();studio.root.update()
            dialog=next(w for w in studio.root.winfo_children() if isinstance(w,f.tk.Toplevel))
            combos=[w for w in descendants(dialog) if isinstance(w,f.ttk.Combobox)]
            assert len(combos)==4 and all(str(w.cget("state"))=="normal" for w in combos)
            for widget,key in zip(combos,("a","s","k","l")):widget.set(key)
            save=next(w for w in descendants(dialog) if isinstance(w,f.tk.Button) and w.cget("text")==f.tr("Guardar"))
            save.invoke();studio.root.update()
            assert studio.fnf_keys==[f.resolve_fnf_key(k) for k in ("A","S","K","L")]
            studio.music_smooth.set(35);studio.game_smooth.set(50)
            settings=studio.profile()
            studio.music_smooth.set(0);studio.game_smooth.set(0)
            studio.apply_profile(settings)
            assert studio.music_smooth.get()==35 and studio.game_smooth.get()==50
            studio.show_page("Macros y AFK");studio.root.update()
            studio.macro_wasd()
            assert studio.macro_sequence.get()=="W, A, S, D"
            assert studio.macro_repeat.get()
            studio.macro_hold.set(300);studio.macro_gap.set(200)
            profile=studio.profile();studio.load_macro_profile({})
            studio.apply_profile(profile)
            assert studio.macro_hold.get()==300 and studio.macro_gap.get()==200
            studio.start_macro();studio.stop_macro()
            assert not studio.macro_runner.running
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
            studio.macro_runner.stop()
            studio.executor.shutdown(wait=True,cancel_futures=True)
            studio.song.stop();studio.media.stop();studio.root.destroy()
    print("PASS: first-run wizard, saved choices, both keyboard variants, media cover and Tk dashboard.")

if __name__=="__main__":main()

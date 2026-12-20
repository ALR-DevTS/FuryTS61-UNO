"""Offline checks for shared wheel, stroke interpolation, and reference effects."""
import math
from color_wheel import normalize_hex, from_hex, to_hex, wheel_hs, wheel_xy, wheel_pixels, stroke_points, display_family
import furyrgb as f

def main():
    for c in ("#000000","#ffffff","#abcdef","#ff0000","#00ff00","#0000ff","#a02382","#080606"):
        assert to_hex(*from_hex(c))==c
        h,s,v=from_hex(c)
        hh,ss=wheel_hs(*wheel_xy(h,s,120),120)
        assert math.isclose(s,ss,abs_tol=1e-8)
        assert to_hex(hh,ss,v)==c
    assert normalize_hex(" FF00AB ")=="#ff00ab"
    for invalid in ("#123","red","#1234567","#zz0000"):
        try:normalize_hex(invalid)
        except ValueError:pass
        else:raise AssertionError(invalid)
    assert wheel_hs(1000,0,100)==(0,1)
    assert wheel_pixels(32,"#101216").startswith(b"P6\n32 32\n255\n")
    px=wheel_pixels(32,"#101216")
    assert len(px.split(b"\n",3)[3])==32*32*3
    assert display_family(["Arial","Nulshock"])=="Nulshock"
    assert display_family(["Arial"])=="TkDefaultFont"
    path=stroke_points((0,0),(280,0),8)
    assert path[-1]==(280,0)
    assert all(any(i*40<=x<=(i+1)*40 for x,y in path) for i in range(7))
    assert len(f.VIDEO_STYLES)==10
    signatures=set()
    for style in f.VIDEO_STYLES:
        assert f.audio_palette((0,0,0),style,f.AUDIO_DEFAULTS,now=1.2)==["#000000"]*61
        frames=tuple(tuple(f.audio_palette(levels,style,f.AUDIO_DEFAULTS,now=t)) for levels,t in [((.8,.63,.91),.63),((.29,.51,.44),1.8),((.91,.42,.6),2.34)])
        assert len(set(frames))>1
        assert any(any(c!="#000000" for c in frame) for frame in frames)
        assert frames not in signatures,style
        signatures.add(frames)
        profile=f.validate_music_profile(dict(map=f.DEFAULT_MAP,colors=["#000000"]*61,brightness=50,audio_style=style))
        assert profile["audio_style"]==style
    print("PASS: HSV wheel, HEX/RGB round-trip, drag interpolation, system font fallback, 10 distinct audio effects and saved profiles.")

if __name__=="__main__":main()

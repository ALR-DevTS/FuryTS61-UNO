"""Offline smoothing and typed FNF key mapping tests."""
import unittest
import furyrgb as f
from smoothing import RGBSmoother

BLACK = ["#000000"] * 61
WHITE = ["#ffffff"] * 61

class SmoothingTests(unittest.TestCase):
    def test_bypass_and_reset(self):
        s=RGBSmoother()
        self.assertEqual(s.apply(BLACK,100,0),BLACK)
        self.assertEqual(s.apply(WHITE,0,.01),WHITE)
        s.apply(BLACK,100,.02)
        s.reset()
        self.assertEqual(s.apply(WHITE,100,.03),WHITE)

    def test_music_and_strength(self):
        def trace(strength):
            s=RGBSmoother();s.apply(BLACK,strength,0)
            return [int(s.apply(WHITE,strength,i/60)[0][1:3],16) for i in range(1,121)]
        high=trace(100);low=trace(25)
        self.assertTrue(0<high[0]<low[0]<255)
        self.assertEqual(high,sorted(high))
        self.assertEqual(high[-1],255)

    def test_time_independent(self):
        vals=[]
        for fps in (15,30,60,120):
            s=RGBSmoother();s.apply(BLACK,75,0)
            for i in range(1,fps//2+1):s.apply(WHITE,75,i/fps)
            vals.append(s.apply(WHITE,75,.5))
        self.assertEqual(vals,[vals[0]]*4)

    def test_gamer_immediate_attack_and_smooth_release(self):
        s=RGBSmoother();s.apply(BLACK,100,0,immediate_attack=True)
        target=["#00ff00"]+BLACK[1:]
        self.assertEqual(s.apply(target,100,0,immediate_attack=True),target)
        released=s.apply(BLACK,100,1/60,immediate_attack=True)
        self.assertTrue(0<int(released[0][3:5],16)<255)
        self.assertEqual(released[1:],BLACK[1:])
        self.assertEqual(s.apply(BLACK,100,3,immediate_attack=True),BLACK)

    def test_typed_fnf_keys(self):
        for i,k in enumerate(f.KEYS):
            if k[2]!="Fn":
                self.assertEqual(f.resolve_fnf_key(f.fnf_key_name(i).lower()),i)
        for name,canonical in ((" espacio ","Space"),(" ","Space"),("espaço","Space"),
                               ("RIGHT SHIFT","Shift R"),("ctrl","Ctrl L"),
                               ("Alt R","Alt R"),("BackSlash","\\"),("escape","Esc")):
            self.assertEqual(f.resolve_fnf_key(name),f.resolve_fnf_key(canonical))
        for name in ("","Fn","Up","no key","F12"):
            with self.assertRaises(ValueError):f.resolve_fnf_key(name)

    def test_profile(self):
        profile=dict(map=f.DEFAULT_MAP.copy(),colors=BLACK,brightness=80)
        validated=f.validate_music_profile(profile)
        self.assertEqual((validated["music_smooth"],validated["game_smooth"]),(0,0))
        validated=f.validate_music_profile(dict(profile,music_smooth=30,game_smooth=70))
        self.assertEqual((validated["music_smooth"],validated["game_smooth"]),(30,70))
        for field in ("music_smooth","game_smooth"):
            for bad in (-1,101,True,50.5,"50"):
                with self.assertRaises(ValueError):f.validate_music_profile(dict(profile,**{field:bad}))
        with self.assertRaises(ValueError):f.validate_music_profile(dict(profile,fnf_keys=[1,1,2,3]))

if __name__=="__main__":unittest.main()

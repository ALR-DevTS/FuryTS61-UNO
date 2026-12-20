"""Offline macro tests; they never send real keyboard input."""
import ctypes as ct
import threading
import time
import unittest
import macro_studio as m

class Fake:
    def __init__(self,keys,fail=None):
        self.keys=keys;self.fail=fail;self.events=[];self.held=set();self.entered=threading.Event()
    def press(self,k):
        if k==self.fail:raise RuntimeError("simulated failure")
        self.held.add(k);self.events.append(("down",k));self.entered.set()
    def release(self,k):
        self.events.append(("up",k));self.held.remove(k)
    def close(self):
        self.events.append(("closed",None))

def settings(seq="W, A, S, D",repeat=False,hold=50,gap=50):
    return dict(macro_sequence=seq,macro_repeat=repeat,macro_hold=hold,macro_gap=gap)

class MacroTests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(m.parse_sequence("w, Control+shift+s, Spacebar"),(("W",),("CTRL","SHIFT","S"),("SPACE",)))
        for x in ("W,","", "W+A","CTRL+CTRL+S","W+CTRL","KEY_FOO","X"*257):
            with self.assertRaises(ValueError):m.parse_sequence(x)
        for val in (-1,True,5001,"50"):
            with self.assertRaises(ValueError):m.macro_settings(dict(settings(),macro_hold=val))
    def test_one_shot(self):
        fake=Fake(set());r=m.MacroRunner(lambda k:fake)
        r.start(settings("CTRL+S"),countdown=0);r.thread.join(2)
        self.assertFalse(r.running);self.assertEqual(fake.events,[("down","CTRL"),("down","S"),("up","S"),("up","CTRL"),("closed",None)])
    def test_cancel_mid_key(self):
        fake=Fake(set());r=m.MacroRunner(lambda k:fake)
        r.start(settings(repeat=True,hold=5000),countdown=0)
        self.assertTrue(fake.entered.wait(1))
        start=time.monotonic();self.assertTrue(r.stop());self.assertLess(time.monotonic()-start,1)
        self.assertEqual(fake.held,set());self.assertEqual(fake.events,[("down","W"),("up","W"),("closed",None)])
    def test_repeat(self):
        fake=Fake(set());r=m.MacroRunner(lambda k:fake)
        r.start(settings(repeat=True),countdown=0)
        deadline=time.monotonic()+3
        while fake.events.count(("down","W"))<2 and time.monotonic()<deadline:time.sleep(.01)
        self.assertTrue(r.stop())
        self.assertGreaterEqual(fake.events.count(("down","W")),2)
        self.assertEqual([k for state,k in fake.events if state=="down"][:5],list("WASDW"))
        self.assertEqual(fake.held,set())
    def test_countdown_cancel(self):
        fake=Fake(set());r=m.MacroRunner(lambda k:fake)
        r.start(settings(repeat=True),countdown=3);self.assertTrue(r.stop())
        self.assertEqual(fake.events,[("closed",None)])
    def test_error_release_chord(self):
        fake=Fake(set(),fail="S");r=m.MacroRunner(lambda k:fake)
        r.start(settings("CTRL+S"),countdown=0);r.thread.join(2)
        self.assertEqual(fake.held,set());self.assertEqual(fake.events,[("down","CTRL"),("up","CTRL"),("closed",None)])
        self.assertEqual(r.status[0],"error")
    def test_guard(self):
        fake=Fake(set());r=m.MacroRunner(lambda k:fake)
        r.start(settings(),countdown=0,start_guard=threading.Event());r.thread.join(2)
        self.assertEqual(fake.events,[("closed",None)]);self.assertEqual(r.status[0],"error")
    def test_win_abi(self):
        self.assertEqual(ct.sizeof(m.INPUT),40 if ct.sizeof(ct.c_void_p)==8 else 28)
        ev=m.keyboard_input("W")
        self.assertEqual((ev.type,ev.ki.wVk,ev.ki.dwFlags),(1,ord("W"),0))
        self.assertEqual(m.keyboard_input("LEFT",True).ki.dwFlags,3)
if __name__=="__main__":unittest.main()

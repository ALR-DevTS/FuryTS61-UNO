"""Offline orchestrator tests; no USB access, sudo or actual writes."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import fury_assistent as fa

class AssistentTests(unittest.TestCase):
    def test_offer_only_native(self):
        for mode in ("custom", "unknown", "permission", "absent", "busy", "demo", "native"):
            self.assertEqual(fa.should_offer(SimpleNamespace(mode=mode)), mode == "native")
        self.assertFalse(fa.should_offer(SimpleNamespace(mode="native"), checking=True))
        self.assertFalse(fa.should_offer(SimpleNamespace(mode="native"), demo=True))

    def exercise(self, fail_at=None, cancel=False):
        calls = []
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "repo"; root.mkdir()
            for name in fa.SCRIPTS:
                path = root / name; path.parent.mkdir(parents=True, exist_ok=True); path.touch()
            backup = Path(d) / "backup"
            devices = iter([(1,0),(0,1),(1,0),(0,1)])
            def run(argv, **kw):
                calls.append(argv)
                self.assertTrue(kw["check"])
                self.assertNotIn("input", kw) # preserve existing prompts
                if len(calls) == fail_at:
                    raise subprocess.CalledProcessError(1, argv)
            with patch.object(fa,"ROOT",root):
                if fail_at or cancel:
                    with self.assertRaises((RuntimeError, subprocess.CalledProcessError)):
                        fa.staged_install(backup, run=run, ask=lambda _: "Salir" if cancel else "CONTINUAR",
                                          output=lambda _:None, devices=lambda:next(devices))
                else:
                    fa.staged_install(backup, run=run, ask=lambda _: "CONTINUAR",
                                      output=lambda _:None, devices=lambda:next(devices))
                    self.assertEqual([Path(x[2]).relative_to(root).as_posix() for x in calls],
                         [fa.SCRIPTS[i] for i in (0,1,2,3,0,4,5)])
        return calls

    def test_order(self): self.assertEqual(len(self.exercise()),7)
    def test_cancel_no_commands(self): self.assertEqual(self.exercise(cancel=True),[])
    def test_each_failure_stops(self):
        for n in range(1,8): self.assertEqual(len(self.exercise(fail_at=n)),n)

if __name__ == "__main__":
    unittest.main()

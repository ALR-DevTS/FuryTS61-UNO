"""Time-based RGB interpolation shared by the UI and headless playback."""
import math


class RGBSmoother:
    def __init__(self):
        self.reset()

    def reset(self):
        self.values = None
        self.last = None

    def apply(self, colors, amount, now, *, immediate_attack=False):
        """Smooth RGB channels without adding frames or delaying gamer attacks."""
        target = [list(bytes.fromhex(c[1:])) for c in colors]
        if not amount or self.values is None or len(target) != len(self.values):
            self.values = [list(map(float, pixel)) for pixel in target]
            self.last = now
            return list(colors)
        dt = max(0.0, now - self.last)
        self.last = now
        strength = (amount / 100) ** 2
        attack = -math.expm1(-dt / max(.001, .14 * strength))
        release = -math.expm1(-dt / max(.001, .28 * strength))
        result = []
        for pixel, desired in zip(self.values, target):
            for c, v in enumerate(desired):
                if v >= pixel[c]:
                    pixel[c] = v if immediate_attack else pixel[c] + (v - pixel[c]) * attack
                else:
                    pixel[c] += (v - pixel[c]) * release
            result.append("#" + bytes(max(0, min(255, round(v))) for v in pixel).hex())
        return result

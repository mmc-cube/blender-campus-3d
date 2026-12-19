"""Wuxi reading room section. Eave diameter is the scale reference, not floor count.

All levels are estimates from XYJG1, DSC_1860 and DSC_4798-1. In particular,
'height' includes the cable mast. Do not stretch the entrance to that height.
"""

from dataclasses import dataclass
from math import cos, radians, sin


@dataclass(frozen=True)
class Section:
    radius: float
    height: float

    def band(self, index):
        """Visible horizontal gallery centrelines; upper ones terminate at the eave."""
        return self.height * (9 + 4.93 * index) / 60

    def wall(self, z):
        """Flared shell inside the projecting ledges. Cap it inside the sloping edge."""
        return self.radius * min(0.965, 0.79 + 0.277 * z / self.height)

    def point(self, t, z, delta=0.0):
        r = self.wall(z) + delta
        return (r * cos(t), r * sin(t), z)

    def eave(self, t):
        # High towards the entrance, low just above the principal lake arch.
        # The unseen back slope is an interpolation, not a known roof plane.
        return self.height * (36.25 + 7.35 * cos(t - radians(156))) / 60

    def eave_radius(self, t):
        """Follow the flared shell cone so the low-side eave stays proportional."""
        return min(
            self.radius,
            self.radius * (0.79 + 0.277 * self.eave(t) / self.height) + 1.40,
        )

    @property
    def collar(self):
        return self.height * 43 / 60

    @property
    def apex(self):
        return self.height * 50.5 / 60

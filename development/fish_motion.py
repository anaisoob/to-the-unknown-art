# SPDX-License-Identifier: GPL-2.0-or-later
"""Slow, independently phased fish paths for the offline native renderer.

Keep Python 3.5 compatibility for Blender 2.79. Each path crosses back through
its local school area instead of continuously orbiting the deposit centre.
"""
import math

FRAMES = 48
DURATION = 8000
ANCHORS = ((-18, -10), (-8, 12), (12, -14), (22, 8), (-14, 0), (6, 18))


def pose(index, phase):
    t = phase + index * 1.719
    ax, ay = ANCHORS[index]
    width, height = 7 + .3*index, 3.5 + .1*index
    x = ax + width * math.sin(t)
    y = ay + height * math.sin(2*t + .12*index) + .4 * math.sin(3*t + .4*index)
    dx = width * math.cos(t)
    dy = 2*height * math.cos(2*t + .12*index) + 1.2 * math.cos(3*t + .4*index)
    return (x, y, -.8 + .25 * math.sin(t)), math.atan2(dy, dx)

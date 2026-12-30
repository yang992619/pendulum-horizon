"""Ideal double pendulum. Angles in radians, time in seconds, SI units."""

from math import cos, radians, sin
from typing import NamedTuple

G = 9.81
FPS = 60
SECONDS = 8


class State(NamedTuple):
    a: float
    b: float
    u: float
    v: float


def release(upper_deg, lower_deg):
    return State(radians(upper_deg), radians(lower_deg), 0.0, 0.0)


def rhs(y):
    """Solve the symmetric 2 x 2 mass matrix for two 1 kg bobs and 1 m rods."""
    a, b, u, v = y
    c, s = cos(a - b), sin(a - b)
    r1 = -2 * G * sin(a) - s * v * v
    r2 = -G * sin(b) + s * u * u
    det = 2 - c * c
    return u, v, (r1 - c * r2) / det, (2 * r2 - c * r1) / det


def energy(y):
    """Mechanical energy in joules, relative to both bobs at the pivot height."""
    a, b, u, v = y
    return u * u + 0.5 * v * v + u * v * cos(a - b) - G * (2 * cos(a) + cos(b))


def tip(y):
    """Cartesian tip relative to pivot, with y positive upward."""
    a, b, _, _ = y
    return sin(a) + sin(b), -cos(a) - cos(b)


def _shift(y, k, h):
    return (y[0] + h * k[0], y[1] + h * k[1], y[2] + h * k[2], y[3] + h * k[3])


def step(y, h):
    """One fixed-step classical RK4 update."""
    k1 = rhs(y)
    k2 = rhs(_shift(y, k1, h / 2))
    k3 = rhs(_shift(y, k2, h / 2))
    k4 = rhs(_shift(y, k3, h))
    return State(
        *(
            p + (h / 6) * (q + 2 * r + 2 * s + t)
            for p, q, r, s, t in zip(y, k1, k2, k3, k4)
        )
    )


def trace(y, substeps=8, frames=SECONDS * FPS):
    """Include t=0, then record at fixed observation times for any solver step."""
    if not isinstance(substeps, int) or substeps < 1 or frames < 0:
        raise ValueError("Use a positive integer substep count and nonnegative frames")
    h = 1 / (FPS * substeps)
    yield y
    for _ in range(frames):
        for _ in range(substeps):
            y = step(y, h)
        yield y

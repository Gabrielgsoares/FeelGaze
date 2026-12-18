"""Filtro "One Euro" para suavizar o cursor.

Ideia: quando o olhar está parado, o filtro suaviza bastante (tira o tremor);
quando o olhar se move rápido, ele suaviza pouco (o cursor não fica atrasado).
Referência: Casiez, Roussel e Vogel (2012), "1€ Filter".
"""

import math


def _alpha(cutoff, dt):
    tau = 1.0 / (2 * math.pi * cutoff)
    return 1.0 / (1.0 + tau / dt)


class OneEuroFilter:
    def __init__(self, min_cutoff=1.0, beta=0.007, d_cutoff=1.0):
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self.reset()

    def reset(self):
        self._x = None
        self._dx = 0.0
        self._t = None

    def __call__(self, t, x):
        if self._x is None:
            self._x, self._t = x, t
            return x
        dt = t - self._t
        if dt <= 0:
            return self._x
        dx = (x - self._x) / dt
        self._dx = self._dx + _alpha(self.d_cutoff, dt) * (dx - self._dx)
        cutoff = self.min_cutoff + self.beta * abs(self._dx)
        self._x = self._x + _alpha(cutoff, dt) * (x - self._x)
        self._t = t
        return self._x


class PointFilter:
    """Aplica o One Euro separadamente em x e y."""

    def __init__(self, min_cutoff=1.0, beta=0.007):
        self.fx = OneEuroFilter(min_cutoff, beta)
        self.fy = OneEuroFilter(min_cutoff, beta)

    def reset(self):
        self.fx.reset()
        self.fy.reset()

    def __call__(self, t, point):
        return self.fx(t, point[0]), self.fy(t, point[1])

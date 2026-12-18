"""Gestos baseados em tempo: clique por fixação e "segurar por X segundos".

As classes recebem o horário (`now`) de fora, então dá para testar sem esperar.
"""

import math


class DwellClicker:
    """Clica quando o cursor fica parado (dentro de um raio) por um tempo.

    - Nos primeiros `start_delay` segundos nada aparece (evita o anel piscando à toa).
    - Depois disso, `progress` vai de 0 a 1; em 1 acontece o clique.
    - Depois de um clique, só clica de novo quando o cursor sair do lugar.
    """

    def __init__(self, dwell_time, radius, start_delay=0.3):
        self.dwell_time = dwell_time
        self.radius = radius
        self.start_delay = start_delay
        self.reset()

    def reset(self):
        self.anchor = None
        self.start = None
        self.armed = True

    def update(self, now, pos):
        """Devolve (progress, clicked). progress é None quando não há fixação em andamento."""
        if self.anchor is None or math.dist(pos, self.anchor) > self.radius:
            self.anchor = pos
            self.start = now
            self.armed = True
            return None, False
        if not self.armed:
            return None, False
        elapsed = now - self.start - self.start_delay
        if elapsed < 0:
            return None, False
        progress = min(1.0, elapsed / self.dwell_time)
        if progress >= 1.0:
            self.armed = False
            return 1.0, True
        return progress, False


class HoldTrigger:
    """Dispara uma vez quando uma condição fica verdadeira por `hold_time` segundos.

    Para disparar de novo, a condição precisa ficar falsa antes.
    """

    def __init__(self, hold_time):
        self.hold_time = hold_time
        self.reset()

    def reset(self):
        self.start = None
        self.fired = False

    def update(self, now, active):
        """Devolve (progress, fired). progress é None quando a condição não está ativa."""
        if not active:
            self.start = None
            self.fired = False
            return None, False
        if self.fired:
            return None, False
        if self.start is None:
            self.start = now
        progress = min(1.0, (now - self.start) / self.hold_time) if self.hold_time > 0 else 1.0
        if progress >= 1.0:
            self.fired = True
            return 1.0, True
        return progress, False

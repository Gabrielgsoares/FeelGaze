"""Conversa com o aviso na tela (overlay em Electron).

O Python abre o Electron e manda o estado atual (posição do cursor, progresso
do clique, clique ligado/desligado...) como uma linha de JSON por mensagem.
Quando o Python fecha, o Electron percebe e fecha junto.
"""

import json
import os
import subprocess
import sys

from config import ROOT_DIR

OVERLAY_DIR = os.path.join(ROOT_DIR, "overlay")


def _electron_binary():
    name = "electron.cmd" if sys.platform == "win32" else "electron"
    return os.path.join(OVERLAY_DIR, "node_modules", ".bin", name)


class Overlay:
    def __init__(self):
        self._proc = None
        self._last_line = None
        binary = _electron_binary()
        if not os.path.exists(binary):
            print("Aviso: o aviso na tela não está instalado.")
            print("       Para instalar: cd overlay && npm install")
            return
        try:
            self._proc = subprocess.Popen(
                [binary, OVERLAY_DIR],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                text=True,
            )
        except OSError as e:
            print("Aviso: não consegui abrir o aviso na tela:", e)
            self._proc = None

    def send(self, **state):
        if self._proc is None:
            return
        line = json.dumps(state, separators=(",", ":"))
        if line == self._last_line:
            return
        self._last_line = line
        try:
            self._proc.stdin.write(line + "\n")
            self._proc.stdin.flush()
        except (BrokenPipeError, OSError, ValueError):
            self._proc = None

    def close(self):
        if self._proc is None:
            return
        try:
            self._proc.stdin.close()
            self._proc.wait(timeout=2)
        except (OSError, subprocess.TimeoutExpired, ValueError):
            self._proc.kill()
        self._proc = None

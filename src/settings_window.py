"""Janela de ajustes do FeelGaze.

Os botões são grandes e espaçados de propósito: a pessoa vai usar esta janela
clicando com o olhar.

Ao fechar, a janela avisa o programa principal pelo código de saída:
    0 = fechou (salvando ou não), 3 = calibrar de novo, 4 = encerrar o FeelGaze.
"""

import sys

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config import load_config, save_config, step_value

EXIT_RECALIBRATE = 3
EXIT_QUIT = 4

ROWS = [
    ("cursor_speed", "Velocidade do cursor", "Mais baixo = precisa mexer mais, o cursor fica mais calmo"),
    ("dwell_time", "Tempo para clicar", "Quanto tempo olhando parado até clicar"),
    ("dwell_radius", "Tolerância do clique", "Quanto o cursor pode tremer sem cancelar o clique"),
    ("smoothing", "Suavidade do cursor", "Mais suave = mais estável, porém mais lento"),
    ("mouth_sensitivity", "Sensibilidade da boca", "Mais alto = basta abrir menos a boca"),
]

STYLE = """
QWidget { background: #1f2430; color: #f2f2f2; font-size: 18px; }
QLabel#title { font-size: 26px; font-weight: bold; }
QLabel#hint { color: #9aa3b5; font-size: 14px; }
QLabel#value { font-size: 22px; font-weight: bold; min-width: 110px; }
QPushButton {
    background: #343b4d; border: none; border-radius: 14px;
    min-height: 56px; min-width: 64px; font-size: 22px; padding: 0 18px;
}
QPushButton:hover { background: #46506a; }
QPushButton:checked { background: #2f7de1; }
QPushButton#primary { background: #2f7de1; font-weight: bold; }
QPushButton#primary:hover { background: #4a91ee; }
QPushButton#danger { background: #5a2f36; }
QPushButton#danger:hover { background: #7a3a44; }
QFrame#line { background: #343b4d; max-height: 1px; }
"""


def format_value(key, value):
    if key == "dwell_time":
        return f"{value:.1f} s".replace(".", ",")
    if key == "dwell_radius":
        return f"{value} px"
    return f"{value} de 5"


class SettingsWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.value_labels = {}
        self.setWindowTitle("Ajustes do FeelGaze")
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.setStyleSheet(STYLE)
        self.build()
        self.adjustSize()
        self.center_on_screen()

    def build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(14)

        title = QLabel("Ajustes do FeelGaze")
        title.setObjectName("title")
        root.addWidget(title)

        # Modo: olhos ou cabeça
        mode_row = QHBoxLayout()
        mode_row.setSpacing(16)
        label = QLabel("Controlar o cursor com")
        mode_row.addWidget(label, 1)
        self.mode_buttons = {}
        for mode, text in (("eyes", "Olhos"), ("head", "Cabeça")):
            btn = QPushButton(text)
            btn.setCheckable(True)
            btn.clicked.connect(lambda _, m=mode: self.set_mode(m))
            mode_row.addWidget(btn)
            self.mode_buttons[mode] = btn
        root.addLayout(mode_row)

        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(10)
        for row, (key, name, hint) in enumerate(ROWS):
            text = QVBoxLayout()
            text.setSpacing(2)
            text.addWidget(QLabel(name))
            hint_label = QLabel(hint)
            hint_label.setObjectName("hint")
            text.addWidget(hint_label)
            grid.addLayout(text, row, 0)

            minus = QPushButton("–")
            minus.clicked.connect(lambda _, k=key: self.change(k, -1))
            value = QLabel()
            value.setObjectName("value")
            value.setAlignment(Qt.AlignCenter)
            plus = QPushButton("+")
            plus.clicked.connect(lambda _, k=key: self.change(k, +1))
            grid.addWidget(minus, row, 1)
            grid.addWidget(value, row, 2)
            grid.addWidget(plus, row, 3)
            self.value_labels[key] = value
        grid.setColumnStretch(0, 1)
        root.addLayout(grid)

        sound_row = QHBoxLayout()
        sound_row.addWidget(QLabel("Sons"), 1)
        self.sound_button = QPushButton()
        self.sound_button.setCheckable(True)
        self.sound_button.clicked.connect(self.toggle_sound)
        sound_row.addWidget(self.sound_button)
        root.addLayout(sound_row)

        line = QFrame()
        line.setObjectName("line")
        root.addWidget(line)

        actions = QHBoxLayout()
        actions.setSpacing(16)
        recalibrate = QPushButton("Calibrar de novo")
        recalibrate.clicked.connect(lambda: self.finish(save=True, code=EXIT_RECALIBRATE))
        quit_button = QPushButton("Encerrar FeelGaze")
        quit_button.setObjectName("danger")
        quit_button.clicked.connect(lambda: self.finish(save=False, code=EXIT_QUIT))
        actions.addWidget(recalibrate)
        actions.addWidget(quit_button)
        root.addLayout(actions)

        bottom = QHBoxLayout()
        bottom.setSpacing(16)
        cancel = QPushButton("Cancelar")
        cancel.clicked.connect(lambda: self.finish(save=False, code=0))
        save = QPushButton("Salvar")
        save.setObjectName("primary")
        save.clicked.connect(lambda: self.finish(save=True, code=0))
        bottom.addWidget(cancel)
        bottom.addWidget(save)
        root.addLayout(bottom)

        self.refresh()

    def refresh(self):
        for key, label in self.value_labels.items():
            label.setText(format_value(key, self.cfg[key]))
        for mode, btn in self.mode_buttons.items():
            btn.setChecked(self.cfg["mode"] == mode)
        self.sound_button.setChecked(self.cfg["sound"])
        self.sound_button.setText("Ligados" if self.cfg["sound"] else "Desligados")

    def change(self, key, direction):
        self.cfg = step_value(self.cfg, key, direction)
        self.refresh()

    def set_mode(self, mode):
        self.cfg["mode"] = mode
        self.refresh()

    def toggle_sound(self):
        self.cfg["sound"] = not self.cfg["sound"]
        self.refresh()

    def finish(self, save, code):
        if save:
            save_config(self.cfg)
        QApplication.instance().exit(code)

    def center_on_screen(self):
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.center() - self.rect().center())


def main():
    app = QApplication(sys.argv)
    window = SettingsWindow()
    window.show()
    window.raise_()
    window.activateWindow()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()

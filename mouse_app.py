#!/usr/bin/env python3
"""EKSA EM500 Mouse RGB - native desktop app (PySide6).

Run:  python3 mouse_app.py

A real windowed app (not localhost/html). The GUI runs as your user.
When you apply a color, a tiny headless USB helper is escalated to root
via pkexec (graphical password dialog) to write to the mouse. No usbhid
unbind needed; the mouse works while bound.
"""

import importlib.util
import importlib.machinery
import os
import subprocess
import sys

# --- load the mouse driver from the CLI module (file name has spaces) ---
_app_dir = os.path.dirname(os.path.abspath(__file__))
_loader = importlib.machinery.SourceFileLoader(
    "ml", os.path.join(_app_dir, "mouse rgb mods"))
_spec = importlib.util.spec_from_loader("ml", _loader)
_mouse_mod = importlib.util.module_from_spec(_spec)
_loader.exec_module(_mouse_mod)

MODES = _mouse_mod.MODES
COLORS = _mouse_mod.COLORS

HELPER = os.path.join(_app_dir, "mouse_usb_helper.py")

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QComboBox, QColorDialog, QPushButton, QLabel, QSpinBox,
    QFrame, QGridLayout, QMessageBox, QStatusBar,
)
from PySide6.QtGui import QColor


class MouseApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("EKSA EM500 Mouse RGB")
        self.setFixedSize(520, 560)
        self._build_ui()
        self.status.showMessage("Ready")

    # ---------- UI ----------
    def _build_ui(self):
        self.setStyleSheet("""
            QMainWindow { background: #0b0c10; }
            QWidget#Card {
                background: rgba(20, 22, 30, 0.72);
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 20px;
            }
            QLabel { color: #ffffff; font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }
            QLabel#Title { font-size: 17px; font-weight: 600; letter-spacing: -0.2px; color: #ffffff; }
            QLabel#Sub { color: #8e8e93; font-size: 13px; }
            QLabel#Status { color: #8e8e93; font-size: 12px; }
            QLabel#Section { color: #8e8e93; font-size: 11px; font-weight: 600; letter-spacing: 0.4px; text-transform: uppercase; }
            QComboBox, QSpinBox {
                background: rgba(0,0,0,0.35);
                border: 1px solid rgba(255,255,255,0.10);
                color: #ffffff;
                border-radius: 10px;
                padding: 8px 12px;
                font-size: 14px;
                min-height: 36px;
            }
            QComboBox::drop-down { border: none; width: 24px; }
            QSpinBox::up-button, QSpinBox::down-button { width: 0; border: none; }
            QPushButton {
                border: none; border-radius: 10px; padding: 9px 16px;
                font-size: 14px; font-weight: 600; min-height: 36px;
            }
            QPushButton#Primary { background: #0a84ff; color: #ffffff; }
            QPushButton#Primary:hover { background: #2f9cff; }
            QPushButton#Secondary {
                background: rgba(255,255,255,0.08);
                color: #ffffff; border: 1px solid rgba(255,255,255,0.10);
            }
            QPushButton#Secondary:hover { background: rgba(255,255,255,0.14); }
            QPushButton#Danger { background: #ff3b30; color: #ffffff; }
            QPushButton#Danger:hover { background: #ff4d4d; }
            QPushButton:disabled { opacity: 0.55; }
            QFrame#Swatch {
                border: 1px solid rgba(255,255,255,0.2);
                border-radius: 8px;
            }
            QStatusBar { color: #8e8e93; font-size: 12px; background: transparent; }
        """)

        central = QWidget()
        self.setCentralWidget(central)
        lay = QVBoxLayout(central)
        lay.setContentsMargins(24, 24, 24, 24)
        lay.setSpacing(16)

        header = QHBoxLayout()
        self.dot = QLabel("●")
        self.dot.setStyleSheet("color:#8e8e93; font-size: 12px;")
        title = QLabel("EKSA EM500 Mouse RGB")
        title.setObjectName("Title")
        header.addWidget(self.dot)
        header.addWidget(title)
        header.addStretch()
        lay.addLayout(header)
        sub = QLabel("Lighting mode & color")
        sub.setObjectName("Sub")
        lay.addWidget(sub)

        card = QFrame()
        card.setObjectName("Card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(22, 20, 22, 20)
        cl.setSpacing(16)

        cl.addWidget(self._section("Mode"))
        self.mode_cb = QComboBox()
        for m in sorted(MODES):
            self.mode_cb.addItem(f"{m} - {MODES[m]}", m)
        cl.addWidget(self.mode_cb)

        cl.addWidget(self._section("Color"))
        color_row = QHBoxLayout()
        self.color_btn = QPushButton("Choose color")
        self.color_btn.setObjectName("Secondary")
        self.color_btn.clicked.connect(self._choose_color)
        self.swatch = QFrame()
        self.swatch.setObjectName("Swatch")
        self.swatch.setFixedSize(44, 44)
        self._set_swatch(QColor(0, 255, 0))
        self.color_label = QLabel("#00ff00")
        self.color_label.setObjectName("Status")
        color_row.addWidget(self.color_btn)
        color_row.addWidget(self.swatch)
        color_row.addWidget(self.color_label)
        color_row.addStretch()
        cl.addLayout(color_row)

        btn_row = QHBoxLayout()
        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setObjectName("Primary")
        self.btn_apply.clicked.connect(self._apply)
        self.btn_off = QPushButton("Off")
        self.btn_off.setObjectName("Danger")
        self.btn_off.clicked.connect(self._off)
        btn_row.addWidget(self.btn_apply)
        btn_row.addWidget(self.btn_off)
        cl.addLayout(btn_row)

        cl.addWidget(self._section("Custom RGB + mode byte"))
        custom = QGridLayout()
        custom.setSpacing(8)
        self.s_r = QSpinBox(); self.s_r.setRange(0, 255); self.s_r.setValue(0)
        self.s_g = QSpinBox(); self.s_g.setRange(0, 255); self.s_g.setValue(0)
        self.s_b = QSpinBox(); self.s_b.setRange(0, 255); self.s_b.setValue(0)
        self.s_m = QSpinBox(); self.s_m.setRange(0, 31); self.s_m.setValue(0)
        for sp in (self.s_r, self.s_g, self.s_b, self.s_m):
            sp.setFixedWidth(64)
        custom.addWidget(QLabel("R"), 0, 0); custom.addWidget(self.s_r, 0, 1)
        custom.addWidget(QLabel("G"), 0, 2); custom.addWidget(self.s_g, 0, 3)
        custom.addWidget(QLabel("B"), 1, 0); custom.addWidget(self.s_b, 1, 1)
        custom.addWidget(QLabel("mode"), 1, 2); custom.addWidget(self.s_m, 1, 3)
        self.btn_custom = QPushButton("Apply custom")
        self.btn_custom.setObjectName("Secondary")
        self.btn_custom.clicked.connect(self._apply_custom)
        custom.addWidget(self.btn_custom, 2, 0, 1, 4)
        cl.addLayout(custom)

        self.status = QStatusBar()
        self.setStatusBar(self.status)

        cl.addStretch()
        lay.addWidget(card)

    def _section(self, text):
        l = QLabel(text)
        l.setObjectName("Section")
        return l

    def _set_swatch(self, color: QColor):
        self.swatch.setStyleSheet(
            "QFrame#Swatch { background-color: %s; border: 1px solid rgba(255,255,255,0.2); border-radius: 8px; }"
            % color.name())

    # ---------- USB write via pkexec helper ----------
    def _run_helper(self, mode, r, g, b, label):
        try:
            result = subprocess.run(
                ["pkexec", "python3", HELPER, str(mode), str(r), str(g), str(b)],
                capture_output=True, text=True, timeout=30)
        except FileNotFoundError:
            QMessageBox.critical(self, "pkexec not found",
                                 "pkexec is not installed; cannot elevate to root.")
            return
        except subprocess.TimeoutExpired:
            QMessageBox.critical(self, "Timeout", "The USB write timed out.")
            return
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, "Helper failed", str(e))
            return

        if result.returncode == 0:
            self.status.showMessage("Applied " + label)
            self.dot.setStyleSheet("color:#34c759; font-size: 12px;")
        else:
            err = (result.stderr or "").strip() or "unknown error"
            QMessageBox.critical(self, "Apply failed", err)
            self.status.showMessage("Apply failed: " + label)

    def _apply(self):
        mode = self.mode_cb.currentData()
        color = QColor(self.color_label.text())
        self._run_helper(mode, color.red(), color.green(), color.blue(),
                         self.mode_cb.currentText())

    def _off(self):
        self._run_helper(0x00, 0, 0, 0, "Off")

    def _choose_color(self):
        initial = QColor(self.color_label.text())
        col = QColorDialog.getColor(initial, self, "Pick color")
        if col.isValid():
            self.color_label.setText(col.name())
            self._set_swatch(col)

    def _apply_custom(self):
        self._run_helper(self.s_m.value(), self.s_r.value(), self.s_g.value(),
                         self.s_b.value(), "custom")


def main():
    app = QApplication(sys.argv)
    win = MouseApp()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

"""Общие виджеты и помощники интерфейса."""
from __future__ import annotations

import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QRectF, QThread, QTimer, Qt, Signal, QUrl
from PySide6.QtGui import QColor, QCursor, QDesktopServices, QFont, QLinearGradient, QPainter
from PySide6.QtWidgets import (
    QAbstractButton, QApplication, QDialog, QDialogButtonBox, QFrame, QHBoxLayout,
    QLineEdit, QMenu, QMessageBox, QPlainTextEdit, QProgressBar, QScrollArea, QStackedWidget, QTextBrowser,
    QVBoxLayout, QWidget,
)
from PySide6.QtWidgets import QComboBox as _QComboBox, QCheckBox as _QCheckBox, QFileDialog as _QFileDialog
from PySide6.QtWidgets import QInputDialog as _QInputDialog, QLabel as _QLabel, QPushButton as _QPushButton

from . import theme
from .core import cleaner
from .core.config import Config
from .i18n import tr

# ---- виджеты, которые сами переводят текст (tr) при создании и setText
class QLabel(_QLabel):
    def __init__(self, text="", *a):
        super().__init__(tr(text), *a)

    def setText(self, t):
        super().setText(tr(t))


class QPushButton(_QPushButton):
    def __init__(self, text="", *a):
        super().__init__(tr(text), *a)

    def setText(self, t):
        super().setText(tr(t))

    def setToolTip(self, t):
        super().setToolTip(tr(t))


class QComboBox(_QComboBox):
    def addItem(self, text, *a):
        super().addItem(tr(text), *a)


class QCheckBox(_QCheckBox):
    def __init__(self, text="", *a):
        super().__init__(tr(text), *a)

    def setText(self, t):
        super().setText(tr(t))


class QFileDialog(_QFileDialog):
    @staticmethod
    def getOpenFileNames(parent=None, caption="", directory="", filter=""):
        return _QFileDialog.getOpenFileNames(parent, tr(caption), directory, tr(filter))

    @staticmethod
    def getOpenFileName(parent=None, caption="", directory="", filter=""):
        return _QFileDialog.getOpenFileName(parent, tr(caption), directory, tr(filter))

    @staticmethod
    def getSaveFileName(parent=None, caption="", directory="", filter=""):
        return _QFileDialog.getSaveFileName(parent, tr(caption), directory, tr(filter))

    @staticmethod
    def getExistingDirectory(parent=None, caption="", directory=""):
        return _QFileDialog.getExistingDirectory(parent, tr(caption), directory)


class QInputDialog(_QInputDialog):
    @staticmethod
    def getText(parent, title, label_, value=""):
        return _QInputDialog.getText(parent, tr(title), tr(label_), QLineEdit.Normal, value)


# ---------------------------------------------------------------- helpers
class Task(QThread):
    finished_with = Signal(object, object)

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    def run(self):
        try:
            self.finished_with.emit(self.fn(), None)
        except Exception as e:  # noqa: BLE001
            self.finished_with.emit(None, e)


_alive: set[Task] = set()


def run_async(fn, cb):
    t = Task(fn)
    _alive.add(t)
    t.finished_with.connect(cb)
    # ссылку держим, пока поток не завершится полностью, а не до получения результата
    t.finished.connect(lambda: _alive.discard(t))
    t.start()
    return t


class Switch(QAbstractButton):
    """Тактильный переключатель: утопленная дорожка и выпуклая ручка."""

    def __init__(self):
        super().__init__()
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(52, 28)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(0.45)
        c, on = theme.C, self.isChecked()
        track = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        g = QLinearGradient(0, 0, 0, track.height())
        g.setColorAt(0, QColor(c["accent_lo" if on else "inset1"]))
        g.setColorAt(1, QColor(c["accent_hi" if on else "inset2"]))
        p.setPen(QColor(c["edge_lo"]))
        p.setBrush(g)
        p.drawRoundedRect(track, 13.5, 13.5)
        knob = QRectF(27 if on else 3, 3, 22, 22)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 60))
        p.drawEllipse(knob.translated(0, 1.5))
        g = QLinearGradient(0, knob.top(), 0, knob.bottom())
        g.setColorAt(0, QColor("#ffffff" if on or theme.NAME == "light" else "#85868c"))
        g.setColorAt(1, QColor("#d9d7d4" if on or theme.NAME == "light" else "#4a4b50"))
        p.setPen(QColor(c["edge_lo"]))
        p.setBrush(g)
        p.drawEllipse(knob)


def label(text, name=None, wrap=False):
    l = QLabel(text)
    if name:
        l.setObjectName(name)
    l.setWordWrap(wrap)
    return l


def scroll_list():
    sa = QScrollArea()
    sa.setWidgetResizable(True)
    sa.viewport().setObjectName("viewport")
    inner = QWidget()
    inner.setObjectName("inner")
    lay = QVBoxLayout(inner)
    lay.setContentsMargins(0, 0, 8, 0)
    lay.setSpacing(6)
    lay.addStretch()
    sa.setWidget(inner)
    return sa, lay


def clear_layout(lay):
    while lay.count() > 1:
        it = lay.takeAt(0)
        if it.widget():
            it.widget().deleteLater()


def seg_bar(buttons):
    """Сегментированный переключатель в общей «ванночке»."""
    bar = QFrame()
    bar.setObjectName("segbar")
    h = QHBoxLayout(bar)
    h.setContentsMargins(4, 4, 4, 4)
    h.setSpacing(2)
    for b in buttons:
        b.setObjectName("seg")
        b.setCheckable(True)
        h.addWidget(b)
    return bar


def page_header(title, sub):
    box = QVBoxLayout()
    box.setSpacing(2)
    box.addWidget(label(title, "title"))
    box.addWidget(label(sub, "muted", True))
    return box


def info(parent, text, title="Aptimizer"):
    QMessageBox.information(parent, title, tr(text))


def warn(parent, text):
    QMessageBox.warning(parent, "Aptimizer", tr(text))


def ask(parent, text) -> bool:
    m = QMessageBox(QMessageBox.Question, "Aptimizer", tr(text), QMessageBox.Yes | QMessageBox.No, parent)
    m.button(QMessageBox.Yes).setText(tr("Да"))
    m.button(QMessageBox.No).setText(tr("Нет"))
    return m.exec() == QMessageBox.Yes


class TextDialog(QDialog):
    def __init__(self, parent, title, note, text):
        super().__init__(parent)
        self.setWindowTitle(tr(title))
        self.resize(640, 520)
        lay = QVBoxLayout(self)
        lay.addWidget(label(note, "muted", True))
        box = QPlainTextEdit(text)
        box.setReadOnly(True)
        lay.addWidget(box)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.rejected.connect(self.reject)
        bb.button(QDialogButtonBox.Close).setText(tr("Закрыть"))
        lay.addWidget(bb)


class Checklist(QDialog):
    def __init__(self, parent, title, items: list[str], extra: str | None = None):
        super().__init__(parent)
        self.setWindowTitle(tr(title))
        self.setMinimumWidth(380)
        lay = QVBoxLayout(self)
        lay.addWidget(label(title, "title"))
        sa, inner = scroll_list()
        sa.setMinimumHeight(260)
        self.boxes = []
        for it in items:
            cb = QCheckBox(it)
            cb.setChecked(True)
            inner.insertWidget(inner.count() - 1, cb)
            self.boxes.append(cb)
        lay.addWidget(sa)
        self.extra = None
        if extra:
            self.extra = QCheckBox(extra)
            self.extra.setChecked(True)
            lay.addWidget(self.extra)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Cancel).setText(tr("Отмена"))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def selected(self):
        return [b.text() for b in self.boxes if b.isChecked()], bool(self.extra and self.extra.isChecked())



__all__ = [n for n in list(globals()) if not n.startswith("__") and n != "annotations"]

"""Вкладка HyperWest: сетка модов — что стоит и что обновилось; установка в лаунчере автора."""
from __future__ import annotations

import time

from PySide6.QtCore import QPointF, QSize
from PySide6.QtGui import QPainterPath, QPen
from PySide6.QtWidgets import QAbstractButton, QGridLayout, QScrollArea, QSizePolicy

from . import theme, tiles
from .core import hyperwest
from .ui_common import *  # noqa: F403

# состояние -> (цвет темы, короткая подпись на карточке, полная в подсказке)
STATES = {"ok": ("ok", "Установлен: v{have}", "Установлен: v{have}"),
          "update": ("warn", "Обновление: v{have} → v{latest}", "Есть обновление: v{have} → v{latest}"),
          "lost": ("warn", "Файлы пропали", "Файлы мода пропали (обновление DCS?) — поставьте заново в лаунчере HyperWest"),
          "manual": ("muted", "Стоит, версия неизвестна", "Установлен не через лаунчер, версия неизвестна · в каталоге v{latest}"),
          "none": ("muted", "Не установлен · v{latest}", "Не установлен · в каталоге v{latest}")}


def glyph(mod_id: str) -> str:
    for part, name in (("tablet", "f15"), ("lights", "bulb"), ("nvg", "vr"), ("map", "library"), ("shahed", "mig")):
        if part in mod_id:
            return name
    return "apache"


class Card(QAbstractButton):
    def __init__(self, mod: hyperwest.Mod):
        super().__init__()
        self.mod = mod
        color, short, full = STATES[mod.state]
        self.color, self.line = color, tr(short).format(have=mod.have, latest=mod.latest)
        hint = tr(full).format(have=mod.have, latest=mod.latest)
        self.setToolTip(mod.title + "\n" + hint + ("\n\n" + mod.changes if mod.changes else ""))
        self.setAccessibleName(f"{mod.title}. {hint}")
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(168)

    def sizeHint(self):
        return QSize(170, 168)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        hot = self.underMouse() or self.hasFocus()
        box = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        shape = QPainterPath()
        shape.addRoundedRect(box, 18, 18)
        fill = QColor(theme.C["text"])
        fill.setAlpha(34 if hot else 16)
        p.fillPath(shape, fill)
        edge = QColor(theme.C["text"])
        edge.setAlpha(110 if hot else 45)
        p.strokePath(shape, QPen(edge, 1.2))
        p.drawPixmap(QPointF(self.width() / 2 - 36, 10), tiles.icon_pixmap(glyph(self.mod.id), 56, hot, self.devicePixelRatioF()))
        f = self.font()
        f.setPixelSize(13)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(theme.C["strong"]))
        p.drawText(QRectF(10, 90, self.width() - 20, 38), Qt.AlignHCenter | Qt.AlignVCenter | Qt.TextWordWrap, self.mod.title)
        f.setPixelSize(11)
        f.setBold(self.color != "muted")
        p.setFont(f)
        p.setPen(QColor(theme.C["muted" if self.color == "muted" else self.color]))
        p.drawText(QRectF(8, 132, self.width() - 16, 28), Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, self.line)


class HyperWestPage(QWidget):
    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg, self.shown, self.cards, self.columns = cfg, None, [], 0
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 20)
        v.setSpacing(10)
        v.addWidget(label("HyperWest", "title"))
        v.addWidget(label("Моды автора HyperWest. Здесь видно, что стоит и что обновилось; скачивает и ставит их его лаунчер — доступ по ключу выдаёт автор. Нажмите на мод, чтобы открыть лаунчер.", "muted", True))
        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setFrameShape(QFrame.NoFrame)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.area.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }")
        inner = QWidget()
        self.grid = QGridLayout(inner)
        self.grid.setContentsMargins(0, 0, 6, 0)
        self.grid.setSpacing(12)
        self.grid.setAlignment(Qt.AlignTop)
        self.area.setWidget(inner)
        v.addWidget(self.area, 1)
        self.note = label("", "muted", True)
        v.addWidget(self.note)
        h = QHBoxLayout()
        self.open = QPushButton("Открыть HyperWest Launcher")
        self.open.setObjectName("primary")
        self.open.clicked.connect(self.launch)
        page = QPushButton("Страница на GitHub ↗")
        page.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(hyperwest.PAGE_URL)))
        h.addWidget(self.open)
        h.addWidget(page)
        h.addStretch()
        v.addLayout(h)
        self.timer = QTimer(self)                      # лаунчер HyperWest мог что-то поставить
        self.timer.setInterval(4000)
        self.timer.timeout.connect(self.refresh)

    def arrange(self):
        width = self.area.viewport().width()
        self.columns = max(2, min(5, width // 180))
        while self.grid.count():
            self.grid.takeAt(0)
        for column in range(5):
            self.grid.setColumnStretch(column, 1 if column < self.columns else 0)
        for i, card in enumerate(self.cards):
            self.grid.addWidget(card, i // self.columns, i % self.columns)

    def refresh(self):
        mods = hyperwest.mods(self.cfg.game, self.cfg.user, self.cfg.lang)
        have = hyperwest.launcher() is not None
        self.open.setEnabled(have)
        if (mods, have, self.cfg.lang) == self.shown:
            return
        self.shown = (mods, have, self.cfg.lang)
        for card in self.cards:
            self.grid.removeWidget(card)
            card.hide()
            card.deleteLater()
        self.cards = [Card(m) for m in mods]
        for card in self.cards:
            card.clicked.connect(self.launch)
        self.arrange()
        stamp = hyperwest.catalog_time()
        if not have:
            self.note.setText(tr("Лаунчер HyperWest не найден на этом компьютере."))
        elif stamp:
            self.note.setText(tr("Список версий лаунчер HyperWest обновлял {d}. Чтобы проверить новые, откройте его.").format(
                d=time.strftime("%d.%m.%Y %H:%M", time.localtime(stamp))))
        else:
            self.note.setText(tr("Откройте лаунчер HyperWest один раз, чтобы он загрузил список модов."))

    def launch(self, *_):
        try:
            hyperwest.open_launcher()
        except OSError as e:
            warn(self, str(e))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.cards and max(2, min(5, self.area.viewport().width() // 180)) != self.columns:
            self.arrange()

    def showEvent(self, e):
        super().showEvent(e)
        self.refresh()
        self.arrange()
        self.timer.start()

    def hideEvent(self, e):
        self.timer.stop()
        super().hideEvent(e)

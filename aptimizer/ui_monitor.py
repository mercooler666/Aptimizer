"""Мониторинг ПК: стеклянные круги с плавной анимацией. Опрос и анимация идут только при открытой странице."""
from __future__ import annotations

from PySide6.QtGui import QConicalGradient, QFont, QPen
from PySide6.QtWidgets import QGridLayout

from . import theme
from .core import monitor
from .ui_common import *  # noqa: F403

GB = 1024 ** 3


class Ring(QWidget):
    def __init__(self, title: str):
        super().__init__()
        self.title = title
        self.target: float | None = None
        self.shown, self.spin = 0.0, 0.0
        self.value_text, self.sub = "—", ""
        self.setMinimumSize(170, 176)
        self.setAccessibleName(tr(title))

    def set(self, fraction: float | None, text: str, sub: str = ""):
        self.target, self.value_text, self.sub = fraction, text, sub
        self.setAccessibleDescription(f"{text} {sub}")
        self.update()

    def step(self):
        self.shown += ((self.target or 0) - self.shown) * 0.12
        self.spin = (self.spin + 2.2) % 360
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        side = min(self.width(), self.height() - 40) - 16
        r = QRectF((self.width() - side) / 2, 8, side, side)
        ink = QColor(theme.C["strong"])
        hot = self.shown > 0.88
        face = QColor(ink)
        face.setAlpha(12)
        p.setPen(Qt.NoPen)
        p.setBrush(face)
        p.drawEllipse(r.adjusted(10, 10, -10, -10))
        track = QColor(ink)
        track.setAlpha(30)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(track, 9, Qt.SolidLine, Qt.RoundCap))
        p.drawEllipse(r)
        if self.target is not None and self.shown > 0.002:
            base = QColor(theme.C["bad"]) if hot else ink
            span = int(-360 * 16 * min(self.shown, 1.0))
            for width, alpha in ((22, 16), (16, 30)):              # свечение под дугой
                glow = QColor(base)
                glow.setAlpha(alpha)
                p.setPen(QPen(glow, width, Qt.SolidLine, Qt.RoundCap))
                p.drawArc(r, 90 * 16, span)
            flow = QConicalGradient(r.center(), -self.spin)        # блик медленно бежит по кругу
            dim = QColor(base)
            dim.setAlpha(150)
            for stop, c in ((0, base), (0.35, dim), (0.7, base), (0.85, dim), (1, base)):
                flow.setColorAt(stop, c)
            p.setPen(QPen(flow, 9, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(r, 90 * 16, span)
        f = QFont(self.font())
        f.setPixelSize(max(20, int(side * 0.2)))
        f.setBold(True)
        p.setFont(f)
        p.setPen(ink)
        p.drawText(r.adjusted(0, -8, 0, -8), Qt.AlignCenter, self.value_text)
        f.setPixelSize(11)
        f.setBold(False)
        p.setFont(f)
        p.setPen(QColor(theme.C["muted"]))
        p.drawText(r.adjusted(14, side * 0.34, -14, side * 0.34), Qt.AlignCenter, self.sub)
        f.setPixelSize(13)
        p.setFont(f)
        p.setPen(QColor(theme.C["text"]))
        p.drawText(QRectF(0, r.bottom() + 10, self.width(), 22), Qt.AlignCenter, tr(self.title))


class MonitorPage(QWidget):
    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        self.sampler: monitor.Sampler | None = None
        self.pending = False
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 24)
        v.addWidget(label("Мониторинг", "title"))
        self.card = label("", "muted")
        v.addWidget(self.card)
        grid = QGridLayout()
        grid.setSpacing(10)
        self.rings = {k: Ring(t) for k, t in (("cpu", "Процессор"), ("gpu", "Видеокарта"), ("ram", "Память"),
                                              ("vram", "Видеопамять"), ("temp", "Температура GPU"), ("disk", "Диск с игрой"))}
        for i, ring in enumerate(self.rings.values()):
            grid.addWidget(ring, i // 3, i % 3)
        v.addLayout(grid, 1)
        self.line = label("", "muted", True)
        v.addWidget(self.line)
        self.poll_timer = QTimer(self, interval=1000, timeout=self.request)
        self.anim = QTimer(self, interval=33, timeout=self.animate)

    def reload(self):
        self.request()

    def showEvent(self, e):
        super().showEvent(e)
        self.poll_timer.start()
        self.anim.start()

    def hideEvent(self, e):
        self.poll_timer.stop()
        self.anim.stop()
        super().hideEvent(e)

    def animate(self):
        if not self.window().isMinimized():
            for ring in self.rings.values():
                ring.step()

    def request(self):
        if self.pending or self.window().isMinimized():
            return
        self.pending = True
        game = str(self.cfg.game) if self.cfg.game else ""

        def work():
            if self.sampler is None:
                self.sampler = monitor.Sampler(game)
            return self.sampler.sample()
        run_async(work, self.show_sample)

    def show_sample(self, d, err):
        self.pending = False
        if err or not d:
            self.line.setText(str(err))
            return
        na, gpu = tr("нет данных"), d["gpu"] or {}
        r = self.rings
        r["cpu"].set(d["cpu"] / 100, f"{d['cpu']:.0f}%", tr("потоков: {n}").format(n=d["cores"]))
        load = gpu.get("load")
        r["gpu"].set(None if load is None else load / 100, na if load is None else f"{load}%")
        r["ram"].set(d["ram"] / 100, f"{d['ram']:.0f}%", f"{d['ram_used'] / GB:.1f} / {d['ram_total'] / GB:.0f} GB")
        if gpu.get("total"):
            r["vram"].set(gpu["used"] / gpu["total"], f"{100 * gpu['used'] / gpu['total']:.0f}%",
                          f"{gpu['used'] / GB:.1f} / {gpu['total'] / GB:.0f} GB")
        else:
            r["vram"].set(None, na)
        temp = gpu.get("temp")
        r["temp"].set(None if temp is None else temp / 100, na if temp is None else f"{temp}°")
        disk = d["disk"]
        r["disk"].set(None if disk is None else disk / 100, na if disk is None else f"{disk:.0f}%",
                      "" if disk is None else tr("свободно {n} GB").format(n=f"{d['disk_free'] / GB:.0f}"))
        self.card.setText(gpu.get("name") or tr("Видеокарта NVIDIA не найдена"))
        parts = [tr("Сеть: ↓ {d} МБ/с · ↑ {u} МБ/с").format(d=f"{d['down'] / 1e6:.1f}", u=f"{d['up'] / 1e6:.1f}")]
        if d["dcs"]:
            parts.append(tr("DCS занимает {n} GB памяти").format(n=f"{d['dcs'] / GB:.1f}"))
        parts.append(tr("Температуру процессора Windows без драйвера не отдаёт."))
        self.line.setText("   ·   ".join(parts))

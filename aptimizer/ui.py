from __future__ import annotations

import sys
from datetime import datetime

from PySide6.QtCore import QSize
from PySide6.QtWidgets import QCheckBox as _QCheckBox

from . import i18n, logo, theme
from . import __version__
from .core import releases, updater
from .core import ai, cleaner, collect, controls, paths, secret, system, vrsoft
from .core.cleaner import human
from .glass import GlassBar, GlassTile, IconScreen, wallpaper
from .ui_common import *  # noqa: F403
from .ui_dlss import DlssPage
from .ui_mods import ModsPage
from .ui_mymods import MyModPage
from .ui_presets import PresetsPage
from .ui_trouble import TroubleshootPage


# ---------------------------------------------------------------- pages
class CleanPage(QWidget):
    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        self.rows: list[tuple[cleaner.Target, QCheckBox, QLabel]] = []
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 24)
        v.setSpacing(14)
        v.addLayout(page_header("Очистка", "Кеши шейдеров и мусор DCS. Удаляется только содержимое, сами папки остаются."))
        self.sa, self.lay = scroll_list()
        v.addWidget(self.sa, 1)
        self.bar = QProgressBar()
        self.bar.setRange(0, 0)
        self.bar.hide()
        v.addWidget(self.bar)
        self.hint = label("После очистки шейдеров первый запуск DCS и первые загрузки миссий будут дольше: кеш пересоберётся.",
                          "muted", True)
        v.addWidget(self.hint)
        h = QHBoxLayout()
        self.total = label("", "muted")
        h.addWidget(self.total, 1)
        self.refresh_btn = QPushButton("Пересчитать")
        self.refresh_btn.clicked.connect(self.reload)
        self.go = QPushButton("Очистить выбранное")
        self.go.setObjectName("primary")
        self.go.clicked.connect(self.clean)
        h.addWidget(self.refresh_btn)
        h.addWidget(self.go)
        v.addLayout(h)

    def reload(self):
        clear_layout(self.lay)
        self.rows.clear()
        for t in cleaner.build_targets(self.cfg.user):
            row = QFrame()
            row.setObjectName("row")
            h = QHBoxLayout(row)
            h.setContentsMargins(14, 10, 14, 10)
            cb = QCheckBox()
            cb.setChecked(t.default and t.exists)
            cb.setEnabled(t.exists)
            cb.toggled.connect(self.update_total)
            txt = QVBoxLayout()
            txt.setSpacing(0)
            txt.addWidget(QLabel(t.label))
            txt.addWidget(label(t.desc if t.exists else "Не найдено", "desc"))
            size = QLabel("…")
            size.setObjectName("muted")
            h.addWidget(cb)
            h.addLayout(txt, 1)
            h.addWidget(size)
            self.lay.insertWidget(self.lay.count() - 1, row)
            self.rows.append((t, cb, size))
        self.sizes: dict[str, int] = {}
        for index, title in ((0, "КЕШИ"), (next((i for i, r in enumerate(self.rows) if r[0].recycle), None), "МУСОР")):
            if index is not None:
                at = self.lay.indexOf(self.rows[index][1].parentWidget())
                self.lay.insertWidget(at, label(title, "section"))
        run_async(lambda: {t.key: cleaner.dir_size(t.path) for t, _, _ in self.rows}, self._sized)

    def _sized(self, res, err):
        if err or res is None:
            return
        self.sizes = res
        for t, _, lab in self.rows:
            lab.setText(human(res.get(t.key, 0)) if t.exists else "—")
        self.update_total()

    def update_total(self):
        sel = sum(self.sizes.get(t.key, 0) for t, cb, _ in self.rows if cb.isChecked())
        self.total.setText(f"Будет освобождено: {human(sel)}" if self.sizes else "Считаю размеры…")

    def clean(self):
        running = cleaner.dcs_running()
        if running:
            warn(self, "DCS запущен — закройте игру перед очисткой.")
            return
        chosen = [t for t, cb, _ in self.rows if cb.isChecked()]
        if not chosen:
            info(self, "Ничего не выбрано.")
            return
        names = "\n".join("• " + t.label for t in chosen)
        note = ("\n\nСкриншоты и повторы уйдут в Корзину — место освободится после её очистки."
                if any(t.recycle for t in chosen) else "")
        if not ask(self, f"Очистить содержимое:\n\n{names}{note}\n\nПродолжить?"):
            return
        self.go.setEnabled(False)
        self.bar.show()

        def work():
            freed, binned, errs = 0, 0, []
            for t in chosen:
                f, e = (cleaner.recycle_dir if t.recycle else cleaner.clear_dir)(t.path)
                if t.recycle:
                    binned += f
                else:
                    freed += f
                if e:
                    errs.append(t.label)
            return freed, binned, errs

        def done(res, err):
            self.bar.hide()
            self.go.setEnabled(True)
            if err:
                warn(self, f"Ошибка: {err}")
                return
            freed, binned, errs = res
            msg = f"Освобождено: {human(freed)}"
            if binned:
                msg += f"\nПеремещено в Корзину: {human(binned)}"
            if errs:
                msg += "\n\nНе всё удалось (файлы заняты или нужны права администратора):\n" + "\n".join("• " + e for e in errs)
            info(self, msg)
            self.reload()
        run_async(work, done)


class ControlsPage(QWidget):
    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        self.boxes: list[tuple[str, QCheckBox]] = []
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 24)
        v.setSpacing(14)
        v.addLayout(page_header("Управление", "Экспорт и импорт биндов (Config\\Input) одним архивом."))
        self.sa, self.lay = scroll_list()
        v.addWidget(self.sa, 1)
        self.opts = QCheckBox("Добавить options.lua (графика, VR и прочие настройки игры)")
        self.opts.setChecked(True)
        v.addWidget(self.opts)
        v.addWidget(label("Бинды привязаны к имени и GUID устройства. На другом ПК или после переподключения "
                          "устройств DCS может их не подхватить.", "muted", True))
        h = QHBoxLayout()
        all_ = QPushButton("Выбрать все")
        all_.clicked.connect(lambda: [b.setChecked(True) for _, b in self.boxes])
        none = QPushButton("Снять")
        none.clicked.connect(lambda: [b.setChecked(False) for _, b in self.boxes])
        h.addWidget(all_)
        h.addWidget(none)
        h.addStretch()
        imp = QPushButton("Импорт…")
        imp.clicked.connect(self.do_import)
        exp = QPushButton("Экспорт")
        exp.setObjectName("primary")
        exp.clicked.connect(self.do_export)
        h.addWidget(imp)
        h.addWidget(exp)
        v.addLayout(h)
        h2 = QHBoxLayout()
        self.auto = label("", "muted", True)
        h2.addWidget(self.auto, 1)
        nb = QPushButton("Бэкап сейчас")
        nb.clicked.connect(self.backup_now)
        ob = QPushButton("Папка автобэкапов")
        ob.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(controls.auto_dir()))))
        h2.addWidget(nb)
        h2.addWidget(ob)
        v.addLayout(h2)

    def backup_now(self):
        if not self.cfg.user:
            return
        f, fp = controls.auto_backup(self.cfg.user, system.game_version(self.cfg.game), "", force=True)
        self.cfg.last_backup_fp = fp
        self.cfg.save()
        self.show_auto(f)

    def show_auto(self, newest=None):
        files = sorted((p for p in controls.auto_dir().glob("controls_*.zip") if "before_import" not in p.name), key=lambda p: p.stat().st_mtime, reverse=True)
        txt = "Автобэкап: при каждом запуске Aptimizer, если управление изменилось (хранятся последние 10). "
        if files:
            txt += f"Последний: {datetime.fromtimestamp(files[0].stat().st_mtime):%d.%m.%Y %H:%M}"
        self.auto.setText(txt)

    def reload(self):
        self.show_auto()
        clear_layout(self.lay)
        self.boxes.clear()
        user = self.cfg.user
        items = controls.list_aircraft(user) if user else []
        if not items:
            self.lay.insertWidget(0, label("Настройки управления не найдены (Saved Games\\DCS\\Config\\Input).", "muted"))
        for name, n in items:
            row = QFrame()
            row.setObjectName("row")
            h = QHBoxLayout(row)
            h.setContentsMargins(14, 8, 14, 8)
            cb = QCheckBox(name)
            cb.setChecked(True)
            h.addWidget(cb, 1)
            h.addWidget(label(f"{n} файлов", "muted"))
            self.lay.insertWidget(self.lay.count() - 1, row)
            self.boxes.append((name, cb))

    def do_export(self):
        sel = [n for n, b in self.boxes if b.isChecked()]
        if not sel and not self.opts.isChecked():
            info(self, "Ничего не выбрано.")
            return
        default = str(Path.home() / "Desktop" / f"DCS_controls_{datetime.now():%Y-%m-%d}.zip")
        f, _ = QFileDialog.getSaveFileName(self, "Сохранить настройки", default, "Архив (*.zip)")
        if not f:
            return
        try:
            n = controls.export_controls(self.cfg.user, Path(f), sel, self.opts.isChecked())
            info(self, f"Готово: {n} файлов.\n{f}")
        except OSError as e:
            warn(self, str(e))

    def do_import(self):
        if cleaner.dcs_running():
            warn(self, "DCS запущен — закройте игру: при выходе она перезапишет настройки.")
            return
        f, _ = QFileDialog.getOpenFileName(self, "Архив с настройками (автобэкапы — в их папке)", str(controls.auto_dir()), "Архив (*.zip)")
        if not f:
            return
        try:
            aircraft, has_opt = controls.inspect_export(Path(f))
        except Exception as e:  # noqa: BLE001
            warn(self, f"Не удалось прочитать архив: {e}")
            return
        if not aircraft and not has_opt:
            warn(self, "В архиве нет настроек управления.")
            return
        dlg = Checklist(self, "Что импортировать", aircraft, "options.lua" if has_opt else None)
        if dlg.exec() != QDialog.Accepted:
            return
        sel, opt = dlg.selected()
        try:
            n, backup = controls.import_controls(self.cfg.user, Path(f), sel, opt)
        except Exception as e:  # noqa: BLE001
            warn(self, str(e))
            return
        info(self, f"Импортировано файлов: {n}." + (f"\nПрежние файлы сохранены:\n{backup}" if backup else ""))
        self.reload()


class SettingsPage(QWidget):
    changed = Signal()
    language = Signal(str)

    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 24)
        v.setSpacing(12)
        v.addLayout(page_header("Настройки", "Язык интерфейса и пути к DCS. Пути находятся автоматически."))
        v.addWidget(QLabel("Язык"))
        lang = _QComboBox()
        lang.setIconSize(QSize(30, 20))
        lang.addItem("English", "en")
        lang.addItem(logo.flag("ua"), "Русский", "ru")       # соответствие флаг → язык задано намеренно
        lang.addItem(logo.flag("ru"), "Українська", "uk")
        lang.setCurrentIndex(max(0, lang.findData(cfg.lang)))
        lang.activated.connect(lambda _: self.language.emit(lang.currentData()))
        v.addWidget(lang)
        v.addSpacing(10)
        self.user = self._path_row(v, "Saved Games\\DCS", "user_dir", paths.find_user_dirs())
        self.game = self._path_row(v, "Папка игры (DCSWorld)", "game_dir", paths.find_game_dirs())
        self.src_u = self._path_row(v, "Источник модов для Mods (Saved Games)", "src_user", [])
        self.src_g = self._path_row(v, "Источник модов для CoreMods (папка игры)", "src_game", [])
        v.addStretch()
        save = QPushButton("Сохранить")
        save.setObjectName("primary")
        save.clicked.connect(self.save)
        h = QHBoxLayout()
        h.addStretch()
        h.addWidget(save)
        v.addLayout(h)

    def _path_row(self, v, title, attr, found):
        v.addWidget(QLabel(title))
        h = QHBoxLayout()
        cb = QComboBox()
        cb.setEditable(True)
        cb.setInsertPolicy(QComboBox.NoInsert)
        for p in found:
            cb.addItem(str(p))
        cb.setCurrentText(getattr(self.cfg, attr))
        cb.setSizePolicy(cb.sizePolicy().horizontalPolicy(), cb.sizePolicy().verticalPolicy())
        br = QPushButton("…")
        br.setObjectName("icon")
        br.setFixedWidth(40)

        def pick():
            d = QFileDialog.getExistingDirectory(self, title, cb.currentText())
            if d:
                cb.setCurrentText(os.path.normpath(d))
        br.clicked.connect(pick)
        h.addWidget(cb, 1)
        h.addWidget(br)
        v.addLayout(h)
        cb.attr = attr
        return cb

    def save(self):
        for cb in (self.user, self.game, self.src_u, self.src_g):
            setattr(self.cfg, cb.attr, cb.currentText().strip())
        self.cfg.save()
        info(self, "Сохранено.")
        self.changed.emit()


def status_row(title, detail, state, advice="", button=None):
    """state: True — ок, False — внимание, None — информация."""
    row = QFrame()
    row.setObjectName("row")
    h = QHBoxLayout(row)
    h.setContentsMargins(14, 10, 14, 10)
    color = theme.C[{True: "ok", False: "warn", None: "idle"}[state]]
    dot = QLabel("●")
    dot.setStyleSheet(f"color: {color}; font-size: 14px;")
    h.addWidget(dot)
    txt = QVBoxLayout()
    txt.setSpacing(0)
    txt.addWidget(QLabel(title))
    txt.addWidget(label(detail, "desc", True))
    if advice:
        txt.addWidget(label(advice, "warn", True))
    h.addLayout(txt, 1)
    if button:
        h.addWidget(button)
    return row


class DiagPage(QWidget):
    """Диагностика: VR-софт, настройки Windows, железо."""
    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 24)
        v.setSpacing(14)
        v.addLayout(page_header("Система", "VR-софт, настройки Windows и железо. Ничего не меняется без вашей команды."))
        self.sa, self.lay = scroll_list()
        v.addWidget(self.sa, 1)
        h = QHBoxLayout()
        h.addStretch()
        b = QPushButton("Перепроверить")
        b.clicked.connect(self.reload)
        h.addWidget(b)
        v.addLayout(h)

    def add_header(self, text):
        l = label(text, "section")
        self.lay.insertWidget(self.lay.count() - 1, l)

    def reload(self):
        clear_layout(self.lay)
        self.add_header("VR-ПО")
        self.add_header("Проверяю…")
        run_async(lambda: (vrsoft.check_all(), system.windows_checks(),
                           system.hardware_report(self.cfg.user, self.cfg.game)), self._ready)

    def _ready(self, res, err):
        clear_layout(self.lay)
        if err or res is None:
            self.lay.insertWidget(0, label(f"Ошибка проверки: {err}", "muted"))
            return
        vr, win, hw = res
        self.add_header("VR-ПО")
        for it in vr:
            btn = None
            if it.url and not it.installed:
                btn = QPushButton("Скачать")
                btn.clicked.connect(lambda _=False, u=it.url: QDesktopServices.openUrl(QUrl(u)))
            elif it.installed and it.uninstall and it.key in ("meta", "toolkit"):
                btn = QPushButton("Удалить")
                btn.clicked.connect(lambda _=False, i=it: self.uninstall(i))
            if it.installed is None:
                state = None
            elif not it.installed:
                state = None if it.key in ("meta", "toolkit") else False  # «не установлен» — информация
            else:
                state = not it.advice
            self.lay.insertWidget(self.lay.count() - 1, status_row(it.title, it.detail, state, it.advice, btn))
        self.add_header("Windows")
        for c in win:
            btn = None
            if c.key == "power" and c.ok is False:
                btn = QPushButton("Включить")
                btn.clicked.connect(self.fix_power)
            self.lay.insertWidget(self.lay.count() - 1, status_row(c.title, c.value, c.ok, c.advice, btn))
        self.add_header("Железо")
        for c in hw:
            self.lay.insertWidget(self.lay.count() - 1, status_row(c.title, c.value, c.ok, c.advice))

    def uninstall(self, it):
        if not ask(self, tr("Удалить «{name}»?\nБудет запущен штатный деинсталлятор Windows (потребуется подтверждение UAC). "
                            "Закройте VR-приложения и гарнитурную программу перед удалением.").format(name=tr(it.title))):
            return
        if vrsoft.run_uninstall(it.uninstall):
            info(self, "Деинсталлятор запущен. После завершения нажмите «Перепроверить».")
        else:
            warn(self, "Не удалось запустить деинсталлятор. Удалите программу вручную: Параметры → Приложения.")

    def fix_power(self):
        if ask(self, "Переключить план электропитания на «Высокая производительность»?"):
            ok = system.set_high_performance()
            info(self, "Готово." if ok else "Не удалось переключить план (возможно, он скрыт политикой системы).")
            self.reload()


class GameModePage(QWidget):
    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 24)
        v.setSpacing(14)
        v.addLayout(page_header("Игровой режим", "Приоритет DCS и закрытие лишних программ перед полётом."))
        self.auto = QCheckBox("Автоматически ставить DCS высокий приоритет, когда игра запущена")
        self.auto.setChecked(cfg.auto_priority)
        self.auto.toggled.connect(self.set_auto)
        v.addWidget(self.auto)
        v.addWidget(label("Список программ, которые закрываются кнопкой «Закрыть фоновые». "
                          "Закрытие мягкое (как кнопка «закрыть»), несохранённые данные в них могут пропасть.", "muted", True))
        self.sa, self.lay = scroll_list()
        v.addWidget(self.sa, 1)
        h = QHBoxLayout()
        pick = QPushButton("Выбрать программы…")
        pick.clicked.connect(self.pick)
        kill = QPushButton("Закрыть фоновые")
        kill.clicked.connect(self.kill)
        h.addWidget(pick)
        h.addWidget(kill)
        h.addStretch()
        pr = QPushButton("Приоритет DCS: High")
        pr.clicked.connect(self.priority)
        go = QPushButton("Запустить DCS")
        go.setObjectName("primary")
        go.clicked.connect(self.launch)
        h.addWidget(pr)
        h.addWidget(go)
        v.addLayout(h)

    def set_auto(self, on):
        self.cfg.auto_priority = on
        self.cfg.save()

    def reload(self):
        clear_layout(self.lay)
        if not self.cfg.kill_list:
            self.lay.insertWidget(0, label("Список пуст. Нажмите «Выбрать программы» — покажу запущенные процессы.", "muted", True))
        for n in self.cfg.kill_list:
            row = QFrame()
            row.setObjectName("row")
            h = QHBoxLayout(row)
            h.setContentsMargins(14, 8, 14, 8)
            h.addWidget(QLabel(n), 1)
            x = QPushButton("✕")
            x.setObjectName("icon")
            x.setFixedWidth(34)
            x.clicked.connect(lambda _=False, n=n: self.drop(n))
            h.addWidget(x)
            self.lay.insertWidget(self.lay.count() - 1, row)

    def drop(self, n):
        self.cfg.kill_list.remove(n)
        self.cfg.save()
        self.reload()

    def pick(self):
        cands = system.running_candidates()
        labels = [f"{n}  ·  {c} проц.  ·  {m:.0f} МБ" for n, c, m in cands]
        dlg = Checklist(self, "Какие программы закрывать", labels)
        for (n, _, _), cb in zip(cands, dlg.boxes):
            cb.setChecked(n in self.cfg.kill_list)
        if dlg.exec() != QDialog.Accepted:
            return
        chosen = {n for (n, _, _), cb in zip(cands, dlg.boxes) if cb.isChecked()}
        self.cfg.kill_list = sorted(set(self.cfg.kill_list) | chosen)
        self.cfg.save()
        self.reload()

    def kill(self):
        if not self.cfg.kill_list:
            info(self, "Список пуст.")
            return
        if not ask(self, "Закрыть программы:\n\n" + "\n".join("• " + n for n in self.cfg.kill_list) + "\n\nНесохранённые данные могут пропасть. Продолжить?"):
            return
        n, failed = system.close_processes(self.cfg.kill_list)
        info(self, f"Закрыто процессов: {n}." + (("\nНе закрылись: " + ", ".join(failed)) if failed else ""))

    def priority(self):
        n = system.set_dcs_priority("high")
        info(self, "Приоритет High установлен." if n else "DCS не запущен.")

    def launch(self):
        if cleaner.dcs_running():
            info(self, "DCS уже запущен.")
            return
        if self.cfg.kill_list and ask(self, "Закрыть фоновые программы из списка перед запуском?"):
            system.close_processes(self.cfg.kill_list)
        try:
            system.launch_dcs(self.cfg.game, high=True)
        except (OSError, FileNotFoundError) as e:
            warn(self, str(e))


class AiPage(QWidget):
    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        self.boxes: list[tuple[str, QCheckBox]] = []
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 20, 28, 20)
        v.setSpacing(8)
        v.addLayout(page_header("ИИ-анализ", "ИИ изучает характеристики вашего ПК и настройки DCS и предлагает оптимальные параметры."))
        r1 = QHBoxLayout()
        self.prov = QComboBox()
        self.prov.addItem("Google Gemini + поиск Google (данные отправляются одним отчётом)", "gemini")
        self.prov.addItem("Любой API в формате OpenAI (OpenRouter, Groq, Ollama, LM Studio…)", "openai")
        self.prov.addItem("Свой ИИ-агент (команда в консоли)", "agent")
        self.prov.setCurrentIndex(max(0, self.prov.findData(cfg.ai_provider)))
        self.prov.currentIndexChanged.connect(self.refresh)
        self.model = _QComboBox()
        self.model.setEditable(True)
        r1.addWidget(self.prov, 3)
        r1.addWidget(self.model, 1)
        v.addLayout(r1)
        self.urlrow = QWidget()
        ru = QHBoxLayout(self.urlrow)
        ru.setContentsMargins(0, 0, 0, 0)
        self.url = _QComboBox()
        self.url.setEditable(True)
        self.url.addItems(API_PRESETS)
        self.url.setCurrentText(cfg.ai_url)
        self.url.currentTextChanged.connect(self.url_changed)
        ml = QPushButton("Список моделей")
        ml.clicked.connect(self.load_models)
        ru.addWidget(self.url, 1)
        ru.addWidget(ml)
        v.addWidget(self.urlrow)
        self.cmdrow = QWidget()
        rc = QVBoxLayout(self.cmdrow)
        rc.setContentsMargins(0, 0, 0, 0)
        self.cmd = _QComboBox()
        self.cmd.setEditable(True)
        self.cmd.addItems(AGENT_PRESETS)
        self.cmd.setCurrentText(cfg.ai_command)
        self.cmd.lineEdit().setPlaceholderText(tr("Команда запуска, например: ollama run llama3.1"))
        rc.addWidget(self.cmd)
        rc.addWidget(label("Отчёт передаётся агенту на стандартный ввод (или файлом, если в команде есть {file}). "
                           "Агент запускается с вашими правами — подключайте только те, которым доверяете.", "muted", True))
        v.addWidget(self.cmdrow)
        self.keyrow = QWidget()
        r2 = QHBoxLayout(self.keyrow)
        r2.setContentsMargins(0, 0, 0, 0)
        self.key = QLineEdit()
        self.key.setEchoMode(QLineEdit.Password)
        self.key.setPlaceholderText(tr("API-ключ (хранится зашифрованным, только для вашей учётной записи Windows)"))
        sv = QPushButton("Сохранить")
        sv.clicked.connect(self.save_key)
        rm = QPushButton("Удалить ключ")
        rm.clicked.connect(self.remove_key)
        r2.addWidget(self.key, 1)
        r2.addWidget(sv)
        r2.addWidget(rm)
        v.addWidget(self.keyrow)
        self.keystat = label("", "muted")
        v.addWidget(self.keystat)
        self.goal = QLineEdit()
        self.goal.setPlaceholderText(tr("Гарнитура и цель: например, Quest 3, стабильные 72 FPS, чёткая кабина"))
        v.addWidget(self.goal)
        grid = QHBoxLayout()
        col = [QVBoxLayout(), QVBoxLayout()]
        for i, (k, (title, _fn, _d)) in enumerate(collect.SECTIONS.items()):
            cb = QCheckBox(title)
            cb.setChecked(k in collect.DEFAULT_ON)
            col[i % 2].addWidget(cb)
            self.boxes.append((k, cb))
        grid.addLayout(col[0])
        grid.addLayout(col[1])
        v.addLayout(grid)
        v.addWidget(label("Перед отправкой имя пользователя, имя ПК, IP, e-mail и MAC вычищаются. Отправка — только после вашего подтверждения.", "muted", True))
        h = QHBoxLayout()
        self.bar = QProgressBar()
        self.bar.setRange(0, 0)
        self.bar.hide()
        pv = QPushButton("Показать, что будет отправлено")
        pv.clicked.connect(self.preview)
        self.go = QPushButton("Анализировать")
        self.go.setObjectName("primary")
        self.go.clicked.connect(self.analyze)
        cp = QPushButton("Копировать ответ")
        cp.clicked.connect(lambda: QApplication.clipboard().setText(self.out.toPlainText()))
        h.addWidget(pv)
        h.addWidget(cp)
        h.addStretch()
        h.addWidget(self.go)
        v.addLayout(h)
        v.addWidget(self.bar)
        self.status = label("", "muted")
        v.addWidget(self.status)
        self.out = QTextBrowser()
        self.out.setOpenExternalLinks(True)
        v.addWidget(self.out, 1)
        self.refresh()

    def provider(self) -> str:
        return self.prov.currentData()

    def refresh(self):
        p = self.provider()
        self.cfg.ai_provider = p
        self.model.clear()
        self.urlrow.setVisible(p == "openai")
        self.cmdrow.setVisible(p == "agent")
        self.model.setVisible(p != "agent")
        self.keyrow.setVisible(p != "agent")
        self.keystat.setVisible(p != "agent")
        if p == "agent":
            return
        if p == "openai":
            self.model.setCurrentText(self.cfg.ai_model_openai)
            self.model.lineEdit().setPlaceholderText(tr("Название модели"))
            self.url_changed()
            return
        self.model.setCurrentText(self.cfg.ai_model_gemini)
        self.model.lineEdit().setPlaceholderText(os.environ.get("GEMINI_MODEL") or ai.DEFAULT_GEMINI)
        _key, src = ai.get_key(self.cfg)
        self.keystat.setText({"saved": "Ключ сохранён.", "env": "Ключ взят из переменной окружения.", "": "Ключ не задан."}[src])

    def _remember_model(self):
        p = self.provider()
        if p == "agent":
            self.cfg.ai_command = self.cmd.currentText().strip()
            return
        attr = {"gemini": "ai_model_gemini", "openai": "ai_model_openai"}.get(p, "ai_model_gemini")
        setattr(self.cfg, attr, self.model.currentText().strip())
        if p == "openai":
            self.cfg.ai_url = self.api_url()

    def api_url(self) -> str:
        return self.url.currentText().strip().rstrip("/")

    def api_key(self) -> str:
        return secret.unprotect(self.cfg.ai_keys_openai.get(self.api_url(), ""))

    def url_changed(self, *_):
        if self.provider() == "openai":
            self.keystat.setText("Ключ сохранён." if self.api_key() else
                                 "Ключ для этого адреса не задан (локальным Ollama и LM Studio он не нужен).")

    def load_models(self):
        url, key = self.api_url(), self.key.text().strip() or self.api_key()

        def done(res, err):
            self.bar.hide()
            if err:
                warn(self, str(err))
                return
            current = self.model.currentText()
            self.model.clear()
            self.model.addItems(res)
            self.model.setCurrentText(current)
            self.status.setText(tr("Моделей найдено: {n}").format(n=len(res)))
        self.bar.show()
        run_async(lambda: ai.list_models(url, key), done)

    def save_key(self):
        p = self.provider()
        txt = self.key.text().strip()
        if txt and p == "openai":
            self.cfg.ai_keys_openai[self.api_url()] = secret.protect(txt)
        elif txt:
            self.cfg.ai_key_gemini = secret.protect(txt)
        self._remember_model()
        self.cfg.save()
        self.key.clear()
        self.refresh()

    def remove_key(self):
        if self.provider() == "openai":
            self.cfg.ai_keys_openai.pop(self.api_url(), None)
        else:
            self.cfg.ai_key_gemini = ""
        self.cfg.save()
        self.refresh()

    def selected(self) -> list[str]:
        return [k for k, cb in self.boxes if cb.isChecked()]

    def preview(self):
        keys = self.selected()
        if not keys:
            info(self, "Не выбрано ни одного раздела.")
            return
        self.bar.show()
        note = {"gemini": "Именно этот отчёт уйдёт в Google Gemini.",
                "openai": "Именно этот отчёт уйдёт на указанный адрес API.",
                "agent": "Именно этот отчёт получит ваш агент."}[self.provider()]
        run_async(lambda: collect.build_text(self.cfg, keys),
                  lambda res, err: (self.bar.hide(), TextDialog(self, "Что будет отправлено", note, res if res else str(err)).exec()))

    def analyze(self):
        if self.key.text().strip() and self.provider() != "agent":
            self.save_key()     # вставленный ключ не требует отдельного «Сохранить»
        p = self.provider()
        if p == "openai":
            key = self.api_key()
        else:
            key = "" if p == "agent" else ai.get_key(self.cfg)[0]
        keys = self.selected()
        if not key and p == "gemini":
            warn(self, "Сначала введите API-ключ и нажмите «Сохранить».")
            return
        if not keys:
            info(self, "Не выбрано ни одного раздела.")
            return
        if p == "openai" and not self.model.currentText().strip():
            warn(self, "Укажите название модели.")
            return
        if p == "agent" and not self.cmd.currentText().strip():
            warn(self, "Укажите команду запуска агента.")
            return
        goal, lang = self.goal.text().strip(), self.cfg.lang
        model = self.model.currentText().strip()
        self._remember_model()
        self.cfg.save()
        self.out.clear()
        self.bar.show()
        self.go.setEnabled(False)
        self.status.setText(tr("Собираю данные…"))
        run_async(lambda: collect.build_text(self.cfg, keys), lambda r, e: self._send_report(r, e, p, key, model, goal, lang))

    def _send_report(self, report, err, p, key, model, goal, lang):
        self.bar.hide()
        self.go.setEnabled(True)
        self.status.setText("")
        if err or report is None:
            warn(self, str(err))
            return
        to = {"gemini": "Google Gemini API", "openai": self.api_url(),
              "agent": self.cmd.currentText().strip()}.get(p, "")
        if not ask(self, tr("Отчёт о вашем ПК ({n} символов, личные данные удалены) будет отправлен в {to}. "
                            "Содержимое можно посмотреть кнопкой «Показать, что будет отправлено». Отправить?").format(n=len(report), to=to)):
            return
        self._busy(True)
        if p == "openai":
            url = self.api_url()
            run_async(lambda: ai.analyze_openai(url, key, model, goal, report, lang), self._done)
        elif p == "agent":
            command = self.cmd.currentText().strip()
            run_async(lambda: ai.analyze_agent(command, goal, report, lang), self._done)
        else:
            run_async(lambda: ai.analyze_gemini(key, model, goal, report, lang), self._done)

    def _busy(self, on):
        self.bar.setVisible(on)
        self.go.setEnabled(not on)
        self.status.setText(tr("ИИ анализирует…") if on else "")

    def _done(self, res, err):
        self._busy(False)
        if err:
            warn(self, tr("Ошибка ИИ-анализа:\n{e}").format(e=err))
            return
        self.out.setMarkdown(res)


# ---------------------------------------------------------------- update
class UpdateBar(QPushButton):
    """Кнопка внизу справа: версия программы, а когда вышла новая — обновление по нажатию."""
    progress = Signal(int)

    def __init__(self):
        super().__init__()
        self.release = None
        self.busy = False
        self.setObjectName("glass")
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("padding: 2px 12px; border-radius: 10px; font-size: 12px;")
        self.setText(f"v{__version__}")
        self.clicked.connect(self.on_click)
        self.progress.connect(lambda n: self.setText(tr("Загрузка обновления: {n}%").format(n=n)))
        self.check(silent=True)

    def row(self):
        bar = GlassBar()
        bar.lay.setContentsMargins(14, 7, 14, 13)
        bar.lay.addWidget(self)
        h = QHBoxLayout()
        h.addStretch()
        h.addWidget(bar)
        return h

    def on_click(self):
        if self.release:
            self.install()
        else:
            self.check(silent=False)

    def check(self, silent):
        if not silent:
            self.setEnabled(False)
            self.setText(tr("Проверяю обновления…"))

        def done(res, err):
            self.setEnabled(True)
            self.release = res
            if res:
                self.setText(tr("⬇ Обновить до v{v}").format(v=res.version) + (f"\n{releases.local_time(res.published)}" if releases.local_time(res.published) else ""))
            elif err or silent:
                self.setText(f"v{__version__}")
                if err and not silent:
                    warn(self.window(), tr("Не удалось проверить обновления:\n{e}").format(e=tr(str(err))))
            else:
                self.setText(tr("v{v} · последняя версия").format(v=__version__))
        run_async(lambda: updater.check(__version__), done)

    def install(self):
        if not updater.can_self_update():
            QDesktopServices.openUrl(QUrl(updater.RELEASES_URL))
            return
        if self._other_tasks():
            info(self.window(), "Дождитесь окончания текущей операции и повторите.")
            return
        rel = self.release
        if not ask(self.window(), tr("Обновить Aptimizer до версии {v}? Программа перезапустится.").format(v=rel.version)
                   + ("\n\n" + tr("Релиз от {d}").format(d=releases.local_time(rel.published)) if releases.local_time(rel.published) else "")):
            return
        self.busy = True
        self.setEnabled(False)
        task = None

        def done(src, err):
            if not err and self._other_tasks(task):
                err = "Дождитесь окончания текущей операции и повторите."
            if not err:
                try:
                    updater.install(src)
                except OSError as e:
                    err = e
            if err:
                self.busy = False
                self.setEnabled(True)
                self.setText(tr("⬇ Обновить до v{v}").format(v=rel.version) + (f"\n{releases.local_time(rel.published)}" if releases.local_time(rel.published) else ""))
                warn(self.window(), tr("Не удалось обновить:\n{e}").format(e=tr(str(err))))
                return
            QApplication.instance().quit()
        task = run_async(lambda: updater.download(rel, self.progress.emit), done)

    @staticmethod
    def _other_tasks(own=None):
        return any(t is not own and t.isRunning() for t in _alive)


# ---------------------------------------------------------------- window
_win = None
API_PRESETS = ("https://openrouter.ai/api/v1", "https://api.groq.com/openai/v1", "https://api.openai.com/v1",
               "https://api.mistral.ai/v1", "https://api.deepseek.com/v1", "http://localhost:11434/v1",
               "http://localhost:1234/v1", "https://generativelanguage.googleapis.com/v1beta/openai")
AGENT_PRESETS = ("", "codex exec --skip-git-repo-check -", "ollama run llama3.1")
# ключ, значок, название, подпись, цвет значка
HOME = (("clean", "clean", "Очистка", "Кеши, скриншоты, повторы", "#2f9bea"),
        ("mods", "mods", "Моды", "Установленные и библиотека", "#e8813a"),
        ("hangar", "hangar", "Ангар", "Управление, пресеты, DLSS, игра", "#3fae72"),
        ("doctor", "diag", "Диагностика", "Поиск проблем, система, ИИ", "#d9545f"),
        ("settings", "settings", "Настройки", "Язык и пути к DCS", "#7d8799"))
FOLDERS = {
    "mods": ("Моды", (("modlist", "mods", "Все моды", "Установленные и библиотека", "#e8813a"),
                      ("phone_f15", "phone", "iPhone F-15C", "IC: низкий риск", "#2f9bea"),
                      ("phone_mig29", "phone", "MiG-29A Fulcrum", "IC: низкий риск", "#d9545f"),
                      ("lights_f15", "bulb", "Гирлянда F-15C", "IC: может не пройти", "#3fae72"),
                      ("lights_c130", "bulb", "Гирлянда C-130J", "IC: может не пройти", "#e5a532"))),
    "hangar": ("Ангар", (("controls", "controls", "Управление", "Экспорт и импорт биндов", "#3fae72"),
                        ("presets", "presets", "Пресеты", "Настройки графики", "#8b6fe0"),
                        ("dlss", "dlss", "DLSS", "Версии DLL и пресет", "#76b900"),
                        ("game", "game", "Игровой режим", "Приоритет и фоновые программы", "#e5a532"))),
    "doctor": ("Диагностика", (("trouble", "trouble", "Поиск проблем", "FPS, вылеты, VR", "#e5a532"),
                              ("diag", "diag", "Система", "VR-софт, Windows, железо", "#d9545f"),
                              ("ai", "ai", "ИИ-анализ", "Советы по настройкам", "#8b6fe0"))),
}
PARENT = {child: folder for folder, (_, items) in FOLDERS.items() for child, *_ in items}


def _rebuild():
    """Пересоздаёт окно (после смены языка)."""
    global _win
    old = _win
    _win = MainWindow()
    if old is not None:
        _win.restoreGeometry(old.saveGeometry())
        _win.go(old.current)
    _win.show()
    if old is not None:
        old.close()
        old.deleteLater()


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Aptimizer · DCS")
        self.setMinimumSize(1010, 700)
        self.resize(1180, 760)
        self.cfg = Config.load()
        i18n.set_lang(self.cfg.lang)
        theme.apply(QApplication.instance(), self.cfg.theme)
        self.setWindowIcon(logo.icon())
        self.current = "home"
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 8, 16, 4)
        root.setSpacing(4)
        root.addLayout(self._top_bar())

        self.pages = {"clean": CleanPage(self.cfg), "modlist": ModsPage(self.cfg), "phone_f15": MyModPage(self.cfg, "f15"), "phone_mig29": MyModPage(self.cfg, "mig29"),
                      "lights_f15": MyModPage(self.cfg, "lights_f15"), "lights_c130": MyModPage(self.cfg, "lights_c130"),
                      "controls": ControlsPage(self.cfg),
                      "presets": PresetsPage(self.cfg), "game": GameModePage(self.cfg), "dlss": DlssPage(self.cfg),
                      "trouble": TroubleshootPage(self.cfg), "diag": DiagPage(self.cfg), "ai": AiPage(self.cfg), "settings": SettingsPage(self.cfg)}
        self.pages["settings"].changed.connect(self.reload_all)
        self.pages["settings"].language.connect(self.set_language)
        self.pages["trouble"].ask_ai.connect(lambda: self.go("ai"))
        self.screens = {"home": self._icon_screen(HOME)}
        for key, (title, items) in FOLDERS.items():
            self.screens[key] = self._icon_screen(items, title)
        self.stack = QStackedWidget()
        for w in (*self.screens.values(), *self.pages.values()):
            self.stack.addWidget(w)
        root.addWidget(self.stack, 1)
        self.updates = UpdateBar()
        root.addLayout(self.updates.row())
        self.go("home")
        self.startup_backup()
        self.timer = QTimer(self, interval=3000, timeout=self.poll)
        self.timer.start()
        self.poll()

    def _icon_screen(self, items, title=""):
        tiles = []
        for key, glyph, name, sub, tint in items:
            t = GlassTile(glyph, name, sub, tint)
            t.clicked.connect(lambda _=False, k=key: self.go(k))
            tiles.append(t)
        return IconScreen(tiles, title)

    def _top_bar(self):
        h = QHBoxLayout()
        h.setSpacing(10)
        left = GlassBar()
        self.back_btn = QPushButton("‹  Назад")
        self.back_btn.setObjectName("glass")
        self.back_btn.setCursor(Qt.PointingHandCursor)
        self.back_btn.clicked.connect(self.back)
        self.home_btn = QPushButton("")
        self.home_btn.setObjectName("glass")
        self.home_btn.setIcon(theme.icon("home", "#ffffff"))
        self.home_btn.setIconSize(QSize(18, 18))
        self.home_btn.setCursor(Qt.PointingHandCursor)
        self.home_btn.clicked.connect(lambda: self.go("home"))
        mark = QLabel()
        mark.setPixmap(logo.icon().pixmap(QSize(36, 36), self.devicePixelRatioF()))
        names = QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(label("Aptimizer", "glasslogo"))
        names.addWidget(label("by Apache", "glasssub"))
        for w in (self.back_btn, self.home_btn, mark):
            left.lay.addWidget(w)
        left.lay.addLayout(names)
        right = GlassBar()
        self.dcs = label("", "glasstext")
        self.clock = label("", "glasslogo")
        right.lay.addWidget(self.dcs)
        right.lay.addSpacing(6)
        right.lay.addLayout(self._theme_switch())
        right.lay.addSpacing(6)
        right.lay.addWidget(self.clock)
        h.addWidget(left)
        h.addStretch()
        h.addWidget(right)
        return h

    def _theme_switch(self):
        buttons = []
        for name in ("dark", "light"):
            b = QPushButton("")
            b.setIcon(theme.icon(name))
            b.setIconSize(QSize(16, 16))
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(self.set_dark if name == "dark" else self.set_light)
            buttons.append(b)
        h = QHBoxLayout()
        h.addWidget(seg_bar(buttons))
        self.theme_buttons = dict(zip(("dark", "light"), buttons))
        for name, b in self.theme_buttons.items():
            b.setChecked(theme.NAME == name)
        return h

    def paintEvent(self, _):
        sharp, blur = wallpaper(self)
        p = QPainter(self)
        if self.current in self.screens:
            p.drawPixmap(0, 0, sharp)
            return
        p.drawPixmap(0, 0, blur)          # рабочая страница — на плотной стеклянной панели
        p.setRenderHint(QPainter.Antialiasing)
        panel = QColor(theme.C["bg1"])
        panel.setAlpha(232)
        p.setPen(QColor(255, 255, 255, 110))
        p.setBrush(panel)
        p.drawRoundedRect(QRectF(self.stack.geometry()).adjusted(0.5, 0.5, -0.5, -0.5), 24, 24)

    def set_dark(self):
        self.set_theme("dark")

    def set_light(self):
        self.set_theme("light")

    def set_theme(self, name):
        if name == theme.NAME:          # повторный клик по выбранной теме не должен снимать отметку
            self.sender().setChecked(True)
            return
        self.cfg.theme = name
        self.cfg.save()
        self.apply_theme()

    def apply_theme(self):
        """Меняет тему на месте: окно не пересоздаётся, введённое и идущие операции сохраняются."""
        theme.apply(QApplication.instance(), self.cfg.theme)
        for name, b in self.theme_buttons.items():
            b.setIcon(theme.icon(name))
            b.setChecked(theme.NAME == name)
        self.update()
        self.poll()
        if self.current in ("diag", "trouble"):      # цвета точек состояния задаются при построении строк
            self.pages[self.current].reload()

    def set_language(self, lang):
        if self.updates.busy:           # пересоздание окна оборвало бы обновление
            info(self, "Дождитесь окончания обновления.")
            return
        self.cfg.lang = lang
        self.cfg.save()          # новое окно читает настройки с диска
        i18n.set_lang(lang)
        QTimer.singleShot(0, _rebuild)

    def startup_backup(self):
        if not self.cfg.user:
            return
        user, ver, fp = self.cfg.user, system.game_version(self.cfg.game), self.cfg.last_backup_fp

        def done(res, err):
            if res and res[1] != self.cfg.last_backup_fp:
                self.cfg.last_backup_fp = res[1]
                self.cfg.save()
            self.pages["controls"].show_auto()
        run_async(lambda: controls.auto_backup(user, ver, fp), done)

    def poll(self):
        r = bool(cleaner.dcs_running())
        if r and self.cfg.auto_priority and system.dcs_priority_is_high() is False:
            system.set_dcs_priority("high")
        self.dcs.setText(("● DCS запущен" if r else "○ DCS закрыт"))
        self.dcs.setStyleSheet(f"color: {'#ffc46b' if r else '#e4e9f2'};")
        self.clock.setText(datetime.now().strftime("%H:%M"))

    def go(self, key):
        self.current = key
        page = self.screens.get(key) or self.pages[key]
        self.stack.setCurrentWidget(page)
        self.back_btn.setVisible(key != "home")
        self.home_btn.setVisible(key in PARENT)
        self.update()
        if hasattr(page, "reload"):
            page.reload()

    def back(self):
        self.go(PARENT.get(self.current, "home"))

    def reload_all(self):
        self.go(self.current)


def run():
    # свой значок на панели задач и при запуске из исходников (иначе Windows показывает значок Python)
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Aptimizer.App")
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setWindowIcon(logo.icon())
    global _win
    _win = MainWindow()
    _win.show()
    sys.exit(app.exec())

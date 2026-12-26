"""Вкладка «Моды»: что установлено (с размерами) и библиотека с включением/выключением."""
from __future__ import annotations

from .core import installed
from .core.cleaner import human
from .core.modmanager import TARGETS, ModError, ModManager
from .ui_common import *  # noqa: F403

GITHUB_URL = "https://github.com/mercooler666"
FORUM_FILES_URL = "https://files.digitalcombatsimulator.com/en/files/myfiles/"
# мои моды по имени папки: пометка о проверке целостности (IC)
IC_MARKS = {"iPhone_Duo_Fold_DCS": "IC: низкий риск", "F15CLights": "IC: может не пройти", "C130JLights": "IC: может не пройти"}


class InstalledView(QWidget):
    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        self.mods: list[installed.Installed] = []
        self.sizes: dict[str, tuple[int, int]] = {}
        self.gen = 0
        self.picked: set[str] = set()
        self.pickable: list[installed.Installed] = []     # показанные строки, которые можно выключить
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(10)
        h = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Поиск по названию"))
        self.search.textChanged.connect(self.render)
        self.sort = QComboBox()
        self.sort.addItem("Сначала большие", "size")
        self.sort.addItem("По имени", "name")
        self.sort.currentIndexChanged.connect(self.render)
        self.stock = QCheckBox("Штатные модули DCS")
        self.stock.toggled.connect(self.measure)
        again = QPushButton("Обновить")
        again.clicked.connect(self.reload)
        h.addWidget(self.search, 1)
        h.addWidget(self.sort)
        h.addWidget(self.stock)
        h.addWidget(again)
        v.addLayout(h)
        pick = QHBoxLayout()
        self.all = QCheckBox("Выбрать все")
        self.all.clicked.connect(self.pick_all)
        self.off_btn = QPushButton()
        self.off_btn.clicked.connect(lambda: self.turn_off([m for m in self.pickable if m.key in self.picked]))
        pick.addSpacing(14)
        pick.addWidget(self.all)
        pick.addStretch()
        pick.addWidget(self.off_btn)
        v.addLayout(pick)
        self.sa, self.lay = scroll_list()
        v.addWidget(self.sa, 1)
        self.bar = QProgressBar()
        self.bar.setRange(0, 0)
        self.bar.hide()
        v.addWidget(self.bar)
        self.status = label("", "muted", True)
        v.addWidget(self.status)

    def pick_all(self, on: bool):
        self.picked = {m.key for m in self.pickable} if on else set()
        self.render()

    def pick(self, key: str, on: bool):
        (self.picked.add if on else self.picked.discard)(key)
        self._sync_pick()

    def _sync_pick(self):
        n = sum(m.key in self.picked for m in self.pickable)
        self.all.setChecked(bool(n) and n == len(self.pickable))
        self.all.setEnabled(bool(self.pickable))
        self.off_btn.setText(f"Выключить выбранные ({n})")
        self.off_btn.setEnabled(n > 0)

    def reload(self):
        self.picked = set()
        self.sizes = {}
        self.mods = installed.scan(self.cfg)
        extra = installed.from_library(self.cfg, self.mods)
        self.mods += extra
        self.sizes = {m.key: (m.size, m.files) for m in extra}
        self.measure()

    def _visible(self) -> list[installed.Installed]:
        return [m for m in self.mods if self.stock.isChecked() or not m.stock]

    def measure(self):
        self.gen += 1
        gen = self.gen
        todo = [(m.key, m.path) for m in self._visible() if m.key not in self.sizes]
        self.bar.setVisible(bool(todo))
        self.render()
        if todo:
            def done(res, err):
                if res:
                    self.sizes.update(res)
                if gen == self.gen:
                    self.bar.hide()
                    self.render()
            run_async(lambda: {k: installed.measure(p) for k, p in todo}, done)

    def _managed(self) -> set[str]:
        """Папки, файлы которых положил менеджер модов Aptimizer."""
        res = set()
        mm = ModManager(self.cfg)
        for target in TARGETS:
            root = mm.root(target)
            if root:
                for item in mm.state[target]["files"].values():
                    parts = item["rel"].split("/")
                    if len(parts) > 3:
                        res.add(os.path.normcase(str(root.joinpath(*parts[:3]))))
        return res

    def render(self):
        clear_layout(self.lay)
        self.pickable = []
        managed = self._managed()
        text = self.search.text().strip().lower()
        shown = [m for m in self._visible() if text in m.name.lower()]
        total = 0
        for loc, title in installed.LOCATIONS.items():
            group = [m for m in shown if m.location == loc]
            if self.sort.currentData() == "size":
                group.sort(key=lambda m: -self.sizes.get(m.key, (0, 0))[0])
            else:
                group.sort(key=lambda m: m.name.lower())
            if loc == "library" and not group:
                continue
            size = sum(self.sizes.get(m.key, (0, 0))[0] for m in group)
            total += size
            head = label(f"{tr(title)} — {len(group)} · {tr(human(size))}", "section")
            self.lay.insertWidget(self.lay.count() - 1, head)
            if not group:
                empty = "Ничего не найдено по запросу." if text else (
                    "Папка не найдена — проверьте пути в Настройках." if loc not in installed.roots(self.cfg)
                    else "Сторонних модов здесь нет.")
                self.lay.insertWidget(self.lay.count() - 1, label(empty, "desc"))
            for m in group:
                self.lay.insertWidget(self.lay.count() - 1, self._row(m, managed))
        self.lay.insertWidget(self.lay.count() - 1, label(
            "Файлы, скопированные вручную внутрь штатного модуля DCS, отдельно определить нельзя.", "desc", True))
        self._sync_pick()
        busy = not self.bar.isHidden()
        self.status.setText("Считаю размеры…" if busy else f"Всего показано: {len(shown)} · {human(total)}")

    def _row(self, m: installed.Installed, managed: set[str]):
        row = QFrame()
        row.setObjectName("row")
        h = QHBoxLayout(row)
        h.setContentsMargins(14, 8, 14, 8)
        can_off = m.location in ("saved", "library") or os.path.normcase(str(m.path)) in managed
        box = QCheckBox()
        box.setChecked(can_off and m.key in self.picked)
        box.setEnabled(can_off)
        box.toggled.connect(lambda on, k=m.key: self.pick(k, on))
        h.addWidget(box)
        if can_off:
            self.pickable.append(m)
        txt = QVBoxLayout()
        txt.setSpacing(0)
        txt.addWidget(_QLabel(m.name))        # названия модов не переводим
        size = self.sizes.get(m.key)
        parts = [m.category or "—"]
        if size:
            parts.append(f"{size[1]} файлов")
        if m.stock:
            parts.append("штатный DCS")
        if os.path.normcase(str(m.path)) in managed:
            parts.append("включён через Aptimizer")
        if m.name in IC_MARKS:
            parts.append(IC_MARKS[m.name])
        txt.addWidget(label(" · ".join(parts), "desc"))
        h.addLayout(txt, 1)
        h.addWidget(label(human(size[0]) if size else "…", "muted"))
        op = QPushButton("Открыть")
        op.clicked.connect(lambda _=False, p=m.path: QDesktopServices.openUrl(QUrl.fromLocalFile(str(p))))
        h.addWidget(op)
        if can_off:
            off = QPushButton("Выключить")
            off.setToolTip("Убрать из игры в папку хранения; вернуть можно во вкладке «Библиотека модов».")
            off.clicked.connect(lambda _=False, m=m: self.turn_off([m]))
            h.addWidget(off)
        return row

    def turn_off(self, mods: list):
        if not mods:
            return
        if cleaner.dcs_running():
            warn(self, "DCS запущен — закройте игру, чтобы не повредить файлы.")
            return
        mm = ModManager(self.cfg)
        plan, skipped = [], []                      # решаем всё до первого изменения на диске
        for m in mods:
            if m.location == "library":
                owners, whole = {("game", m.name)}, True
            else:
                owners, whole = mm.owners(m.path)
            if owners and not whole:
                names = ", ".join(sorted(n for _, n in owners))
                skipped.append(f"{m.name}: " + tr(f"В этой папке есть файлы модов из библиотеки: {names}."))
            else:
                plan.append((m, owners))
        tail = tr("Сначала выключите их во вкладке «Библиотека модов».")
        if not plan:
            warn(self, "\n".join(skipped + [tail]))
            return
        if len(plan) == 1:
            question = (f"Выключить мод «{plan[0][0].name}»?\nОн будет убран из игры и сохранён в папке хранения. "
                        "Файлы мода вне этой папки (ливреи, скрипты) останутся на месте.")
        else:
            question = (f"Выключить выбранные моды ({len(plan)})?\n" + ", ".join(m.name for m, _ in plan) +
                        "\nОни будут убраны из игры и сохранены в папке хранения. "
                        "Файлы модов вне их папок (ливреи, скрипты) останутся на месте.")
        if not ask(self, question):
            return

        def work():
            errors = []
            for m, owners in plan:
                try:
                    if owners:
                        for target, name in owners:
                            mm.disable(target, name)
                    else:
                        mm.stow(m.path)
                except (ModError, OSError) as e:
                    errors.append((m.name, str(e)))
            return errors

        def done(errors, err):
            self.setEnabled(True)
            self.reload()
            problems = skipped + [f"{name}: {tr(text)}" for name, text in errors or []]
            if err:
                problems.append(str(err))
            if problems:
                warn(self, "\n".join(problems + ([tail] if skipped else [])))
        self.setEnabled(False)
        run_async(work, done)


class ModRow(QFrame):
    def __init__(self, mod, on_toggle, on_delete, on_pick):
        super().__init__()
        self.setObjectName("row")
        h = QHBoxLayout(self)
        h.setContentsMargins(14, 10, 14, 10)
        self.mod = mod
        self.box = QCheckBox()
        self.box.toggled.connect(lambda _: on_pick())
        h.addWidget(self.box)
        txt = QVBoxLayout()
        txt.setSpacing(0)
        txt.addWidget(_QLabel(mod.name))
        mark = f" · {IC_MARKS[mod.name]}" if mod.name in IC_MARKS else ""
        txt.addWidget(label(f"{mod.files} файлов · {human(mod.size)}{mark}", "desc"))
        h.addLayout(txt, 1)
        self.del_btn = QPushButton("✕")
        self.del_btn.setObjectName("icon")
        self.del_btn.setFixedWidth(34)
        self.del_btn.setToolTip("Удалить из библиотеки")
        self.del_btn.setEnabled(not mod.enabled)
        self.del_btn.clicked.connect(lambda: on_delete(mod.name))
        self.sw = Switch()
        self.sw.setChecked(mod.enabled)
        self.sw.clicked.connect(lambda on: on_toggle(mod.name, on, self.sw))
        h.addWidget(self.del_btn)
        h.addWidget(self.sw)


class LibraryView(QWidget):
    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        self.mm = ModManager(cfg)
        self.target = "user"
        self.busy = False
        self.gen = 0
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(10)
        v.addWidget(label("Включение копирует файлы в игру и сохраняет оригиналы; выключение возвращает всё как было.",
                          "muted", True))
        h = QHBoxLayout()
        self.seg = {}
        for key, text in TARGETS.items():
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, k=key: self.set_target(k))
            self.seg[key] = b
        h.addWidget(seg_bar(self.seg.values()))
        h.addStretch()
        add = QPushButton("＋ Добавить мод")
        add.clicked.connect(self.add_mod)
        src = QPushButton("Источник…")
        src.clicked.connect(self.change_source)
        opn = QPushButton("Открыть папку")
        opn.clicked.connect(self.open_source)
        h.addWidget(add)
        h.addSpacing(8)
        h.addWidget(src)
        h.addWidget(opn)
        v.addLayout(h)
        self.rows: list[ModRow] = []
        pick = QHBoxLayout()
        self.all = QCheckBox("Выбрать все")
        self.all.clicked.connect(self.pick_all)
        self.on_btn = QPushButton()
        self.on_btn.clicked.connect(lambda: self.apply_picked(True))
        self.off_btn = QPushButton()
        self.off_btn.clicked.connect(lambda: self.apply_picked(False))
        pick.addSpacing(14)
        pick.addWidget(self.all)
        pick.addStretch()
        pick.addWidget(self.on_btn)
        pick.addWidget(self.off_btn)
        v.addLayout(pick)
        self.sa, self.lay = scroll_list()
        v.addWidget(self.sa, 1)
        self.bar = QProgressBar()
        self.bar.setRange(0, 0)
        self.bar.hide()
        v.addWidget(self.bar)
        self.status = label("", "muted", True)
        v.addWidget(self.status)
        self.seg[self.target].setChecked(True)
        self._sync_pick()

    def pick_all(self, on: bool):
        for row in self.rows:
            row.box.setChecked(on)
        self._sync_pick()

    def _picked(self, enable: bool) -> list[str]:
        """Отмеченные моды, для которых действие что-то изменит."""
        return [r.mod.name for r in self.rows if r.box.isChecked() and r.mod.enabled != enable]

    def _sync_pick(self):
        marked = sum(r.box.isChecked() for r in self.rows)
        self.all.setChecked(bool(marked) and marked == len(self.rows))
        self.all.setEnabled(bool(self.rows))
        for button, enable, text in ((self.on_btn, True, "Включить"), (self.off_btn, False, "Выключить")):
            n = len(self._picked(enable))
            button.setText(f"{text} выбранные ({n})")
            button.setEnabled(n > 0 and not self.busy)

    def apply_picked(self, enable: bool):
        names = self._picked(enable)
        if self.busy or not names:
            return
        if cleaner.dcs_running():
            warn(self, "DCS запущен — закройте игру, чтобы не повредить файлы.")
            return
        tgt, mm = self.target, self.mm
        if enable:
            seen, clash = set(), set()
            for name in names:
                files = {mm.dest_rel(tgt, f).lower() for f in mm._files(mm.lib(tgt) / name)}
                clash |= files & seen
                clash |= {rel.lower() for rel, _ in mm.conflicts(tgt, name)}
                seen |= files
            if clash and not ask(self, f"Совпадающих файлов: {len(clash)}. Моды, включённые позже, перезапишут их.\nПродолжить?"):
                return
        self._busy(True)

        def work():
            count, errors = 0, []
            for name in names:
                try:
                    (mm.enable if enable else mm.disable)(tgt, name)
                    count += 1
                except (ModError, OSError) as e:
                    errors.append((name, str(e)))
            return count, errors

        def done(res, err):
            self._busy(False)
            count, errors = res or (0, [])
            self.reload(f"{'Включено' if enable else 'Выключено'} модов: {count}")
            problems = [f"{name}: {tr(text)}" for name, text in errors] + ([str(err)] if err else [])
            if problems:
                warn(self, "\n".join(problems))
        run_async(work, done)

    def set_target(self, key):
        self.target = key
        for k, b in self.seg.items():
            b.setChecked(k == key)
        self.reload()

    def ask_source(self) -> bool:
        name = TARGETS[self.target]
        info(self, tr("Откуда копировать моды для {name}?\nВыберите папку, где лежат ваши моды (каждый мод — отдельная подпапка).").format(name=tr(name)))
        cur = self.mm.source(self.target)
        d = QFileDialog.getExistingDirectory(self, tr("Источник модов для {name}").format(name=tr(name)), str(cur or Path.home()))
        if not d:
            return False
        setattr(self.cfg, "src_user" if self.target == "user" else "src_game", os.path.normpath(d))
        self.cfg.save()
        self.mm = ModManager(self.cfg)
        return True

    def change_source(self):
        if self.ask_source():
            self.reload()

    def open_source(self):
        src = self.mm.source(self.target)
        if src:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(src)))

    def reload(self, keep_status: str = ""):
        self.mm = ModManager(self.cfg)
        self.gen += 1
        gen, mm, target = self.gen, self.mm, self.target
        clear_layout(self.lay)
        self.rows = []
        self._sync_pick()
        self.status.setText(keep_status)
        if mm.source(target) is None:
            self.lay.insertWidget(0, label("Источник модов не выбран. Нажмите «Источник…».", "muted", True))
            return
        self.bar.show()

        def done(mods, err):
            if gen != self.gen:
                return
            self.bar.setVisible(self.busy)
            clear_layout(self.lay)
            self.rows = []
            if err:
                self.lay.insertWidget(0, label(f"Ошибка: {err}", "muted", True))
                return
            if not mods:
                self.lay.insertWidget(0, label("В источнике пока нет модов. Положите туда папки модов или нажмите «Добавить мод» (zip или папка). "
                                               "Структура мода: Mods\\aircraft\\... или просто aircraft\\... — префикс Mods / CoreMods добавится сам.", "muted", True))
            for m in mods:
                self.rows.append(ModRow(m, self.toggle, self.delete, self._sync_pick))
                self.lay.insertWidget(self.lay.count() - 1, self.rows[-1])
            self._sync_pick()
            root = mm.root(target)
            self.status.setText(keep_status or (
                f"Источник: {mm.source(target)}  →  Назначение: {root}" if root
                else f"Папка «{TARGETS[target]}» не найдена — укажите в Настройках"))
        run_async(lambda: mm.list_mods(target), done)

    def _busy(self, on):
        self.busy = on
        self.bar.setVisible(on)
        self.sa.setEnabled(not on)
        self._sync_pick()

    def toggle(self, name, on, sw):
        if self.busy:
            sw.setChecked(not on)
            return
        if cleaner.dcs_running():
            warn(self, "DCS запущен — закройте игру, чтобы не повредить файлы.")
            sw.setChecked(not on)
            return
        if on:
            conf = self.mm.conflicts(self.target, name)
            if conf:
                owners = sorted({o for _, o in conf})
                if not ask(self, f"{len(conf)} файл(ов) уже занято модами: {', '.join(owners)}.\nПерезаписать?"):
                    sw.setChecked(False)
                    return
        self._busy(True)
        tgt, mm = self.target, self.mm

        def done(res, err):
            self._busy(False)
            if err:
                warn(self, str(err))
                self.reload()
            else:
                self.reload(f"{'Включён' if on else 'Выключен'}: {name} ({res} файлов)")
        run_async(lambda: (mm.enable if on else mm.disable)(tgt, name), done)

    def delete(self, name):
        if ask(self, f"Удалить «{name}» из библиотеки?\n(Установленные файлы в игре это не затрагивает. Если мод сейчас выключен, это может быть его единственная копия.)"):
            try:
                self.mm.delete_mod(self.target, name)
            except ModError as e:
                warn(self, str(e))
            self.reload()

    def add_mod(self):
        if self.mm.source(self.target) is None and not self.ask_source():
            return
        files, _ = QFileDialog.getOpenFileNames(self, "Выберите zip-архивы модов", "", "Архивы (*.zip)")
        folders = []
        if not files:
            d = QFileDialog.getExistingDirectory(self, "…или выберите папку с модом")
            if d:
                folders = [d]
        srcs = [Path(f) for f in files + folders]
        if not srcs:
            return
        self._busy(True)
        mm, tgt = self.mm, self.target

        def work():
            errs = []
            for s in srcs:
                try:
                    mm.import_mod(tgt, s)
                except Exception as e:  # noqa: BLE001
                    errs.append(f"{s.name}: {e}")
            return errs

        def done(errs, err):
            self._busy(False)
            self.reload()
            if err or errs:
                warn(self, str(err) if err else "\n".join(errs))
        run_async(work, done)


class ModsPage(QWidget):
    def __init__(self, cfg: Config):
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 24)
        v.setSpacing(12)
        v.addLayout(page_header("Моды", "Всё, что установлено в Saved Games и в папке игры, и библиотека для включения и выключения модов."))
        h = QHBoxLayout()
        self.stack = QStackedWidget()
        self.views = [InstalledView(cfg), LibraryView(cfg)]
        self.tabs = []
        for i, title in enumerate(("Установленные", "Библиотека модов")):
            b = QPushButton(title)
            b.clicked.connect(lambda _=False, i=i: self.show_view(i))
            self.tabs.append(b)
            self.stack.addWidget(self.views[i])
        h.addWidget(seg_bar(self.tabs))
        h.addStretch()
        for text, url in (("Мой GitHub ↗", GITHUB_URL), ("Мои файлы на форуме DCS ↗", FORUM_FILES_URL)):
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, u=url: self.open_link(u))
            h.addWidget(b)
        v.addLayout(h)
        v.addWidget(self.stack, 1)
        self.tabs[0].setChecked(True)

    def open_link(self, url):
        if url:
            QDesktopServices.openUrl(QUrl(url))
        else:
            info(self, "Ссылка на эту страницу пока не задана.")

    def show_view(self, i):
        for k, b in enumerate(self.tabs):
            b.setChecked(k == i)
        self.stack.setCurrentIndex(i)
        self.views[i].reload()

    def reload(self):
        self.show_view(self.stack.currentIndex())

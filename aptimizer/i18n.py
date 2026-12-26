"""Интерфейс на трёх языках. Исходные строки — русские; tr() переводит их на английский или украинский."""
from __future__ import annotations

import re

LANG = "en"
LANGS = ("en", "ru", "uk")
EN: dict[str, str] = {}      # заполняется в i18n_en.py
UK: dict[str, str] = {}      # заполняется в i18n_uk.py
DICTS = {"en": EN, "uk": UK}
RULES: dict[str, list[tuple[re.Pattern, str]]] = {"en": [], "uk": []}
_CYR = re.compile("[Ѐ-ӿ]")
_UNITS = [(re.compile(r"(\d)\s*ГБ"), r"\1 GB"), (re.compile(r"(\d)\s*МБ"), r"\1 MB"),
          (re.compile(r"(\d)\s*КБ"), r"\1 KB"), (re.compile(r"(\d)\s*Б\b"), r"\1 B")]


def set_lang(lang: str) -> None:
    global LANG
    LANG = lang if lang in LANGS else "en"


def tr(text: str) -> str:
    if LANG == "ru" or not text or not _CYR.search(text):
        return text
    out = _tr(text)
    if LANG == "en":
        for pat, rep in _UNITS:
            out = pat.sub(rep, out)
    return out


def _tr(text: str) -> str:
    if not text or not _CYR.search(text):
        return text
    hit = DICTS[LANG].get(text)
    if hit is not None:
        return hit
    for pat, repl in RULES[LANG]:
        m = pat.fullmatch(text)
        if m:
            return _fill(repl, m)
    # многострочные сообщения — построчно, составные — по сегментам « · »
    if "\n" in text:
        return "\n".join(_tr(p) for p in text.split("\n"))
    if re.search(r"\s·\s", text):
        return " · ".join(_tr(p.strip()) for p in re.split(r"\s+·\s+", text))
    return text


def _fill(repl: str, m: re.Match) -> str:
    out = repl
    for i, g in enumerate(m.groups(), 1):
        out = out.replace(f"\\{i}", _tr(g) if g else "")
    return out


def rule(pattern: str, repl: str, lang: str = "en") -> None:
    RULES[lang].append((re.compile(pattern, re.S), repl))


from . import i18n_en, i18n_uk  # noqa: E402,F401  (заполняют словари и RULES)

rule(r"Программа не найдена: (.+)", r"Program not found: \1")
rule(r"Программа не найдена: (.+)", r"Програму не знайдено: \1", "uk")
rule(r"Не удалось запустить агента: (.+)", r"Could not start the agent: \1")
rule(r"Не удалось запустить агента: (.+)", r"Не вдалося запустити агента: \1", "uk")
rule(r"Перемещено в Корзину: (.+)", r"Moved to the Recycle Bin: \1")
rule(r"Перемещено в Корзину: (.+)", r"Переміщено до Кошика: \1", "uk")

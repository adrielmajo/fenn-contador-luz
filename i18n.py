"""Tiny translation helper shared by the Vice Desk Fenn plugins.

The source strings are Spanish; each plugin passes an EN dict {spanish: english}.
Language: the one saved from the page's English/Español chips, otherwise English,
or Spanish when Windows' display language is Spanish.

    tr = i18n.Lang(app, EN)
    tr("Racha {t}", t="5 min")      -> "Streak 5 min" in English
"""
import ctypes

import fenn

LANGS = ["en", "es"]
NAMES = ["English", "Español"]


def system_lang():
    try:
        lid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        return "es" if (lid & 0x3FF) == 0x0A else "en"
    except Exception:
        return "en"


class Lang:
    def __init__(self, app, en):
        self.app = app
        self.en = en
        saved = app.load("language")
        self.code = saved if saved in LANGS else system_lang()
        self._redraw = []
        self._apply()

    def _apply(self):
        try:
            import win
            win.DEC = "." if self.is_en else ","
        except ImportError:
            pass

    def num(self, x, fmt="{:.1f}"):
        """Number with the right decimal mark."""
        t = fmt.format(x)
        return t if self.is_en else t.replace(".", ",")

    @property
    def is_en(self):
        return self.code == "en"

    def __call__(self, s, **kw):
        t = self.en.get(s, s) if self.is_en else s
        return t.format(**kw) if kw else t

    def pick(self, es, en):
        """For values that are not plain strings (lists, tuples...)."""
        return en if self.is_en else es

    def chips(self):
        """English / Español switch for the bottom of a page."""
        return fenn.chips("_lang", NAMES, LANGS.index(self.code))

    def on_change(self, fn):
        """Register what to redraw when the language changes."""
        self._redraw.append(fn)
        if len(self._redraw) == 1:
            @self.app.on("_lang")
            def _(e):
                self.code = LANGS[e["value"]["index"]]
                self.app.save("language", self.code)
                self._apply()
                for f in self._redraw:
                    f()
        return fn

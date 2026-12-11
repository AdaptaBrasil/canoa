"""
Equipe da Canoa -- 2024

Simple colored print to screen

mgd 2024-09-27,10-11,12-05

"""

# cSpell:ignore colorfy

# for self.echo : Callable[[Display.Kind, str], None]
from __future__ import annotations

import re
import sys
import html
import time
from enum import IntEnum
from math import log10, modf
from typing import List, Callable
from platform import uname
from datetime import datetime, timedelta
from collections import deque
from contextvars import ContextVar

# Process of THIS thread (request): its name and its start (a perf_counter() moment), see Display.set_process().
# A ContextVar, because the Display is shared by every request: on the Display, two validations would mix their clocks.
ProcessClock = tuple[str, float] | None
_process_clock: ContextVar[ProcessClock] = ContextVar("display_process_clock", default=None)
# a line's leading tag and the space after it, eg `[check]: `
_leading_tag = re.compile(r"^\[([^\]\s]+)\]: ?")


class Display:
    class Default:
        def __init__(
            self,
            prompt="",
            mute_all=False,
            debug_output=False,
            icon_output=True,
            colors=[],
            icons=[],
            with_color=None,
        ):
            self.prompt = prompt
            self.mute = mute_all
            self.debug_output = debug_output
            self.icon_output = icon_output
            self.colors: List[str] = colors
            self.icons: List[str] = icons
            self.with_color = with_color

    class Kind(IntEnum):
        PROMPT = 0
        ELAPSED = 1
        USER = 2
        INFO = 3
        WARN = 4
        ERROR = 5
        DEBUG = 6
        FATAL = 7

    #  EXCEPT = 7 # todo, call

    # https://en.wikipedia.org/wiki/ANSI_escape_code#SGR_(Select_Graphic_Rendition)_parameters
    @staticmethod
    def code(color_code: int | None) -> str:
        #       reset                 return ESC only        valid Set foreground color code (standard + bright)
        if not (color_code in (None, 0) or (color_code in range(30, 38)) or (color_code in range(90, 98))):
            raise ValueError("Invalid color code, valid values are in [30-37] | [90-97] | 0 | None.")

        return "\033[" + ("" if color_code is None else f"{color_code}m")

    no_color = ""
    reset_color = code(0)
    ESC = code(None)
    elapsed_format = [f"{{:0{i}}}" for i in range(1, 6)]
    default = Default(
        # keep same order as Display.__init__
        "",
        False,
        False,
        True,
        [
            # https://en.wikipedia.org/wiki/ANSI_escape_code#3-bit_and_4-bit
            code(36),  # Prompt gray
            code(90),  # elapsed 999:ss:mm
            no_color,  # User Color
            code(32),  # Info green
            code(33),  # Warn yellow
            code(31),  # Error red
            code(35),  # Debug Magenta
            code(91),  # Bright Red
        ],
        [
            # Icons
            "",  # Prompt
            "",  # elapsed format
            "[☺] ",  # User Color
            "[i] ",  # Info
            "[▲] ",  # Warn
            "[!] ",  # Error
            "[¤] ",  # Debug
            "[×] ",  # Fatal (was 🚨: an emoji, twice as wide, shown in color or as a box by some fonts and by Excel)
        ],
        None,  # with_color (bool, use color)
    )

    # def debug_output() -> bool:
    #     return Display.default.debug_output

    # def icon_output() -> bool:
    #     return Display.default.icon_output

    def __init__(
        self,
        # keep same order as Display.Default
        prompt: str | None = None,
        mute_all: bool = False,
        debug_output: bool | None = None,
        icon_output: bool | None = None,
        started_from: float | None = None,  # a perf_counter() moment: the app's start; given, each line starts with the clock
        colors: List[str] | None = None,
        icons: List[str] | None = None,
        with_color: bool | None = None,
    ):
        from ..helpers.py_helper import OS_IS_WINDOWS

        _with_color = True
        try:
            # https://en.wikipedia.org/wiki/ANSI_escape_code#DOS_and_Windows
            # Since 2016! Windows 10 version 1511 -> Windows has colors
            # Sommelier > Windows v 6.2.9200

            _with_color = (int(uname().version.split(".")[0]) > 9) if OS_IS_WINDOWS else True
        except:
            _with_color = not OS_IS_WINDOWS

        _d = Display.default  # value is None => use default
        # Console encoding: a console that is not UTF-8 (eg Git Bash, cp1252) raised UnicodeEncodeError on a character
        # it can not show (the β of the version) and stopped the start-up; now it shows `?` in its place.
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="replace")

        # Until someone sets `echo` (the Sidekick does), the lines are kept (the igniter's, printed before any log file
        # exists), see take_pending_echo()
        self._pending_echo: deque[tuple[Display.Kind, str]] = deque(maxlen=500)
        self.echo: Callable[[Display.Kind, str], None] = lambda kind, text: self._pending_echo.append((kind, text))
        # User column of each line: `sys` until someone sets it (the Sidekick does: the request's user, eg `002`)
        self.user_id: Callable[[], str] = lambda: "sys"

        self.restart_occurrences()
        self.prompt = _d.prompt if prompt is None else prompt
        self.mute_all = True if mute_all else False
        self.debug_output = _d.debug_output if debug_output is None else debug_output
        self.icon_output = _d.icon_output if icon_output is None else icon_output
        self.clock_output = started_from is not None
        _started_from = time.perf_counter() if started_from is None else started_from
        # Day 0 of the clock's `dd`: the day the app started, the log file's first day (a log can live for days)
        self.started_on = (datetime.now() - timedelta(seconds=time.perf_counter() - _started_from)).date()
        self.colors = _d.colors if colors is None else colors
        self.icons = _d.icons if icons is None else icons
        self.with_color = _with_color if with_color is None else bool(with_color)
        k_error = "Parameter '{0}' must be a list of Display.Kind items."
        if colors is not None and not (len(colors) == len(Display.Kind) or len(colors) == 0):
            raise ValueError(k_error.format("colors"))

        if icons is not None and len(icons) != len(Display.Kind):
            raise ValueError(k_error.format("icons"))

    def take_pending_echo(self) -> List[tuple[Display.Kind, str]]:
        """
        The lines printed while `echo` had not been set, in the form `echo` receives them (with their clock time).
        Empties the buffer and stops keeping lines: `echo` becomes a no-op until the caller sets its own.
        """
        pending = list(self._pending_echo)
        self._pending_echo.clear()
        self.echo = lambda kind, text: None
        return pending

    def color_for_kind(self, kind: Kind) -> str:
        return self.colors[kind.value] if self.with_color else Display.no_color

    def print(
        self,
        kind_or_user_color: Kind | str,
        msg: str,
        prompt: str | None = None,
        icon_output: bool | None = None,
        just_return: bool = False,
        at: float | None = None,  # a perf_counter() moment: the line is stamped then, not now (eg the start-up's [init|0:00.000])
    ) -> str | None:
        """Prints msg as is; the kind methods (info, error, ...) unescape HTML entities first, the log is plain text."""
        if self.mute_all:
            return None

        start_color = Display.no_color
        is_kind = isinstance(kind_or_user_color, Display.Kind)
        kind = kind_or_user_color if is_kind else Display.Kind.USER

        if not msg:
            print(msg)  # perhaps a command
            return
        elif not (is_kind or (kind_or_user_color is None) or isinstance(kind_or_user_color, str)):
            return
        elif is_kind and (kind_or_user_color == Display.Kind.DEBUG) and not self.debug_output:
            return
        elif kind_or_user_color is None:
            start_color = Display.no_color
        elif is_kind:
            start_color = self.color_for_kind(kind)
        else:
            start_color = kind_or_user_color if kind_or_user_color and self.with_color else Display.no_color

        # _finalize_color = Display.no_color if se
        def _colorfy(kind: Display.Kind, text: str) -> str:
            open_color = self.color_for_kind(kind)
            if (open_color == Display.no_color) or not self.with_color:
                return text
            else:
                return f"{open_color}{text}{Display.reset_color}"

        _prompt = self.prompt if prompt is None else str(prompt)
        start_text = "" if not _prompt else _colorfy(Display.Kind.PROMPT, _prompt)
        self._occurrences[kind] += 1
        user = self.user_id() if self.clock_output or not just_return else ""
        day, clock = self.clock(at)
        tag, elapsed, text = self._split_tag(msg, at)
        if self.clock_output:
            start_text = f"{start_text}{_colorfy(Display.Kind.ELAPSED, f'{user} {day} {clock}')} "

        _icon_output = self.icon_output if icon_output is None else bool(icon_output)

        icon = self.icons[kind.value] if _icon_output else ""
        # console: the tag as the module wrote it, with the process's elapsed time inside, eg `[check|0:01.234]: msg`
        if elapsed:
            console_msg = f"[{tag}|{elapsed}]: {text}"
        elif tag:
            console_msg = f"[{tag}]: {text}"
        else:
            console_msg = text
        end_color = Display.no_color if start_color == Display.no_color else Display.reset_color
        _output = f"{start_text}{start_color}{icon}{console_msg}{end_color}"
        if not just_return:
            print(_output)
            # log: columns user|day|time|kind|tag|elapsed|message, every line all of them (Excel: Delimited, Other `|`);
            # the message last: a `|` in it only adds columns to its right
            self.echo(kind, f"{user}|{day}|{clock}|{self._kind_mark(kind)}|{tag}|{elapsed}|{text}")
        return _output

    def _kind_mark(self, kind: Kind) -> str:
        """The log's kind column: the icon without its brackets (i, ▲, !, ¤, ×)"""
        return self.icons[kind.value].strip().removeprefix("[").removesuffix("]")

    def _split_tag(self, msg: str, at: float | None) -> tuple[str, str, str]:
        """
        Splits `[check]: msg` into (tag, process elapsed time, msg), eg ("check", "0:01.234", "msg").
        The elapsed time only while THIS thread runs a process (set_process); then a line with no tag gets the
        process's name. No tag and no process: ("", "", msg).
        """
        tag, text = "", msg
        if found := _leading_tag.match(msg):
            tag, text = found.group(1), msg[found.end() :]

        if (process_clock := _process_clock.get()) is None:
            return tag, "", text

        name, started = process_clock
        return tag or name, self.elapsed(started, at), text

    def type(self, kind: Kind, msg: str, prompt: str = "", icon_output: bool | None = None) -> None:
        self.print(kind, html.unescape(msg), prompt, icon_output)

    def simple(self, msg: str, prompt: str | None = None, icon_output: bool | None = None) -> None:
        self.print(Display.Kind.USER, html.unescape(msg), prompt, icon_output)

    def info(self, msg: str, prompt: str | None = None, icon_output: bool | None = None) -> None:
        self.print(Display.Kind.INFO, html.unescape(msg), prompt, icon_output)

    def warn(self, msg: str, prompt: str | None = None, icon_output: bool | None = None) -> None:
        self.print(Display.Kind.WARN, html.unescape(msg), prompt, icon_output)

    def error(self, msg: str, prompt: str | None = None, icon_output: bool | None = None) -> None:
        self.print(Display.Kind.ERROR, html.unescape(msg), prompt, icon_output)

    def debug(self, msg: str, prompt: str | None = None, icon_output: bool | None = None) -> None:
        self.print(Display.Kind.DEBUG, html.unescape(msg), prompt, icon_output)

    def fatal(self, msg: str, prompt: str | None = None, icon_output: bool | None = None) -> None:
        self.print(Display.Kind.FATAL, html.unescape(msg), prompt, icon_output)

    def set_prompt(self, value: str) -> str:
        p = self.prompt
        self.prompt = str(value) if value else ""
        return p

    def set_icon_output(self, value: bool) -> bool:
        b = self.icon_output
        self.icon_output = bool(value)
        return b

    def set_clock_output(self, value: bool) -> bool:
        was_active = self.clock_output
        self.clock_output = bool(value)
        return was_active

    def set_process(self, name: str | None, started_from: float | None = None) -> ProcessClock:
        """
        Process clock of THIS thread (request): its lines show `[tag|m:ss.mmm]:`, the time since `started_from`
        (default now). None ends it. Returns the previous one, to give back to restore_process() in a `finally`.
        """
        previous = _process_clock.get()
        _process_clock.set(None if name is None else (name, time.perf_counter() if started_from is None else started_from))
        return previous

    def restore_process(self, previous: ProcessClock) -> None:
        _process_clock.set(previous)

    def clock(self, at: float | None = None) -> tuple[str, str]:
        """
        Clock: (`00d`, `hh:mm:ss.mmm`), the days since the app started (the log file's first day) and the wall-clock
        time; `at`, a perf_counter() moment, back-dates it.
        """
        now = datetime.now()
        if at is not None:
            now -= timedelta(seconds=time.perf_counter() - at)

        days = (now.date() - self.started_on).days
        return f"{days:02}d", f"{now:%H:%M:%S}.{now.microsecond // 1000:03}"

    def elapsed(self, elapsed_from: float, elapsed_to: float | None = None) -> str:
        end = time.perf_counter() if elapsed_to is None else elapsed_to
        elapsed_seconds = end - elapsed_from
        minutes = int(elapsed_seconds // 60)
        seconds = elapsed_seconds % 60
        x = 0 if minutes == 0 else min(len(Display.elapsed_format) - 1, int(log10(minutes)))
        if 0 <= x and x < len(Display.elapsed_format):
            frac_part, ss = modf(seconds)
            ms = int(round(frac_part * 1000))
            result = f"{Display.elapsed_format[x].format(minutes)}:{int(ss):02}.{ms:03}"
        else:
            result = "**:**.****"

        return result

    def occurrences(self, kind: Kind):
        return self._occurrences[kind]

    def restart_occurrences(self):
        self._occurrences = [0] * len(Display.Kind)


# if __name__ == "__main__":
#     from platform import uname

#     import time
#     import random

#     print(f"OS Color is `{Display().with_color}`")
#     Display().simple("a")
#     Display().simple("b")

#     print("\nClass print:")
#     for e in Display.Kind:
#         Display().print(e, e.name)

#     print("\nPrint by function:")
#     Display().simple("simple")
#     Display().info("info")
#     Display().warn("warning")
#     Display().error("error")
#     Display().debug("Debug")
#     print(f"Display.debug_output is [{Display.debug_output()}].")
#     print(f"Display.icon_output is [{Display.icon_output()}].")
#     print(f"Display.with_color is [{Display.with_color}].")

#     print("\nInstance for `canoa` with 'debug_output` active:")
#     display = Display("Canoa: ", False, True, True, time.perf_counter())  # - 580)

#     print(f"display.elapsed_output is [{display.elapsed_output}].")
#     print(f"display.debug_output is [{display.debug_output}].")
#     print(f"display.icon_output is [{display.icon_output}].")
#     print(f"display.with_color is [{display.with_color}].")
#     display.with_color = False
#     for i in range(1, 20):
#         for e in Display.Kind:
#             display.print(e, e.name)
#             display.with_color = i > 2
#             time.sleep(random.randint(0, 3))

#  eof

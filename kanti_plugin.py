"""Kanti Tiny for Sublime Text: reads the selection and the first build error, and says when a long build is done."""
import os
import re
import time

import sublime
import sublime_plugin

from .kanti_voice import SEED, Speaker

FOLDER = os.path.dirname(os.path.abspath(__file__))
_speaker = None


def plugin_loaded():
    global _speaker
    _speaker = Speaker(FOLDER, lambda message: sublime.set_timeout(lambda: sublime.status_message(message)))


def plugin_unloaded():
    if _speaker is not None:
        _speaker.stop()


def setting(name, default):
    return sublime.load_settings("KantiTTS.sublime-settings").get(name, default)


def speak(text):
    try:
        _speaker.speak(text, int(setting("seed", SEED)))
    except ValueError:
        sublime.status_message("Kanti: there is no text to read")


def panel_text(window):
    panel = window.find_output_panel("exec")
    return panel.substr(sublime.Region(0, panel.size())) if panel else ""


def first_error(text):
    """The first line of a build that names an error, without the path in front of it."""
    for line in text.splitlines():
        if re.search(r"\b(error|exception|failed|undefined|cannot|traceback)\b", line, re.I) and not line.startswith("["):
            if line.startswith("Traceback"):
                last = [x for x in text.splitlines() if re.match(r"\w+(Error|Exception)\b", x)]
                line = last[-1] if last else line
            spot = re.match(r"(?:.*[/\\])?([^/\\:]+):(\d+)(?::\d+)?:?\s*(.*)", line)
            return "%s, line %s. %s" % spot.groups() if spot else line.strip()
    return ""


class KantiReadCommand(sublime_plugin.TextCommand):
    """The selection, or the paragraph at the cursor. While it speaks: stop."""

    def run(self, edit):
        if _speaker.busy:
            return _speaker.stop()
        parts = [self.view.substr(self.view.expand_by_class(r, sublime.CLASS_EMPTY_LINE) if r.empty() else r) for r in self.view.sel()]
        speak("\n".join(parts))


class KantiReadErrorCommand(sublime_plugin.WindowCommand):
    def run(self):
        speak(first_error(panel_text(self.window)) or "The last build has no error.")


class KantiStopCommand(sublime_plugin.ApplicationCommand):
    def run(self):
        _speaker.stop()


class KantiBuilds(sublime_plugin.EventListener):
    turn = 0

    def on_window_command(self, window, name, args):
        if name == "build" and not (args or {}).get("select") and setting("announce_builds", True):
            KantiBuilds.turn += 1
            turn, start = KantiBuilds.turn, time.time()
            sublime.set_timeout(lambda: self.wait(window, turn, start), 500)

    def wait(self, window, turn, start):
        text, passed = panel_text(window), time.time() - start
        if turn != KantiBuilds.turn or passed > 3 * 3600 or "[Cancelled" in text:
            return
        done = re.search(r"\[Finished in ([\d.]+)(ms|s)(.*)", text)
        if not done:
            return sublime.set_timeout(lambda: self.wait(window, turn, start), 500)
        if passed >= float(setting("min_build_seconds", 5)):
            speak("Build failed. " + first_error(text) if "exit code" in done[3] else "Build finished after %d seconds." % round(passed))

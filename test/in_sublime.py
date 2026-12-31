"""Copied to Packages/KantiTest. Runs inside the real Sublime Text and writes what happened to $KANTI_RESULT."""
import os
import runpy
import sys
import time
import traceback

import sublime

RESULT, REPO = os.environ["KANTI_RESULT"], os.environ["KANTI_REPO"]


log = open(RESULT, "w")
say = lambda *a: print(*a, file=log, flush=True)
say("test plugin loaded", sys.version.split()[0])


def check(ok, why=""):  # Sublime Text runs Python without assert.
    if not ok:
        raise ValueError(why or "check failed")


def test():
    try:
        from KantiTTS import kanti_plugin as k

        say("Sublime Text", sublime.version(), "Python", sys.version.split()[0])
        runpy.run_path(os.path.join(REPO, "test", "sentences_check.py"), {"FOLDER": k.FOLDER, "say": say, "voice_module": sys.modules["KantiTTS.kanti_voice"]})
        window = sublime.active_window()
        said, real = [], k.speak
        k.speak = lambda text: (said.append(text), real(text))
        view = window.new_file()
        view.run_command("append", {"characters": "First part.\n\nYour coffee is ready.\nThe cup is hot.\n\nLast part."})
        view.sel().clear(); view.sel().add(16)
        view.run_command("kanti_read"); time.sleep(6)
        say(said)
        check(said[-1].strip() == "Your coffee is ready.\nThe cup is hot.", said)
        check(not k._speaker.busy)
        view.sel().clear(); view.sel().add(sublime.Region(0, 11))
        view.run_command("append", {"characters": " long" * 400})
        view.sel().add(sublime.Region(60, view.size()))
        view.run_command("kanti_read"); time.sleep(1.5)
        check(k._speaker.busy)
        view.run_command("kanti_read"); time.sleep(.3)
        check(not k._speaker.busy, "the second press did not stop it")
        view.set_scratch(True); view.close()
        path = os.path.join(REPO, "coffee.py")
        code = 'import time\ntime.sleep(6)\nprint("cups:", cup)\n'
        open(path, "w").write(code)
        view = window.open_file(path); time.sleep(1.5)
        window.run_command("build", {"build_system": "Packages/Python/Python.sublime-build", "variant": ""})
        time.sleep(10)
        say("panel:", k.panel_text(window)[-300:], "file:", view.file_name(), "said:", said[-1][:80])
        check(said[-1].startswith("Build failed. NameError"), said[-1])
        window.run_command("kanti_read_error"); time.sleep(5)
        open(path, "w").write(code.replace("cup)", "3)")); time.sleep(1.5)
        window.run_command("build", {"build_system": "Packages/Python/Python.sublime-build", "variant": ""})
        time.sleep(10)
        say(said[-1])
        check(said[-1].startswith("Build finished after "), said[-1])
        say("PASS")
    except BaseException:
        traceback.print_exc(file=log)
        say("Error")


def plugin_loaded():
    sublime.set_timeout_async(test, 4000)

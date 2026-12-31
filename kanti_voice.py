"""Kanti Tiny for add-ons written in Python: find the voice, make sound, play it. No packages needed, Python 3.8 and newer."""
import ctypes
import os
import platform
import queue
import re
import shutil
import subprocess
import tempfile
import threading
import wave

RATE = 24000
SEED = 0x5EED1234


def library(folder):
    """The voice for this computer. FOLDER is where the add-on is installed."""
    arm = platform.machine().lower() in ("arm64", "aarch64")
    system = platform.system()
    if system == "Darwin":
        name = os.path.join("darwin-arm64" if arm else "darwin-x86_64", "libkanti.dylib")
    elif system == "Windows":
        name = os.path.join("windows-x86_64", "kanti.dll")
    else:
        name = os.path.join("linux-aarch64" if arm else "linux-x86_64", "libkanti.so")
    path = os.path.join(folder, "native", name)
    if not os.path.isfile(path):
        raise RuntimeError("Kanti has no voice for this computer: " + path)
    return path


def pieces(text, limit=300):
    """TEXT in pieces of whole sentences, so that a long text starts at once."""
    out = []
    for line in re.split(r"\n+", text):
        for s in re.split(r"(?<=[.!?])(?<!\b[A-Z]\.)(?<!\b(?:Mr|Ms|Dr|St|Mt)\.)(?<!\bMrs\.)(?<!\bRev\.)(?<!\bProf\.)\s+(?=[\"'“‘(]?[A-Z0-9])", " ".join(line.split())):
            if out and out[-1][1] and len(out[-1][0]) + len(s) < 60:
                out[-1][0] += " " + s
            else:
                while len(s) > limit:
                    cut = s.rfind(" ", 1, limit)
                    cut = cut if cut > 0 else limit
                    out.append([s[:cut], False])
                    s = s[cut:].strip()
                out.append([s, True])
        if out:
            out[-1][1] = False  # A new line starts a new piece.
    return [s for s, _ in out if re.search(r"\w", s)]


class Voice:
    def __init__(self, folder):
        self.lib = ctypes.CDLL(library(folder))
        self.lib.kanti_say_pcm.argtypes = [ctypes.c_char_p, ctypes.c_uint32, ctypes.POINTER(ctypes.POINTER(ctypes.c_int16))]
        self.lib.kanti_free.argtypes = [ctypes.c_void_p]
        self.lock = threading.Lock()
        self.lib.kanti_init()

    def say(self, text, seed=SEED):
        """The samples of TEXT as bytes: 24 kHz, 16 bit, mono. Empty if there is nothing in it to say."""
        pcm = ctypes.POINTER(ctypes.c_int16)()
        with self.lock:
            n = self.lib.kanti_say_pcm(text.encode("utf-8", "replace"), seed, ctypes.byref(pcm))
            if n <= 0:
                return b""
            try:
                return ctypes.string_at(pcm, n * 2)
            finally:
                self.lib.kanti_free(pcm)

    def write(self, text, path, seed=SEED):
        """Write TEXT, spoken, to a WAV file. Returns its length in seconds."""
        sound = bytes(RATE // 5 * 2).join(filter(None, (self.say(p, seed) for p in pieces(text))))
        if not sound:
            raise ValueError("There is no text to speak.")
        write_wav(path, sound)
        return len(sound) / 2 / RATE


def write_wav(path, sound):
    with open(path, "wb") as f, wave.open(f, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(sound)


class Speaker:
    """Speaks in the background. ERROR gets one sentence for the person if something goes wrong."""

    def __init__(self, folder, error=lambda message: None):
        self.folder, self.error, self.voice = folder, error, None
        self.queue, self.lock, self.turn, self.player = queue.Queue(), threading.Lock(), 0, None
        self.busy = False
        threading.Thread(target=self._run, name="kanti", daemon=True).start()

    def speak(self, text, seed=SEED):
        parts = pieces(text)
        if not parts:
            raise ValueError("There is no text to speak.")
        with self.lock:
            self.busy = True
            for i, part in enumerate(parts):
                self.queue.put((self.turn, part, seed, i == len(parts) - 1))

    def stop(self):
        with self.lock:
            self.turn += 1
            self.busy = False
            player = self.player
        if player == "winsound":
            import winsound

            winsound.PlaySound(None, 0)
        elif player is not None and player.poll() is None:
            player.terminate()

    def _run(self):
        while True:
            turn, text, seed, last = self.queue.get()
            if turn != self.turn:
                continue
            try:
                self.voice = self.voice or Voice(self.folder)
                self._play(turn, self.voice.say(text, seed))
            except Exception as problem:  # The person must hear about it: silence looks like a broken add-on.
                self.stop()
                self.error("Kanti could not speak: %s" % problem)
            if last and turn == self.turn:
                self.busy = False

    def _play(self, turn, sound):
        if not sound or turn != self.turn:
            return
        fd, path = tempfile.mkstemp(prefix="kanti-", suffix=".wav")
        os.close(fd)
        try:
            write_wav(path, sound)
            if platform.system() == "Windows":
                import winsound

                with self.lock:
                    if turn != self.turn:
                        return
                    self.player = "winsound"
                winsound.PlaySound(path, winsound.SND_FILENAME)
                return
            commands = [["afplay"]] if platform.system() == "Darwin" else [["paplay"], ["pw-play"], ["aplay", "-q"], ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"]]
            command = next((c for c in commands if shutil.which(c[0])), None)
            if command is None:
                raise RuntimeError("no sound player found. Install pulseaudio-utils or alsa-utils.")
            with self.lock:
                if turn != self.turn:
                    return
                self.player = subprocess.Popen(command + [path], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            problem = self.player.communicate()[1]
            if self.player.returncode and turn == self.turn:
                raise RuntimeError(command[0] + " " + problem.decode("utf-8", "replace").strip()[-200:])
        finally:
            self.player = None
            os.remove(path)

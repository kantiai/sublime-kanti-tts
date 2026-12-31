"""50 sentences through the voice of the add-on, compared sample for sample. FOLDER, say and voice_module are given."""
import os

here = os.path.dirname(os.path.abspath(__file__))
voice = voice_module.Voice(FOLDER)
want = open(os.path.join(here, "expected.txt")).read().splitlines()
for i, line in enumerate(open(os.path.join(here, "sentences.txt"), encoding="utf-8").read().splitlines()):
    pcm, h = voice.say(line), 0x811C9DC5
    for b in pcm:
        h = (h ^ b) * 0x01000193 & 0xFFFFFFFF
    if want[i] != "%d %d %d" % (i + 1, len(pcm) // 2, h):
        raise ValueError(line)
say("50 of 50 sentences match, sample for sample")

"""Did sound really reach the sound card? Counts the 10 ms blocks that are loud and says when they were."""
import array
import sys

raw = open(sys.argv[1], "rb").read()
pcm = array.array("h", raw[: len(raw) // 2 * 2])
loud = [max(map(abs, pcm[i : i + 240])) > 500 for i in range(0, len(pcm) - 240, 240)]
parts = []
for i, on in enumerate(loud):
    if on and parts and i - parts[-1][1] < 40:
        parts[-1][1] = i
    elif on:
        parts.append([i, i])
print(f"{len(pcm) / 24000:.1f} s recorded, {sum(loud) / 100:.2f} s of it is speech:", " ".join(f"{a / 100:.2f}-{b / 100:.2f}" for a, b in parts))
sys.exit(0 if sum(loud) / 100 > float((sys.argv + ["0.8"])[2]) else "no speech was heard")

# Sublime Text, read aloud

Your build is running and you look away. Sublime says: "Build failed. coffee.py, line 3. Name cup is not defined."

![Sublime Text with a failed build, and what the voice says](preview.png)

A small English voice for Sublime Text 4. 254 KB, on your computer, with no account and no network request when it speaks.

**[Hear it first](https://kantiai.com/?utm_source=packagecontrol&utm_medium=listing)**: type a sentence and listen in your browser.

## Install

In Sublime Text open **Tools > Command Palette**, run **Package Control: Add Repository** and paste `https://github.com/kantiai/sublime-kanti-tts`. Then run **Package Control: Install Package** and choose **sublime-kanti-tts**.

Without Package Control, in the folder that **Preferences > Browse Packages...** opens:

```sh
git clone --depth 1 https://github.com/kantiai/sublime-kanti-tts KantiTTS
```

The voice for macOS, Windows and Linux is in the package.

## Use it

Open the command palette and type `Kanti`:

| Command | What it does |
|---|---|
| Kanti: Read Aloud | Reads the selection, or the paragraph at the cursor. Run it again to stop |
| Kanti: Read the First Build Error | Reads the error, with file and line |
| Kanti: Stop | Stops |

Builds that take five seconds or longer are announced by themselves. Change that in **Preferences > Package Settings > Kanti Tiny**.

A key for it, in **Preferences > Key Bindings**:

```json
{ "keys": ["ctrl+alt+r"], "command": "kanti_read" }
```

English only. On Linux it plays through `paplay`, `pw-play`, `aplay` or `ffplay`.

## Tested

[Every change runs in the real Sublime Text](.github/workflows/test.yml): reading, stopping, and a real build that fails. 50 sentences are compared sample for sample.

## Licence

Apache-2.0. The voice comes from the [Kanti SDK](https://github.com/kantiai/kanti-sdk), with `NOTICE` and `CMUDICT-LICENSE`.

# Demos

**English** · [Français](README.fr.md)

Both use a **hand-written model reply** on a made-up draft. They show the behaviour of the code, never the quality of the model.

## Text demo: nothing to install, no key

```bash
python3 -B demo/demo.py
```

Runs the plugin's Python code with sockets blocked. In order: the draft, what would be sent (the gate code is replaced by a marker), the simulated reply, the text placed in the composer, and what the checks kept or rejected.

## Visual demo: the real interface on the test bench

Needs Node, Google Chrome and the development packages listed in [Contributing](../CONTRIBUTING.md#tests). `ffmpeg` is optional, for the GIF.

```bash
node demo/capture.mjs
```

It loads the real `desktop/plugin.js` in the fake host of the test suite, types the draft, clicks, then clicks **Original**, and stops with an error if the text does not match or if anything was sent. Output: `demo/captures/`. The banner in each image says it is a bench: keep it.

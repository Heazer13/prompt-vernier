# Prompt Vernier

**English** · [Français](README.fr.md)

**Make a rough draft more useful without leaving Hermes Desktop.** Dictate in French, click **✨ Améliorer**, then switch between **Original** and the rewrite. Nothing goes into the chat until you send it.

`1.1.1` · macOS · French interface · Command Code GOAT for live rewrites · Offline demo without a key

**New: opt-in local cues.** For example, associate “poterie” with a beginner audience and a print handout. After rewriting, the button adds the cues to your draft and shows **🧠 Mémoire**. No preset profile. [Set up local memory](INSTALLATION.md#memory).

**Benchmarks cover 1.0.0 only.** [See results and limitations](EVALUATION.md).

**What one click changes**

> **Before:** Suggest palettes for the living room. For the library model, you can change the wood.
>
> **After:** Suggest palettes for the living room. Show what sets them apart so I can decide. Use the same lighting and framing to separate the effect of colour from the effect of light. For the library model, you can change the wood.

The rewrite adds a way to compare colours without extending permission to change the wood beyond the model. English translation of a [real run on a fictional French draft](FIELD-NOTES.md). Rewrites can still shift meaning. [Results and limitations](EVALUATION.md).

[Run the counterexamples](#local-check) · [Real outputs and caveats](FIELD-NOTES.md) · [Install or roll back](INSTALLATION.md) · [Contribute](CONTRIBUTING.md)

![Bench demo: draft, thinking, rewritten text, then the original restored](demo/captures/demo.gif)

<sub>Test bench, not a screenshot of the app: the real interface code in a fake host, with a model reply written by hand. [How it is made](demo/README.md).</sub>

## Try the code in one command, without a key

```bash
python3 -B demo/demo.py
```

No install, no network, no account. You see what would be sent, the gate code kept on your Mac, and an invented action rejected by the checks. The model reply is simulated: this demo says nothing about rewrite quality.

## Local check

```bash
python3 -B demo/intent.py
```

Six fictional pairs cover priority, a change of method, missing topics, dropped decisions, work handed back to the user and a message sent before its prerequisite. Each exercises a specific check on one acceptable version and one distorted version. **No network, no model, no key.** Add a case to [the fixtures](examples/intent.json), then run the same command.

## What one click does

- You trigger rewriting. The plugin then monitors that draft to preserve subsequent edits. It never submits a message for you.
- Separates tasks in a long French draft. Develops an open question into a specialist brief while keeping a narrow task narrow.
- A search request should not ask you to supply the list you wanted. A decision request should surface what would change your choice.
- Checks for dropped decisions, invented consent, wrong actors, missing subjects and broken numbers. The checks are fallible.
- Keeps your text if anything fails or if you edited it meanwhile.

Shortcut: `⌘⇧E`. Without the button: `/ameliorer your request`.

## Before you install

- You need Hermes Desktop on a Mac, a **French** interface and a **Command Code GOAT** subscription with API access to DeepSeek V4.1 Flash (high reasoning). This build includes no other engine.
- On click, the prepared draft and up to three shortened recent exchanges go to Command Code. Masking is partial: [what leaves your Mac](LIMITS.md#what-leaves-your-mac).
- A rewritten prompt is not proof of a better answer. Read it before sending.

**[Install, check and undo](INSTALLATION.md)** · [Examples to try](examples/README.md) · [Limits](LIMITS.md)

## Take part

A made-up sentence that gets rewritten badly is already a useful report. So is a confusing install step, a secret format that is not masked, or a test for a case nobody covered.

[Contributing](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Security](SECURITY.md)

## Sources and licences

The method builds on other people's published work, including templates from Prompt Optimizer under the **AGPL-3.0-only**. See the [map of sources and licences](CREDITS.md). Prompt Vernier’s own code is offered under [AGPL-3.0-only](LICENSE).

# Prompt Vernier

**English** · [Français](README.fr.md)

**Turn a rough French draft into a working brief without sending it.** For an open task, ask for the work itself and a way to check it. For an exact copy, keep the wording. Click **✨ Améliorer** in Hermes Desktop, then compare with **Original**.

`1.3.0` · macOS · French interface · Command Code GOAT for live rewrites · Offline demo without a key

**[Install](INSTALLATION.md) · [Check your setup](INSTALLATION.md#local-check-without-an-api-key) · [Compare two texts offline](#compare-two-prompts-without-hermes)**

### An actual rewrite of a made-up request

> **Before:** Help me design a workshop on recognising birdsong.
>
> **After, excerpt:** Have me tell two similar sounds apart in a blind test. Isolate the detail that distinguishes them. Then change the individual bird or the background noise to check that I’m not just memorising the file.

The prompt also asks for instructions to say aloud, recordings to prepare and a deceptive example to distinguish similar songs. This is a translation. [See the whole French output and what went too far](FIELD-NOTES.md#workshop).

**Across ten new requests, Vernier scored 0.15 points below the strongest reference on prompts.** On the nine complete cases, answers scored lower on average than answers to the unedited input. An experimental variant performed worse still on answers and is not included. [Results, failures and limitations](EVALUATION.md).

**Opt-in local cues.** For example, associate “poterie” with a beginner audience and a print handout. After rewriting, the button adds the cues to your draft and shows **🧠 Mémoire**. No preset profile. [Set up local memory](INSTALLATION.md#memory).

[Run the counterexamples](#local-check) · [Real outputs and caveats](FIELD-NOTES.md) · [Install or roll back](INSTALLATION.md) · [Contribute](CONTRIBUTING.md)

![Bench demo: draft, thinking, rewritten text, then the original restored](demo/captures/demo.gif)

<sub>Test bench, not a screenshot of the app: the real interface code in a fake host, with a model reply written by hand. [How it is made](demo/README.md).</sub>

## Try the code in one command, without a key

```bash
python3 -B demo/demo.py
```

No install, no network, no account. You see what would be sent, the gate code kept on your Mac, and an invented action rejected by the checks. The model reply is simulated: this demo says nothing about rewrite quality.

## Compare two prompts without Hermes

```bash
python3 -IB scripts/compare.py --example
```

In `--example` mode, expect no flag under `keep` and a condition warning under `reject`. Exit `0` means the demo caught the expected difference.

“Send the programme **if you can**” can become “**Send the programme.** If possible, do it.” The condition is still on the page, but the first sentence is already an order. The French example flags the condition (`scope` in JSON): check who may act and under what conditions.

To try your own pair, save two French texts as a JSON file **outside the repository**:

```json
{"draft":"Le devis est de 48 euros.","rewrite":"Le devis est de 84 euros."}
```

```bash
python3 -IB scripts/compare.py --json < ../pair.json
```

With `--json`, the sample quote above should flag `missing` and `added`: 48 is gone and 84 is new.

The command reads stdin. It contacts no service and returns categories, not the input texts. Exit `1` means review a flag, `0` means no flag was detected and `2` means the check could not run. Limit: 60,000 characters per text and 1 MB of JSON. This is a subset of Vernier’s checks, not a model score or proof of fidelity. Use a fictional equivalent when reporting a problem.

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

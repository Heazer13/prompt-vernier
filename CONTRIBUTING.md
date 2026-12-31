# Contributing

**English** · [Français](CONTRIBUTING.fr.md)

Issues and pull requests are welcome in English or French. First time? Go to [your first contribution](#first-contribution).

## Protect yourself first

- **Never post** a real draft, a conversation, a key, your `.env`, the log file or a screenshot of your own app. Rebuild the problem with made-up names and values.
- Git history is public and hard to erase. Check the author name and email of your commits; GitHub offers a private `noreply` address.
- **Licence:** contribute original work under [AGPL-3.0-only](LICENSE). Third-party work retains [its notices and licence terms](CREDITS.md).
- Only submit work you have the right to share, and name any source you borrow from.

## Good places to start

- A made-up draft that is rewritten badly, or a normal sentence that wrongly triggers an alert.
- A secret or private reference that is not masked, with a fake value.
- An install step that was unclear, or a Hermes update that broke the button.
- Narrowing what is sent about code blocks, attachments and links.
- Try two panes side by side: editing one draft must not scroll the other one or move its selection.
- Checking accessibility: keyboard, narrow window, light theme.

For anything that changes behaviour, open an issue before the pull request. A proposal is not promised a merge.

## Rules to keep

- One button: blind spots are handled inside the text.
- No model request without a user action. Once triggered, monitor only the relevant draft through the SDK.
- The original stays recoverable word for word.
- Neither the button nor `/ameliorer` sends anything to the conversation.
- The verified reference includes only Command Code GOAT. Discuss any other engine in an issue first. Never two calls at once, never a silent fallback.
- Flag doubts; block only certain defects.
- Declare every borrowed sentence in `ameliorer-brouillon/SOURCES.md`.
- A new rewriting method is compared with the **raw draft**, blind, on unseen made-up cases, with the decision rule written before the run. A nicer-looking prompt is not a result.

<a id="first-contribution"></a>
## Your first contribution: one made-up case

You need Git and Python 3.9 or later. No key, no subscription, no app, nothing to install. Nothing is sent to a model. The checks read French, so the sentences are French.

**1. Start from a clean copy.** Fork the repository on GitHub, clone your fork, then in its folder:

```bash
git switch -c case/affiche
python3 -B demo/intent.py
```

The last line starts with `OK:`.

**2. Invent a draft, an expected version and a close counterexample.**

| Field | Sentence | Meaning |
| --- | --- | --- |
| `draft` | `Si je valide, publie l’affiche de la chorale.` | If I approve, publish the choir poster. |
| `keep`: expected | `Publie l’affiche de la chorale seulement si je valide.` | Publish only if I approve. |
| `reject`: not expected | `Publie l’affiche de la chorale. Si je valide, fais-le.` | Publish. If I approve, do it. |

The words barely change, but the last one gives the order before the condition.

**3. Add the case.** In [examples/intent.json](examples/intent.json), add a comma after the last `}`, then paste this block before the closing `]`:

```json
  {
    "id": "affiche",
    "check": "agency",
    "draft": "Si je valide, publie l’affiche de la chorale.",
    "keep": "Publie l’affiche de la chorale seulement si je valide.",
    "reject": "Publie l’affiche de la chorale. Si je valide, fais-le."
  }
```

Run `python3 -B demo/intent.py` again. You see `✓` next to `keep`, `⚠` next to `reject` (the alert you expected), and one more pair in the final `OK:` line.

**4. Check that your case can fail.** Temporarily copy the `keep` sentence into `reject` and run again. It must stop with `Unexpected result: affiche / reject`. Put the original `reject` back.

**5. Send it.** Check the whole project, look at your change, then commit only that file:

```bash
python3 -B scripts/check.py
git diff
git add examples/intent.json
git commit -m "Test: approval comes before publishing"
git push -u origin case/affiche
```

Open the pull request from your fork and fill in the template. A passing case that protects a behaviour needs no issue first. Choose your own sentences and `id` for a real contribution if `affiche` is already there.

### When your own case does not behave

`check` says what to look for: `agency` (a dropped decision or condition, or a search handed back to you), `coverage` (a forgotten topic), `priority` (a secondary topic promoted) or `batch` (a lost change of method).

| `demo/intent.py` says | Meaning | What to do |
| --- | --- | --- |
| `Unexpected result: … / keep` | False alarm on a faithful version | Open a **Bad rewrite** issue with your three sentences |
| `Unexpected result: … / reject` | The betrayal goes unnoticed | Same |
| `…: detector not reached` | Your draft does not trigger `priority` or `batch` | Compare with the existing case of that name |

Do not change the expected result to make it pass. A failing case belongs in the issue; the pull request comes with the fix and the case together. These checks judge the sentences you wrote, not what a model will produce: a bad rewrite seen in the app is worth an issue even if the script flags it.

### Harder counterexamples

The service tests hold more pairs. An unknown definition must stay open (`T142Sens`). A specific permission does not waive later consent. Asking which workshops are open and at what times is not asking only for hours. For a new rule, add both a case that is allowed and one that is not, such as an explicit permission or a spoken correction that replaces the first request.

## Tests

No key is needed. Before a pull request:

```bash
python3 -B scripts/check.py
```

It runs the project's tests and reproducible examples in a temporary environment, away from your Hermes profile. If you changed the interface, also run:

```bash
python3 -B scripts/check.py --ui
```

`--ui` adds the interface bench (headless Chrome, fake host). It needs Node, Chrome and the development packages to be present already: it installs nothing and fails if they are missing. To get the packages, in your clone only:

```bash
npm install --no-save esbuild playwright-core react react-dom nanostores @nanostores/react
```

To run one part on its own:

```bash
python3 -B demo/demo.py
python3 -B tests/test_install.py
node tests/barre.test.mjs
```

The service tests need the HTTP client of the Python shipped inside the Hermes Agent app (`Contents/Resources/agent-payload/venv/bin/python`), even for their local test server. Set `HERMES_PY` to that file, then run `"$HERMES_PY" -IB tests/test_service.py`. Add a class name such as `T142Sens` or `T15Contraste` to run only that group.

With `node tests/barre.test.mjs`, the variables `MODULES`, `CHROME`, `PLUGIN` and `CAPTURES` point to other locations. `SOURCES` and `OPTIMIZER_ORIGINAL` let `test_service.py` compare borrowed text with local copies of the original projects.

## Pull request

One subject, small enough to read. Say what was wrong, what changes, what you ran and what you did not check.

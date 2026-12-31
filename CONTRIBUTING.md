# Contributing

**English** · [Français](CONTRIBUTING.fr.md)

Issues and pull requests are welcome in English or French.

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

## A first contribution in three minutes

1. Run `python3 -B demo/intent.py` without a key or subscription.
2. Copy one item in [intent.json](examples/intent.json) and give it a unique `id`. Choose `priority` for a secondary topic, `batch` for a change of method, `coverage` for an omitted topic, or `agency` for a dropped decision or a search handed back to the user. Add a fictional French `draft`, a faithful `keep` and a `reject` that changes one thing.
3. Run it again. A failure is useful: share the three invented sentences and what you expected the check to catch. Do not weaken the expected outcome to make it pass. Keep the existing cases when proposing a fix.

### Your first test: keep actions conditional

Try the `condition` case in a disposable copy. Replace `reject` with the `keep` text and expect a failure on `condition / reject`. Restore it and all twelve checks should pass. When proposing a new rule, include both a case where an instruction is permitted and one where it is not. Use fictional French inputs only, even if your own draft could be partially masked.

```bash
"/Applications/Hermes Agent.app/Contents/Resources/agent-payload/venv/bin/python" -IB tests/test_service.py T15Contraste
```

Use the Python shipped with Hermes: its HTTP client is required even for the local test server. No account is used. Check the meaning, not just words: repeating the condition at the end does not undo an unconditional first sentence.

## Three useful counterexamples

Run the service tests with `T142Sens` as the last argument. An unknown definition must stay open. A specific permission does not waive later consent. Asking which workshops are open and at what times is not the same as asking only for hours. Include a passing counterexample too, such as a labelled hypothesis, an explicit permission, or a spoken correction that supersedes the first request.

## Tests

No key is needed. Run what matches your change, and say what you ran.

```bash
python3 -B demo/demo.py
python3 -B tests/test_install.py
"/Applications/Hermes Agent.app/Contents/Resources/agent-payload/venv/bin/python" -IB tests/test_service.py
```

Interface bench (headless Chrome, fake host). The packages come from npm, in your clone only:

```bash
npm install --no-save esbuild playwright-core react react-dom nanostores @nanostores/react
node tests/barre.test.mjs
```

`MODULES`, `CHROME`, `PLUGIN` and `CAPTURES` point to other locations. `SOURCES` and `OPTIMIZER_ORIGINAL` let `test_service.py` compare borrowed text with local copies of the original projects.

## Pull request

One subject, small enough to read. Say what was wrong, what changes, what you ran and what you did not check.

# Limits

**English** · [Français](LIMITS.fr.md)

## Local cues

Off by default. Only `memory.local.json` in the plugin data directory supplies cues. No personal notebook or memory service is queried. Cues are appended locally after the model responds, without an extra call. They become ordinary text if you send or reuse the draft. Copies, quotations and later replies may repeat them. “Sans mémoire” does not delete anything or hide text already in the input field.

When the module recognises a request on someone else’s behalf or the words “sans mémoire”, it also leaves out the recent thread and previous rewrite. Detection is not exhaustive. To opt out explicitly, use “sans mémoire” and leave those details out of the draft.

## What leaves your Mac

Only on click (or `/ameliorer`), to Command Code GOAT:

- your draft, after preparation;
- up to three recent exchanges of the current conversation, shortened;
- short descriptions of what was set aside. A **code block** is described with its first lines, an **attachment reference** with its name or path, a **long link** with its beginning, a `{{variable}}` with its name.

Passwords, keys and bank numbers that match known patterns are masked. Others are not. Names, amounts and addresses are not anonymised. Do not click on text you would not send to this provider.

On the Mac, a log keeps one line per click without your text, and the interface keeps recent originals so that **Original** works after a reload. That is not a backup.

## What is not established

- No general gain in the final answers. Read the rewrite before sending.
- The checks are pattern-based heuristics. Some alerts are needless, some omissions or additions pass.
- The detection of open ideas relies on French wording and is imperfect.

## Where it works

- Target environment: Hermes Desktop on macOS, French interface, Command Code GOAT. No other engine, no fallback: without it, the button rewrites nothing.
- A click may cost two model calls when the first gives nothing usable.
- Rewriting can take more than a minute. An incomplete or late response does not replace the draft. Reconnecting can rejoin an in-flight request as long as that service still holds it. Deduplication does not survive a service restart.
- Draft reads and writes go through `host.composer` without locating the editor by its markup. Undo belongs to the host. Scrolling long results back to the top is best effort, for the focused input only. The test bench is not your installed app.
- Windows, Linux and mobile are not validated.
- After a rewrite, use **Original** rather than relying on the Mac undo shortcut.

## Switching chats

The shortcut does not guess which pane to use when focus is ambiguous. Remote routes are unsupported. An empty field may offer draft recovery. In an unassigned new chat, sending a message can be hard to distinguish from clearing a draft. Check the suggestion before using it. If you edit the field and explicitly choose to replace those edits with a pending rewrite, **Original** recovers the edits that were replaced.

# Install, check, undo

**English** · [Français](INSTALLATION.fr.md)

## You need

- Hermes Desktop on macOS, opened at least once, with the interface in French.
- A Command Code GOAT subscription and its key. Check Command Code's paid-overflow settings if you want to cap spending.
- This repository on your Mac (downloaded or cloned), and a Terminal opened in its folder.

The button talks to the **default** Hermes profile. Install it there.

If `python3` asks to install developer tools, you can use the Python shipped with Hermes instead:
`"/Applications/Hermes Agent.app/Contents/Resources/agent-payload/venv/bin/python"`

## 1. Look first

```bash
python3 -B scripts/install.py
```

Writes nothing. It says whether this would be an install or an update, and where.

## 2. Install

```bash
python3 -B scripts/install.py install --apply &&
  hermes plugins validate ~/.hermes/plugins/ameliorer-brouillon &&
  hermes -p default plugins enable ameliorer-brouillon
```

Check that `validate` succeeds. If a check fails, do not enable the module. Check your Hermes version and the [known limits](LIMITS.md).

An older folder of the same name is moved to `~/.hermes/backups/prompt-vernier/`, never deleted.

## 3. Add your key

Open the file (`open -e ~/.hermes/.env`), add this line with your own key, save:

```
COMMANDCODE_API_KEY=YOUR_KEY_HERE
```

If the entry exists, do not duplicate it. If the file is missing, create a plain text file. Never paste the key into an issue, a chat or a screenshot.

## 4. Check

1. Quit Hermes (`⌘Q`) and reopen it.
2. In **Capacités › Plugins**, the plugin and its desktop interface should both be on.
3. Hover over **✨ Améliorer**. Its tooltip must show **Prompt Vernier 1.3.0 · Command Code**.
4. Type something made up, click **✨ Améliorer**, then **Original**: your text must come back unchanged.

| You see | Do this |
| --- | --- |
| No button | Check both switches in Capacités › Plugins, then reopen Hermes |
| "Le moteur du bouton n'est pas chargé" | Reopen Hermes; check that the plugin is enabled in the default profile |
| "Command Code n’est plus connecté sur ce Mac" | Check the key line in `~/.hermes/.env` |
| A warning about an interface "placed by hand" | Move `~/.hermes/desktop-plugins/ameliorer-brouillon` somewhere else, then reopen Hermes |

## Local check without an API key

```bash
python3 -B scripts/doctor.py
python3 -B scripts/doctor.py --json
```

Compare the files expected by this checkout with the installed module and Hermes’ copy of the interface. An `ok` result means they match. It **does not** prove the extension is enabled or the account works. Extra files are not checked. If `HERMES_HOME` is set, make sure it points to the same folder the app uses. A symlink at that root is followed, unlike links to the checked files below it.

Exit `0`: expected files match. `1`: absent or needs attention. `2`: check could not run. JSON omits personal paths, credentials and drafts. For bug reports, share status and codes instead of the installation log.

The button expects the local `default` profile. If the route is missing, it says so and keeps the draft. It will not fall back to another profile or a remote machine. Reconnect the local default profile and retry.

## Update

If the script is interrupted, run the same command again. To abandon an interrupted update, preview `restore` without `--apply` first. New backups record file hashes so changes or missing files can be detected before restoring. Older receipts have no such hashes; the script warns about this. Do not run two installers at once.

Get the newer repository and run step 2 again. Running it twice on the same files changes nothing.

## Undo

```bash
hermes -p default plugins disable ameliorer-brouillon
python3 -B scripts/install.py restore            # look
python3 -B scripts/install.py restore --apply    # do it
```

Then quit and reopen Hermes. `restore` undoes the last install made by the script: the previous folder comes back, or the plugin is removed if there was none. Run it again to go one step further back. If you got a previous version back, enable it again.

What was removed stays in `~/.hermes/backups/prompt-vernier/`. The script never touches `.env`, your configuration or your conversations. The plugin's text-free log (`~/.hermes/plugin-data/ameliorer-brouillon/`) and the drafts the interface keeps in the app's local storage are left in place.

<a id="memory"></a>
## Optional local memory

No settings are required. To opt in, create `~/.hermes/plugin-data/ameliorer-brouillon/` if needed. Create a UTF-8 file named `memory.local.json` there, outside the repository. Fictional example:

```json
{
  "poterie": {"public": "debutant", "support": "papier"},
  "recette": {"mesures": "metriques"}
}
```

In the default profile (`~/.hermes`), type “Explique comment faire sécher la poterie.” and click **✨ Améliorer**. After an accepted rewrite, look for **🧠 Mémoire** and “Repères mémoire : public débutant ; lecture sur papier.” Use **Original** to restore your draft. Add “sans mémoire” to skip cues, the previous rewrite and recent exchanges for that click. Set the file contents to `{}` to disable cues entirely.

- Exactly one topic must match, by whole words, ignoring case and accents. Up to 32 topics (3–48 characters), 8 KiB, two cues per topic. No free-form values.
- Options: `public` → `debutant` or `avance` (audience); `support` → `papier` or `mobile` (medium); `mesures` → `metriques` or `imperiales` (units); `format` → `etapes` or `tableau` (steps or table).
- The button reads settings on each eligible click. Explicit wording can suppress a cue. No cues for commands, protected content or invalid settings. Detection is imperfect: review the draft.
- The file is not bundled, installed or removed by rollback. Never put secrets in it or attach it to bug reports. [Data flow](LIMITS.md).

## Without the script

Copy `ameliorer-brouillon` into `~/.hermes/plugins/`, then continue at `validate`. If a folder of that name exists, first move it **outside** `~/.hermes/plugins/`. To undo, disable, move the folder away and put the old one back.
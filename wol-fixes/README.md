# wol-fixes

Packs for Wars of Liberty: each folder with an `apply_fix.py` changes a WoL folder (data, art, layouts) for a
feature of the DLL, with a backup and a `--restore`. They run from the console (`python apply_fix.py <WoL folder>`,
Python 3.12 or newer) or from Engine Ext Manager ([`tools/modder-tool`](../tools/modder-tool/README.md)), which
downloads them from the release. Each pack's `README.txt` says what it changes and why.

The other folders hold notes, final checks and replies for the WoL team.

## The pack contract

Every pack must work in Engine Ext Manager. `python -I tools/modder-tool/check.py --quick` checks the rules below;
the full run also applies and removes each pack on a scratch copy of the game files.

### The script

- `apply_fix.py <WoL folder> [options]` applies, `--check` says what is applied and changes nothing, `--restore`
  puts the backed-up files back. A folder under `steamapps` is refused unless `--force` is given.
- Its own standard library only. It reads `sys.argv`; it ends with `sys.exit("apply_fix: <message>")` on an error,
  or with exit code 0. (The program runs it in its own process, with `runpy`, its output captured.)
- Before the first write, a backup of every file it changes goes to `<WoL folder>\<name>-backup\` (with a
  `manifest.json` of the files it changed and added), and `--restore` puts them back byte for byte.
- `--check` prints one line per thing it checks, with words such as `applied`, `present`, `missing`,
  `not applied`, or `N of M`; or it exits with 0 only when everything is applied (`"check_exit": true`).
- **`--no-cfg`**, in every script that writes a key to a cfg: with it, the script neither writes nor backs up nor
  restores any cfg file, and `--check` does not report the cfg. The program writes the keys of `pack.json` itself,
  in its own block of `engine-ext.cfg`. Without the flag, the script works as before for console users.

### `pack.json`

```json
{
 "contract": 1,
 "name": "guerrilla",
 "title": "Spanish guerrilla",
 "description": "One line, plain words.",
 "version": "0.10.0",
 "files": ["apply_fix.py", "pack.json", "README.txt"],
 "backup": "guerrilla-backup",
 "no_cfg_flag": true,
 "options": [
  {"name": "nearby", "type": "number", "arg": "--nearby", "default": null, "min": 0, "min_exclusive": true,
   "max": 200, "label": "Nearby radius (metres)", "help": "What it does, in a sentence."}
 ],
 "keys": [{"line": "partisans"}]
}
```

| Field | What it holds |
|---|---|
| `name` | The folder's name. |
| `title`, `description` | What the Packs tab shows. |
| `version` | The release's; `tools/package_packs.py` writes it into the pack zip. |
| `files` | Only what the pack ships: the script, `pack.json`, README and the data it copies. A folder ends with `/`. Screenshots, PSDs and notes stay out. |
| `backup` | The backup folder in the WoL folder: the status reads it. (`trigger-names`: `backup_marker`, a glob of its `.names-orig` copies.) |
| `no_cfg_flag` | `true` when the script takes `--no-cfg`. |
| `options` | The form: `type` is `flag`, `number`, `integer`, `choice` (with `choices`), `text` or `folder`; `arg` is the script's option (`null`: an option of the program only, as a key to add); `default`, `min`, `max`, `min_exclusive`, `requires` (another option), `test_only`, `label`, `help`. |
| `keys` | The cfg lines the pack needs: `line`, `when` (an option that must be on) and `mode`: `single` (one line), `multi` (several lines, as techGadgets) or `merge` (one line for every pack, as turretArc, of which the DLL reads one). |
| `depends`, `conflicts` | Packs whose files it uses (oil-panel uses faith-panel's); packs it cannot be applied with (removed first). |
| `check_exit`, `check_modes`, `status_ignore` | How its `--check` reads: an exit code; the option sets to try (a pack applied in another mode); check lines that are not a failure. |
| `requires_external` | What a console-only pack needs (fonts). |
| `notes`, `check_skip` | A note for the Packs tab; a reason to skip the round trip in `check.py`. |

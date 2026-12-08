# Installed version (every Maltego plan)

For Maltego plans that don't accept custom transform seeds, including the free **Community
Edition**. If Maltego shows *"Seed URL is not from a domain allowed on this Maltego Plan"*, this
is for you. Same searches and credits as the [hosted version](getting-started.md).

You need **Maltego Desktop**, **Python 3.9 or newer** and a **Traced account with API access**.

## 1. Create an API key

Sign in at [traced.sh](https://traced.sh) → **API** ([traced.sh/app/api](https://traced.sh/app/api))
→ create a key. It starts with `sk_`.

## 2. Install the package

The package is **[traced-transform](https://pypi.org/project/traced-transform/)** on PyPI.

Full commands per system (install Python, check, update, uninstall) are also on the site:
**[traced.sh/docs/maltego](https://traced.sh/docs/maltego)**.

<details open>
<summary><b>Windows</b> (PowerShell)</summary>

```powershell
winget install -e --id Python.Python.3.12        # skip if you have Python 3.9+; then reopen PowerShell
py --version                                     # should print 3.9 or newer
py -m pip install traced-transform
py -m traced_transform.local setup
py -m traced_transform.local check              # free: shows "key works" and your credits
```

No winget? Use the installer from [python.org/downloads](https://www.python.org/downloads/) and tick *Add python.exe to PATH*.

Update: `py -m pip install --upgrade traced-transform` · Uninstall:
`py -m pip uninstall -y traced-transform; Remove-Item -Recurse -Force "$env:APPDATA\traced-transform"`
</details>

<details>
<summary><b>macOS</b> (Terminal)</summary>

```bash
brew install python                              # or python.org; skip if you have Python 3.9+
python3 --version
python3 -m venv ~/.transforms
~/.transforms/bin/pip install traced-transform
~/.transforms/bin/traced-transform setup
~/.transforms/bin/traced-transform check
```

The package gets its own folder (`~/.transforms`): macOS blocks `pip install --user` for Homebrew's Python.

Update: `~/.transforms/bin/pip install --upgrade traced-transform` · Uninstall:
`rm -rf ~/.transforms ~/Library/Application\ Support/traced-transform`
</details>

<details>
<summary><b>Linux</b> (terminal)</summary>

```bash
sudo apt update && sudo apt install -y python3 python3-venv   # Fedora: sudo dnf install -y python3 · Arch: sudo pacman -S --needed python
python3 --version
python3 -m venv ~/.transforms
~/.transforms/bin/pip install traced-transform
~/.transforms/bin/traced-transform setup
~/.transforms/bin/traced-transform check
```

Update: `~/.transforms/bin/pip install --upgrade traced-transform` · Uninstall:
`rm -rf ~/.transforms ~/.config/traced-transform`
</details>

After an update, run `setup` again and import the new .mtz. After uninstalling, also delete the
transforms in Maltego (**Transforms → Transform Manager**).

## 3. Connect your account

The `setup` command above does this.

Paste your API key when asked (it isn't shown while you type). The command checks the key and:

- saves it on your computer, readable only by you;
- writes **`Traced - Maltego transforms.mtz`** to your Desktop.

## 4. Import it in Maltego

**Import | Export → Import Config** → choose *Traced - Maltego transforms.mtz* → **Next** until
**Finish**. This adds the transforms, the *Data Breach*, *Stealer Log* and *Online Account*
entities and their icons.

## 5. Run your first transform

1. Drag an **Email Address** onto a new graph and type an address.
2. Right-click it → **Traced** → **To Breaches [Traced]**.
3. Select the breaches that came back → right-click → **To Contents [Traced]**: the values found
   in them, each linked to every breach it appears in, as on your plate. Free: no new search.

A breach with several profiles (or stealer logs from several PCs) opens into one node per profile
under it: run **To Contents** on those too, to see what each one holds.

**In one click:** right-click the email → **Machines** → **To Breaches, full graph [Traced]**. It
runs both steps for you. There's one for each search (To Stealer Logs, To Online Accounts,
Everything).

A source's records are in its **Properties** (and in the **Detail View**), field by field.

The Output window shows *Credits charged* and *Credits left* on every search.

## Good to know

- **12 results per run** by default (Community Edition's limit). With a paid plan, show more:
  run setup again with `--max-results 40` (the most a run draws), then import the new .mtz file.
- **Running the same transform on the same value again within 24 hours is free.**
- **New key**: run the setup command again and paste the new one.
- **Update**: run the update command above, run setup again, import the
  new .mtz file.
- **Uninstall**: delete the transforms in Maltego (Transform Manager); Windows:
  `py -m pip uninstall traced-transform`, macOS / Linux: delete `~/.transforms`. Then
  delete the settings folder (Windows `%APPDATA%\traced-transform`, macOS
  `~/Library/Application Support/traced-transform`, Linux `~/.config/traced-transform`).

Problems: [troubleshooting.md](troubleshooting.md#installed-version).

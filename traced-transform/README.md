# traced-transform

Maltego transforms for traced.sh: right-click an email, username, phone or name in Maltego and
see the data breaches, stealer logs and online accounts it appears in. Works on every Maltego plan,
including the free Community Edition. Searches use your own API key and credits.

```bash
python3 -m venv ~/.transforms
~/.transforms/bin/pip install traced-transform
~/.transforms/bin/traced-transform setup      # asks for your API key, writes a .mtz file to your Desktop
~/.transforms/bin/traced-transform check      # free: checks the key
```

On Windows: `py -m pip install traced-transform`, then `py -m traced_transform.local setup`.

Then in Maltego: Import | Export → Import Config → choose the .mtz file → Finish.

Full guide, transforms and troubleshooting: [github.com/0xtraced/traced-maltego](https://github.com/0xtraced/traced-maltego/blob/main/docs/installed.md).
MIT licensed.

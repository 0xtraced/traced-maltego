# Troubleshooting

Messages appear in Maltego's **Output** window (View → Output, if it's hidden).

## Setting up

**I can't find "Add Transform Seed"**
It's in the **Data Hub**, after all the partner tiles: scroll to the end, or fold the partners
with the **˅** next to *"MALTEGO DATA HUB PARTNERS"*. It isn't *New Local Transform*.

**The Traced transforms don't show when I right-click**
- Check the Traced tile in the Data Hub says *Installed*; if not, click **Install**.
- Click **Update** on the tile to fetch the latest transforms.
- Transforms appear only on supported entities: Email Address, Alias, Phone Number, Person,
  Domain (Stealer Logs) and Data Breach (Breach Page).

**"Seed URL is not from a domain allowed on this Maltego Plan"**
Your Maltego plan doesn't accept custom transform seeds (the free Community Edition and some
entry plans). Use the [installed version](installed.md): it works on every plan.

**"Only HTTPS (SSL/TLS) Transform Servers are allowed"**
The seed URL must start with `https://`. Use `https://maltego.traced.sh/seed`.

## API key

**"Traced did not accept the API key"**
- Copy the key again from [traced.sh/app/api](https://traced.sh/app/api). It starts with `sk_`.
  Paste the key itself, with no spaces.
- The key may be revoked or expired: create a new one.
- To **change the saved key**: **Transforms → Transform Manager → All Transforms** → search
  `Traced` → select a transform → **Traced API key** in the settings panel → paste the new key.

**"Your plan does not include API access"**: API access is part of some plans:
[pricing](https://traced.sh/pricing).

## Searching

**"Not enough credits for this search…"**: the message says what the search costs. Add credits on
your account's billing page.

**"Traced is still searching"**: online accounts are checked live. Run the transform again in a
minute or two: **no new charge**, and you get the rest.

**"Waiting for a free search slot…"**: up to 3 searches run at a time per account. It'll start
by itself in a few seconds.

**"Too many searches at once on your account"**: many long searches are running (in Maltego or
on the website). Wait a minute and run it again.

**"Showing 12 of 18 results"**: raise Maltego's result limit (the slider) and run again. Free.

**"Enter a valid email address"** / **"Enter the phone number in international format"**: fix the
entity's value. Phone numbers need `+` and the country code, e.g. `+14155550123`.

**"This search type is not available"**: this type of search isn't offered right now.

**"This value can't be searched (its owner opted out)"**: the person opted out on Traced. Nothing
is charged.

**Fewer entities than expected**: the graph has the same limits as a plate (at most 15 values of
each kind, the result limit for sources) and the value you searched isn't repeated. Every record
is in the Detail View of its source, with a link to the full report.

## Installed version

**`traced-transform` is not recognized / command not found**
Use the commands for your system in [installed.md](installed.md): Windows runs
`py -m traced_transform.local setup …`; macOS and Linux run `~/.transforms/bin/traced-transform setup …`.

**"error: externally-managed-environment"** (macOS, Linux)
Your system blocks installing into its own Python. Use the `python3 -m venv ~/.transforms …`
commands in [installed.md](installed.md).

**"Not set up yet. Run the setup command…"**
Run `traced-transform setup` and import the .mtz file
it writes.

**"Traced did not accept the API key… run the setup command again"**
Run setup again and paste a working key from [traced.sh/app/api](https://traced.sh/app/api).

**The transforms fail with "Cannot run program" or similar**
Python was moved or reinstalled after setup. Run setup again and import the new .mtz file: it
records where Python is.

**Only 12 results**
Community Edition shows at most 12 per run. On a paid plan, run setup with `--max-results 40` (the
most a run draws) and import the new file. Use **To Contents** on a result to open it.

## Still stuck?

[Open an issue](../../../issues/new/choose) with the transform's name and the Output window's
lines. **Remove your API key and any real people's data first.**

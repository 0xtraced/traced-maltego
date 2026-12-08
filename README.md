<div align="center">

<img src="docs/assets/banner.jpg" alt="One right-click in Maltego: every breach, log and account" width="860">

# Traced for Maltego

**Right-click an email, username, phone or name in Maltego and see the data breaches, info-stealer
logs and online accounts it appears in, then pivot on everything they contain.**

![Maltego](https://img.shields.io/badge/Maltego-Desktop-1e293b)
![Hosted](https://img.shields.io/badge/hosted-paid%20Maltego%20plans-22d3a6)
![Installed](https://img.shields.io/badge/installed-every%20plan%20incl.%20CE-22d3a6)

[Getting started](docs/getting-started.md) ·
[Installed version](docs/installed.md) ·
[Transforms](docs/transforms.md) ·
[FAQ](docs/faq.md) ·
[Troubleshooting](docs/troubleshooting.md) ·
[traced.sh](https://traced.sh)

<img src="docs/assets/demo.gif" alt="Demo in Maltego Desktop: right-click an email, run Everything [Traced], the graph fills in" width="860">

<sub>Full-size video: [docs/assets/demo.mp4](docs/assets/demo.mp4). All data shown is fictional.</sub>

</div>

---

## Two ways to use it

Same transforms, same searches, same credits. Which one depends on **your Maltego plan**:

| | **Hosted** | **Installed (local)** |
|---|---|---|
| Maltego plans | plans that allow custom transform seeds (paid plans) | **every plan**, including the free **Community Edition** |
| You install | nothing: paste one URL | a small package (`pip install traced-transform`) + Python 3.9+ |
| Results | the whole plate graph in one run | the whole graph with a **full graph** machine (or sources first, then **To Contents**, free) |
| Updates | automatic | `pip install --upgrade traced-transform` |

**Not sure?** Try Hosted first. If Maltego says *"Seed URL is not from a domain allowed on this
Maltego Plan"*, your plan doesn't take custom seeds: use Installed.

### Hosted (paid Maltego plans): 2 minutes

1. **Get an API key**: in your Traced account, open **API** ([traced.sh/app/api](https://traced.sh/app/api)) and create a key.
2. **Add the seed** in Maltego Desktop: **Data Hub** → scroll to the end → **+ Add Transform Seed**

   ```
   https://maltego.traced.sh/seed
   ```

   → **OK** → **Install**.
3. **Right-click** an Email Address, Alias, Phone Number or Person → **Traced** → pick a transform.
   Paste your API key the first time and tick *Remember*.

Step by step: [docs/getting-started.md](docs/getting-started.md).

### Installed (every plan, incl. Community Edition): 5 minutes

1. **Get an API key** (as above).
2. **Install** the package from PyPI (Python 3.9 or newer), e.g. on Windows:

   ```powershell
   py -m pip install traced-transform
   ```

3. **Connect your account**: it asks for your API key and writes a Maltego file to your Desktop.

   ```powershell
   py -m traced_transform.local setup
   ```

   On macOS and Linux, steps 2 and 3 are:

   ```bash
   python3 -m venv ~/.transforms
   ~/.transforms/bin/pip install traced-transform
   ~/.transforms/bin/traced-transform setup
   ```

4. **Import** in Maltego: **Import | Export → Import Config** → *Traced - Maltego transforms.mtz* → Finish.
5. **Right-click** an email → **Machines** → **To Breaches, full graph [Traced]**: the search, then
   the values found, linked like on your plate.

Step by step, Windows / macOS / Linux: [docs/installed.md](docs/installed.md).

## What you get

![What a transform draws in the Maltego graph](docs/assets/graph.png)

![Stealer logs: the infected PC, its users and their logins](docs/assets/stealer-logs.jpg)

<sub>Screenshots from Maltego Desktop. All data shown is fictional.</sub>

| Transform | Runs on | Finds |
|---|---|---|
| **To Breaches** | Email · Alias · Phone · Person | breached and leaked databases |
| **To Stealer Logs** | Email · Alias · Phone · Person · Domain | infostealer infections and leaked URL · login · password combos |
| **To Online Accounts** | Email · Alias · Phone · Person | accounts registered on online services (live check) |
| **Everything** | Email · Alias · Phone · Person | all three at once |
| **To Breach Page** | Data Breach | the breach in the free breach directory (free) |
| **To Contents** *(installed)* | Data Breach · Stealer Log · Online Account | what the record holds (free) |

Maltego draws the **same graph as your plate** on the website: the sources, then the **emails,
usernames, phone numbers, names, IP addresses, passwords and addresses** found in them, each
linked to every source it appears in, so shared values stand out as hubs.

Full reference: [docs/transforms.md](docs/transforms.md).

## Costs, clearly

- Searches use **your own** Traced account and credits, at the same prices as the website and API.
- Every run shows the **credits charged** and the **credits left** in Maltego's Output window.
- **Running the same transform on the same value again within 24 hours is free.**
- Raising Maltego's result limit to see more of a search you already ran is free.

## Requirements

- **Maltego Desktop.** Hosted: a plan that allows custom transform seeds. Installed: any plan,
  including the free Community Edition, plus Python 3.9+. Maltego Graph Browser isn't supported.
- A **Traced account with API access** (part of some plans: see [pricing](https://traced.sh/pricing)).

## Source of the installed version

The installed version is open: its full source is in **[traced-transform/](traced-transform/)**,
the same code as the PyPI package. It only talks to the Traced API with your own key; the key stays
in a settings file only you can read. Install from source:

```bash
python3 -m venv ~/.transforms
~/.transforms/bin/pip install ./traced-transform
~/.transforms/bin/traced-transform setup
```

The hosted transform server is a separate service and is not in this repository.

## Use it responsibly

Built for investigations and for checking your own exposure. Follow the law and Traced's terms.
People who opted out on Traced are not searched.

## Help

[Troubleshooting](docs/troubleshooting.md) · [FAQ](docs/faq.md) ·
[Report a problem](../../issues/new/choose) · Security: [SECURITY.md](SECURITY.md) ·
Changes: [CHANGELOG.md](CHANGELOG.md)

## License

MIT: see [LICENSE](LICENSE). The hosted service and your Traced account follow Traced's terms.

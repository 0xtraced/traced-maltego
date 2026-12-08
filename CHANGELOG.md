# Changelog

After an update, click **Update** on the Traced tile in Maltego's Data Hub.

## 1.2.3

- **Installed version 0.1.3**: the Domain → To Stealer Logs transform is removed; domain searches
  aren't offered for now. Run setup again and import the new .mtz file.

## 1.2.2

- **Installed version 0.1.2**:
  - Fixed: on Windows, transforms could fail with an encoding error when a result held a name in
    a non-Latin script or an arrow. The output is now plain ASCII that Maltego reads the same.
  - **To Contents** shows the source's own values first (emails, passwords, usernames…), then
    the profiles / records under it, within the per-run limit: on Community Edition the values
    are no longer cut off by long lists of profiles.
  - Running the same search from several transforms at once (e.g. a machine on many entities)
    charges it once; the others reuse it, free.
  - `--max-results` goes up to 40, the most a run draws.
  - Published on PyPI: `pip install --upgrade traced-transform`.

## 1.2.1

- **Live results (hosted)**: while a search runs (Online checks take minutes), what it has found
  so far is drawn at once and the graph grows as more comes in, like your plate on the site.
- **Installed version 0.1.1**: a **full graph** machine for each search (right-click → Machines)
  draws the whole plate graph in one click: the search, then To Contents on every source.
- **Installed: results in seconds**, not minutes: a run draws what was found in the first seconds
  (up to 20) while the online checks go on; run it again (free) for the rest.
- Lists (several emails, phones…) read like on your plate, not as raw code.
- **One node per record**: a breach with several profiles, or stealer logs from several infected
  PCs, open into one node each under the breach (or the infections), each linked to its own
  emails, usernames, phones, names, IPs… instead of everything merged. Installed: To Contents on
  a breach draws its profiles; To Contents on a profile draws what it holds. The full-graph machine
  does both. Run setup again and import the new .mtz file.
- Each profile / infected PC node is named by its own value first, then its breach:
  `mahdi (Raychat Db)`, so Maltego no longer shortens them all to the same start or merges
  them. Profiles with no name are named by their IP, date or another telling field.
- The full-graph machine's last step runs only on profiles and infected PCs, not again on every
  breach: fewer repeated runs on large graphs.
- Record fields are named like on your plate (*User Id*, *Social Media*, yes / no).
- Every source's records are now its **properties** too (Details → Properties), with a link to
  the full report.

## 1.2.0

- **The same graph as your plate**: Traced builds the graph with the plate's own code, and Maltego
  draws it. One entity per source (all its records together), values linked to every source they
  appear in, passwords and masked email / phone hints as their own entities, logos and profile
  photos, dashed links for deep-search finds.
- The **Detail View** shows a source like the plate's side panel (records field by field) instead
  of notes on the graph.

## 1.1.0

- **Installed version** for every Maltego plan, including the free Community Edition: the
  `traced-transform` package on PyPI (`pip install traced-transform`), a `setup` command and a `.mtz` file to
  import. See [docs/installed.md](docs/installed.md).
- **To Contents** (installed version, free): opens a Data Breach, Stealer Log or Online Account and
  draws what it holds.
- The installed version's source is in [traced-transform/](traced-transform/).
- Docs: the hosted seed needs a Maltego plan that allows custom transform seeds.

## 1.0.0

First release.

- **To Breaches**, **To Stealer Logs**, **To Online Accounts** and **Everything** for Email
  Address, Alias, Phone Number and Person; **To Stealer Logs** for Domain.
- **To Breach Page** (free) on Data Breach entities.
- New entities: Data Breach, Stealer Log, Online Account, with their own icons.
- Pivots to emails, usernames, phone numbers, names, IP addresses, domains and places found in
  each record. Secrets are never turned into entities.
- Credits charged and left on every run; free re-runs for 24 hours.
- Searches queue (3 at a time per account) instead of failing.

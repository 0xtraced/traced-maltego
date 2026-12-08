# Transforms

All transforms are in the **Traced** set and end in `[Traced]`.

## Searches

| Input entity | To Breaches | To Stealer Logs | To Online Accounts | Everything |
|---|:-:|:-:|:-:|:-:|
| Email Address | ✓ | ✓ | ✓ | ✓ |
| Alias (username) | ✓ | ✓ | ✓ | ✓ |
| Phone Number | ✓ | ✓ | ✓ | ✓ |
| Person (name) | ✓ | ✓ | ✓ | ✓ |
| Domain | | ✓ | | |

| Transform | Searches | Typical time |
|---|---|---|
| **To Breaches** | breached and leaked databases | seconds |
| **To Stealer Logs** | infostealer malware logs and leaked URL · login · password combos | seconds |
| **To Online Accounts** | live check of accounts registered on online services | up to a few minutes |
| **Everything** | all three | as long as the slowest |

**Hosted:** while a slow search runs, what it has found so far appears on the graph at once and
keeps growing, like your plate on the website. **Installed:** Maltego shows a local transform's
results only when it ends, so it draws what was found in the first seconds (breaches and stealer
logs are complete by then) while the online checks go on. Run it (or its machine) again a minute
later for the rest: it reads the same search, free.

Each source has its own price, the same as on the website. Everything costs the three together.
Phone numbers work best in international format: `+14155550123`.

## Free

| Input | Transform | Returns |
|---|---|---|
| Data Breach | **To Breach Page** | a URL to the breach in Traced's free breach directory |
| Data Breach · Stealer Log · Online Account | **To Contents** *(installed version)* | the values found in that source, as on your plate |

In the [installed version](installed.md), a search draws the sources only (Maltego's local
transforms link results to the entity you ran them on). Select them and run **To Contents**: each
draws its values, and values shared by several sources merge into one hub, as on your plate. Or
right-click → **Machines** → **To Breaches, full graph [Traced]** (one per search): it runs the
search, then To Contents on every source, so one click draws the whole graph. The hosted version
draws everything in one run.

Every source also carries its records as **properties** (right-click → Details → Properties: `email`,
`password`, `city`… or `#2 email` when it has several), and a **Full report** link.

## What comes back: the same graph as your plate

Traced builds the graph with the same code as the **plates** on the website (your investigation
boards): the value you searched in the centre, the **sources** it was found in, and the **values**
found in them, each linked to every source it appears in. Values shared by several sources become
hubs. Maltego only draws it, so both always show the same thing.

### Sources

| Entity | One per | Example |
|---|---|---|
| **Data Breach** | breached database (all its records together) | `ShopNova 2021` |
| **Stealer Log** | infected computer | `JANE-LAPTOP · 2024-03-11` |
| **Online Account** | site with an account, and each extra profile on it | `github.com` |

- The link says how many records a source holds (`3 records`). A source found only through
  deep search hangs off a **dashed** link labelled `deep search`.
- Accounts show the site's **logo**, or the **profile photo** when there is one, as on the plate.
- Click one: the **Detail View** shows it like the plate's side panel: the photo, then its records
  field by field (the first 12; a link opens the full report on the website).

### Values

| Found | Becomes |
|---|---|
| emails | Email Address |
| usernames, logins | Alias |
| phone numbers | Phone Number |
| names | Person |
| IP addresses | IPv4 / IPv6 Address |
| passwords | **Password** (masked where the website masks secrets) |
| addresses (street, city, region, country) | Location |
| masked emails / phones a site reveals (`mo****@g****.com`) | **Hint Email** / **Hint Phone** |

- The value you searched isn't added again.
- At most 15 values of each kind, the most shared first (the same limits as a plate).

## Limits and re-runs

- **Result limit** (Maltego's slider, default 12): how many sources are drawn, shared between
  databases and online accounts like on a plate. When more was found, the Output window says so.
- **Free re-run**: the same transform on the same value within 24 hours reads the earlier search.
- **Still searching**: after a while a transform shows what's found so far and says to run it
  again: no new charge.
- **Many at once**: up to 3 searches run at a time per account; the rest wait their turn.

## Messages

| Output window | Meaning |
|---|---|
| Credits charged: N · Credits left: N | the cost and your balance |
| Read your earlier search of this value again: no new charge | a free re-run |
| Waiting for a free search slot… | other searches of yours are running; this one is next |
| Nothing found. | the search ran and found nothing |
| This value can't be searched (its owner opted out). | an opt-out; nothing is charged |

Errors: [troubleshooting.md](troubleshooting.md).

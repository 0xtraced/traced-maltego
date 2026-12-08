# FAQ

**Hosted or installed: which should I use?**
Hosted, if your Maltego plan accepts custom transform seeds: nothing to install, automatic
updates. Installed if it doesn't (free Community Edition and some entry plans): a small package on
your computer. Same transforms, same credits. See the [README](../README.md#two-ways-to-use-it).

**Do I need to install anything?**
Hosted: no, add the seed URL in Maltego Desktop. Installed: a small Python package, see
[installed.md](installed.md).

**Does it cost Maltego credits?**
No. Searches use your **Traced** credits, at the same prices as the website and the API.

**How do I know what a run cost?**
Every run writes *Credits charged* and *Credits left* to Maltego's Output window.

**Will I pay twice if I run the same transform again?**
No. The same transform on the same value within 24 hours reads the earlier search for free. That
also works for raising the result limit, and for picking up the rest of a slow online check.

**Does it work in Maltego Graph Browser?**
Not yet. Graph Browser can't store an API key setting. Use Maltego Desktop.

**Does it work with the free Maltego Community Edition?**
Yes, with the [installed version](installed.md). Community Edition doesn't accept custom
transform seeds, so the hosted version won't install there.

**What happens to my API key?**
Hosted: Maltego stores it on your computer and sends it with each Traced transform run. Traced's
transform server uses it only to run your search and doesn't log or store it. Installed: it's
saved in a settings file on your computer that only your user can read, and sent only to
traced.sh.

**Does Maltego contact other sites when it shows results?**
Yes: site icons and profile photos are loaded by Maltego from where they are hosted (icons from
Google's favicon service). Those sites see your IP address, not the value you searched. Turn off
image loading in Maltego if that matters for your investigation.

**Are the searched values stored?**
Your searches are in your Traced account's search history, like any search on the website. The
transform server doesn't log them.

**Are passwords shown as entities?**
Yes, as on your plate: each leaked password is a **Password** entity linked to every source it
was found in, so reuse stands out. Where the website masks secrets, they are masked in Maltego too.

**Can I search IP addresses or domains for breaches?**
IP addresses: no. Domains: **To Stealer Logs** finds infected computers with saved logins for
the domain.

**Is the transform server open source?**
No. This repository holds the documentation, support and the installed version's package.

**I run a Traced-powered site under my own brand. Can my users use Maltego?**
Contact Traced: a branded transform server can be set up for your site.

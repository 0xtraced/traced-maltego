# Security

## Reporting a vulnerability

Please **don't open a public issue** for security problems. Email **security@traced.sh** with
"Security: Maltego" in the subject, what you found, and how to reproduce it. We'll answer as soon
as we can.

## Your API key

- Your key is stored by Maltego on your computer and sent only to Traced's transform server, over
  HTTPS.
- The transform server uses it to run your search and doesn't log or store it.
- If a key may have leaked, **revoke it** at [traced.sh/app/api](https://traced.sh/app/api) and
  create a new one.
- **Installed version**: the key is saved in a settings file on your computer
  (`settings.json` in the `traced-transform` folder of your user's app data), readable only by
  your user, and sent only to traced.sh over HTTPS. Running setup again replaces it; deleting
  that folder removes it.
- Never paste your key into an issue, a screenshot or a shared graph.

## Data

- Results are drawn as on your plate on the website: passwords appear as entities, masked
  wherever the website masks secrets.
- Site icons and profile photos on result entities are loaded by Maltego from the sites that
  host them (icons from Google's favicon service). Those sites see your IP address, not what you
  searched. Turn off image loading in Maltego if that matters for your investigation.
- Remember that Maltego graphs you save or share contain the results. Handle them as sensitive.

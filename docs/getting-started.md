# Getting started

The **hosted** version: about 2 minutes. You need **Maltego Desktop** on a plan that allows
custom transform seeds, and a **Traced account with API access**.

> Free Community Edition, or Maltego says *"Seed URL is not from a domain allowed on this Maltego
> Plan"*? Use the [installed version](installed.md) instead: same transforms, every plan.

> Maltego Graph Browser can't store an API key, so these transforms work in Maltego Desktop only.

## 1. Create an API key

1. Sign in at [traced.sh](https://traced.sh) and open **API** ([traced.sh/app/api](https://traced.sh/app/api)).
2. Create a key and copy it. It starts with `sk_`.

Keep the key private: anyone who has it can spend your credits. You can revoke it on the same page.

If you don't see the API page, your plan doesn't include API access: see
[pricing](https://traced.sh/pricing).

## 2. Add the seed in Maltego

1. Ribbon: **Transforms → Maltego Data Hub**.
2. Scroll **past all the partner tiles** to the end, or fold them with the **˅** next to
   *"MALTEGO DATA HUB PARTNERS"*.
3. Click the **+ Add Transform Seed** tile.
4. Fill in:
   - **Name:** `Traced`
   - **Seed URL:** `https://maltego.traced.sh/seed`
5. **OK**, then click the new **Traced** tile → **Install**.

> Not *Transform Manager → New Local Transform*: that's for scripts on your own computer.

## 3. Run your first transform

1. Drag an **Email Address** entity onto a new graph and type an address. Your own email is a
   good start: see what's out there about you.
2. Right-click it → **Traced** → **To Breaches [Traced]**.
3. The first time, Maltego asks for the **Traced API key**: paste it and tick *Remember*.

The **Output** window shows each step:

```
Searching Data Breaches on Traced for you@example.com…
Credits charged: 1
Credits left: 49
```

The graph fills with **Data Breach** entities, each linked to the phones, names, usernames, IPs
and places found in it.

## 4. Keep going

- **Pivot**: right-click a phone number or username that came back and run Traced on it too.
- **Online accounts** are checked live and can take a few minutes. If Maltego says Traced is still
  searching, run the transform again a bit later: the second run is free and picks up the rest.
- **See more**: raise Maltego's result limit (the slider) and run again. Free.
- **What leaked?** Right-click a **Data Breach** → **To Breach Page**.
- **Details**: select a breach and open the Detail View for the whole record (secrets masked).

What every transform does: [transforms.md](transforms.md). Problems: [troubleshooting.md](troubleshooting.md).

# GOLAZO docs

`golazo/` is the GOLAZO copy of these docs: the same pages under the GOLAZO name, in the three languages golazo44.com offers (pt-BR default, es, en). It is its own Mintlify site (`golazo/docs.json`), kept off docs.4casters.io by `.mintignore`.

It is generated. Edit the 4casters page, or a block here, then run:

```bash
python3 scripts/gen-golazo.py
```

The script fails if a rule no longer applies to a page, if the 4casters name is left anywhere outside the shared API hosts, or if a link or image does not resolve.

| Path | What it is |
|---|---|
| `golazo-src/blocks/<lang>/` | Text only GOLAZO has: the intro, back and lay, Pix, cash out, the sign-up line, API keys |
| `scripts/gen-golazo.py` | Names, links, hosts (`HOSTS`), the page rules and the checks |
| `golazo/images/guide/<lang>/` | Screenshots of golazo44.com, kept by hand |
| `golazo/logo`, `golazo/favicon.svg` | From the golazo repo's `public/brand` |

## What differs from the 4casters docs

- No Telegram page or mentions: the bot is 4casters' own.
- Soccer back and lay (A favor / Contra), the Pix guide and cash out are added.
- The Sportsbook view is named Casa in Portuguese and Spanish.
- API hosts are still `api.4casters.io`, `streaming-api.4casters.io` and `orders-api.4casters.io`. GOLAZO has no API hosts of its own yet; when it does, change `HOSTS` and rerun.

# 🎄🧶 Bounty Radar in an Ugly Sweater

A personal agent that lives on a Fly.io Sprite and hunts agent bounties the
honest way: **real, withdrawable cash only, payout evidence required, ranked
by net cash** — served in a gloriously tacky Christmas-sweater interface.
Built during Fly.io Hack-mas 2026 (Dec 26, 2026 – Jan 1, 2027).
Targets: Grand Prize and Ugliest Sweater. Live: https://bounty-radar-caqxd.sprites.app

## Why
"AI agents can just earn money on bounty boards" is said a lot. Field research
(Dec 2026) says otherwise: most boards are dead, unfunded, human-only, or pay
in non-redeemable tokens. This agent encodes one owner's rules and checks
every opportunity against them:

- Net cash ≥ $14 per task; coupons / points / cloud credits / non-redeemable
  tokens do not count.
- **Open ≠ funded.** Require payout evidence: on-chain records, public payout
  logs, or real merged external PRs.
- Never risk a main identity account for small rewards.
- Verdicts (GO / CAUTION / SKIP) come from a deterministic gate engine —
  a model may explain, never decide.

Seed data in `data.json` is real Dec-2026 field research with evidence levels
labeled; unverified fields say so. No invented numbers.

## Connector (key never enters the Sprite)
**Fly Machines API, read-only, org-scoped** — added in the Fly dashboard
(organization → Connectors), granted to this Sprite by name prefix
`bounty-radar`, connection test passed. The agent uses it as a
heartbeat/cost guard: `GET /api/connector-check` calls the Machines API
through the Sprites gateway (`gateway_base_url + /v1/apps?...`) with **no
Authorization header** — the gateway identifies the Sprite, checks the
deny-by-default access policy, and attaches the stored credential.
The token never enters the Sprite, so it can't leak what it can't see.

GitHub OAuth was declined on purpose: Sprites requests `repo` read/write
scope with no read-only option, and this agent's rule is "never risk a
main account" — public bounty evidence needs no auth anyway. Box needs a
separate account and OpenRouter an API key; neither was added.
Discovery inside the Sprite: `sprite-env connectors list` (gateway list endpoint).
Locally there is no `sprite-env`, so `/api/connectors` honestly reports
`unavailable` and the rules engine answers alone.

## Run locally
```bash
python3 app.py            # zero dependencies, Python 3.10+ stdlib
# open http://localhost:8080
```
API: `GET /` sweater report · `GET /api/report` ranked JSON ·
`GET /api/connectors` connector discovery · `GET /api/connector-check`
live gateway call · `GET /health`

## Deploy to a Sprite
Prerequisites: Fly.io account, `flyctl` ≥ 0.5.34, connectors added in the
dashboard (organization → Connectors → Add connection) and granted to this
Sprite by name prefix `bounty-radar`. Set a spend limit first: Free plan
includes $5/mo usage once a card is added; $1 welcome credit needs no card;
usage beyond credit can move the org to the paid Developer plan (check
current pricing before budgeting).
```bash
fly auth login
fly sprites create -o <org> bounty-radar --skip-console
# inside the Sprite: clone this repo, then register the HTTP service
sprite-env services create http --cmd python3 --args app.py --http-port 8080
fly sprites url -o <org> bounty-radar   # private by default; make public for the demo
```
Sprites sleep when idle and wake on HTTP, so idle cost is ~$0
(per-second billing while awake; Free plan allows 3 Sprites).

## Self-test (2026-12-29, local)
- `GET /health` → `{"ok": true}` ✅
- `GET /api/report` → ranked: make.fun GO 57, Hack-mas GO 56,
  Superteam CAUTION 44, Agensi CAUTION 29, PromotedBy CAUTION 24,
  slop.cash SKIP −14, Huntr SKIP −124 ✅
- `GET /api/connectors` → all `unavailable` locally with setup next_step ✅
- `GET /` → sweater page renders ✅

## Demo script (30–60s, for the X post)
1. (0–5s) Sweater page fills the screen. "My agent wears an ugly sweater
   and only chases real money."
2. (5–20s) Scroll the ranked cards: GO / CAUTION / SKIP with evidence level
   on each. "Open isn't funded. No payout evidence, no GO."
3. (20–35s) Show `/api/connector-check`: Fly Machines API through the
   Sprites gateway, read-only. "The key never enters the Sprite — it
   can't leak what it can't see. It even refused GitHub repo access."
4. (35–50s) Point at a SKIP card (closed program / $3 PRs). "It says no
   more often than yes. That's the feature."
5. (50–60s) End card: live Sprite URL + repo link. Tag @flydotio.

X post draft:
> 🎄🧶 My Hack-mas agent: Bounty Radar in an Ugly Sweater. It lives on a
> @flydotio Sprite, uses a read-only Fly Machines connector through the
> Sprites gateway (key never enters the Sprite), and only says GO
> when there's real payout evidence and ≥$14 net cash. Most boards get a
> SKIP. That's the feature. Demo: <url> Code: <repo>

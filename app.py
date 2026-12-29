#!/usr/bin/env python3
"""Bounty Radar in an Ugly Sweater — a personal agent for Fly.io Hack-mas 2026.

Lives on a Sprite, scans agent bounty boards, verifies real payout evidence,
ranks by net cash against the owner's rules, and serves a gloriously tacky
Christmas-sweater daily report.

Zero dependencies: Python 3.10+ standard library only.
Connector (Sprites gateway, key never enters the Sprite):
  - Fly Machines API (read-only, org-scoped): the agent's heartbeat/cost
    guard — it checks its own Fly org through the gateway with no token
    in the Sprite. GET /api/connector-check proves it live.
  - GitHub OAuth was declined on purpose: Sprites requests repo read/write
    scope with no read-only option, and this agent's rule is "never risk a
    main account". Public bounty evidence needs no auth anyway.
Discovery: `sprite-env connectors list --json` inside the Sprite.
Locally there is no sprite-env, so connectors report "unavailable" and the
deterministic rules engine answers. No fake data, ever.
"""
import json, os, shutil, subprocess, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
DATA = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
PORT = int(os.environ.get("PORT", "8080"))

def score(o):
    """Deterministic gate engine. Verdict never depends on a model."""
    s = 0
    ev = o["evidence_level"]
    s += {"verified-onchain": 40, "verified-official": 40, "verified-public-record": 35,
          "platform-record": 20, "verified-rules-weak-sales": 15,
          "verified-onchain-shrinking": 10, "verified-closed": -100}.get(ev, 0)
    if o["net_cash_usd"] >= DATA["owner_rules"]["min_net_cash_usd"]:
        s += 30
    if o["net_cash_usd"] >= 300:
        s += 10
    s -= 8 * len(o["blockers"])
    return s

def report():
    rows = sorted(DATA["opportunities"], key=score, reverse=True)
    return {"owner_rules": DATA["owner_rules"], "source": DATA["generated_from"],
            "ranked": [{**o, "score": score(o)} for o in rows]}

def _connections():
    # Gateway discovery endpoint, reachable only from inside a Sprite.
    try:
        with urllib.request.urlopen(
                "http://sprite.internal/v1/gateway/list", timeout=10) as resp:
            return json.loads(resp.read().decode()).get("connections", [])
    except Exception:
        return None

def connector_status():
    conns = _connections()
    if conns is None:
        return {"match": "unavailable",
                "next_step": "Run inside a Sprite with a connector granted by name prefix."}
    return {"match": "connected" if conns else "none",
            "connections": [{"display_name": c.get("display_name"),
                             "description": c.get("description"),
                             "gateway_base_url": c.get("gateway_base_url")}
                            for c in conns]}

def connector_check():
    """Actually use the connector: read-only Machines API call via gateway.
    No Authorization header — the gateway identifies this Sprite and
    attaches the org credential it holds. The key never enters here."""
    conns = _connections() or []
    if not conns:
        return {"ok": False, "detail": "no connector granted to this Sprite"}
    c = conns[0]
    url = c["gateway_base_url"] + "/v1/apps?org_slug=ming-zhong-551"
    try:
        with urllib.request.urlopen(url, timeout=15) as resp:
            body = json.loads(resp.read().decode())
        apps = body if isinstance(body, list) else body.get("apps", [])
        return {"ok": True, "connector": c.get("display_name"),
                "via": "sprites gateway, no token in sprite",
                "machines_api_status": 200, "apps_visible": len(apps)}
    except Exception as e:
        return {"ok": False, "connector": c.get("display_name"),
                "detail": str(e)}

PAGE = """<!doctype html><html><head><meta charset=utf-8>
<title>🎄 Bounty Radar in an Ugly Sweater 🧶</title><style>
body{background:repeating-linear-gradient(45deg,#7a0c0c 0 40px,#0c5a2a 40px 80px);
font-family:Georgia,serif;color:#fff8dc;margin:0;padding:24px;text-align:center}
h1{font-size:44px;text-shadow:3px 3px #000;letter-spacing:2px}
.sub{font-size:19px;background:#0008;display:inline-block;padding:6px 18px;border-radius:20px}
.card{background:#fff8dc;color:#333;max-width:820px;margin:18px auto;padding:16px 22px;
border:6px dashed #c00;border-radius:18px;text-align:left;box-shadow:8px 8px #0006}
.go{border-color:#0a0}.skip{opacity:.75;border-color:#666}
.badge{float:right;font-weight:bold;padding:4px 14px;border-radius:14px;color:#fff}
.GO{background:#0a0}.CAUTION{background:#e80}.SKIP{background:#666}
small{color:#555} .blink{animation:b 1s steps(2) infinite}@keyframes b{50%{opacity:.2}}
</style></head><body>
<h1>🎄🧶 BOUNTY RADAR 🧶🎄</h1>
<div class=sub>✨ in an <b>UGLY SWEATER</b> ✨ a personal agent that only chases
<b>real, withdrawable cash</b> — with payout evidence, or it doesn't count 🎅</div>
<p class=blink>★ ☆ ★ ☆ ★ ☆ ★ ☆ ★</p><div id=rows>knitting…</div>
<p><small>Rules: net cash ≥ $14 · coupons/points/non-redeemable tokens don't count ·
open ≠ funded · never risk a main account. Connectors: <span id=conn>…</span></small></p>
<script>
fetch('/api/report').then(r=>r.json()).then(d=>{
 document.getElementById('rows').innerHTML=d.ranked.map(o=>
 `<div class="card ${o.verdict.toLowerCase()}"><span class="badge ${o.verdict}">${o.verdict} · ${o.score}</span>
  <h2>🎁 ${o.name}</h2><p><b>${o.prize}</b></p>
  <p>🧾 Evidence (${o.evidence_level}): ${o.payout_evidence}</p>
  <p>👥 Crowding: ${o.crowding}</p>
  <p>🚧 Blockers: ${o.blockers.join('; ')||'none'}</p></div>`).join('')});
fetch('/api/connectors').then(r=>r.json()).then(d=>{
 document.getElementById('conn').textContent=
  d.match+(d.connections? ' ('+d.connections.map(c=>c.display_name).join(', ')+')':'')});
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def _send(self, body, ctype="application/json"):
        b = body.encode() if isinstance(body, str) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(200); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == "/": self._send(PAGE, "text/html; charset=utf-8")
        elif self.path == "/api/report": self._send(report())
        elif self.path == "/api/connectors": self._send(connector_status())
        elif self.path == "/api/connector-check": self._send(connector_check())
        elif self.path == "/health": self._send({"ok": True})
        else: self.send_response(404); self.end_headers()
    def log_message(self, *a): pass

if __name__ == "__main__":
    print(f"Bounty Radar knitting on :{PORT}")
    HTTPServer(("0.0.0.0", PORT), H).serve_forever()

"""Zero-dependency static HTML audit dashboard & Markdown proof generator."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any


def _esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def render_dashboard_html(bundle: dict[str, Any], verification: dict[str, Any]) -> str:
    """Render a self-contained zero-dependency HTML5 Subtensor audit dashboard."""
    endpoints = bundle.get("endpoints") or []
    subnets = bundle.get("subnets") or []
    digest = bundle.get("canonical_digest", "")
    captured = bundle.get("captured_at_utc", "unknown")
    is_valid = bool(verification.get("valid"))

    ep_rows = []
    for ep in endpoints:
        status_badge = (
            '<span class="badge ok">ONLINE</span>'
            if ep.get("reachable")
            else '<span class="badge err">OFFLINE</span>'
        )
        ep_rows.append(
            "<tr>"
            f"<td>{_esc(ep.get('endpoint_name', ep.get('url')))}</td>"
            f"<td>{_esc(ep.get('network', '-'))}</td>"
            f"<td><code>{_esc(ep.get('url', '-'))}</code></td>"
            f"<td>{status_badge}</td>"
            f"<td>{_esc(ep.get('block_number', '-'))}</td>"
            f"<td>{_esc(ep.get('peers', '-'))}</td>"
            f"<td>{_esc(ep.get('latency_ms', '-'))} ms</td>"
            f"<td><code>{_esc(ep.get('node_version', '-'))}</code></td>"
            "</tr>"
        )

    subnet_cards = []
    for idx, sub in enumerate(subnets):
        audit = sub.get("audit") or {}
        metrics = audit.get("metrics") or {}
        anomalies = audit.get("anomalies") or []
        score = int(audit.get("health_score", 0))
        score_cls = "ok" if score >= 85 else ("warn" if score >= 65 else "err")

        anomaly_items = (
            "".join(
                f"<li><span class='badge {_esc(a.get('severity'))}'>{_esc(a.get('severity', '').upper())}</span> "
                f"<strong>{_esc(a.get('code'))}</strong>: {_esc(a.get('message'))}</li>"
                for a in anomalies
            )
            if anomalies
            else "<li class='muted'>No consensus or concentration anomalies detected.</li>"
        )

        top_miners = "".join(
            f"<tr><td>#{_esc(m['uid'])}</td><td><code>{_esc(str(m['hotkey'])[:14])}...</code></td>"
            f"<td>{_esc(m['incentive'])}</td><td>{_esc(m['trust'])}</td>"
            f"<td>{'active' if m['active'] else 'idle'}</td></tr>"
            for m in (audit.get("top_miners") or [])
        )

        subnet_cards.append(
            f"""
            <article class="card subnet-card" data-network="{_esc(sub.get('network'))}">
              <div class="card-head">
                <div>
                  <span class="pill">{_esc(str(sub.get('network', '')).upper())} · SN{_esc(sub.get('netuid'))}</span>
                  <h3>{_esc(audit.get('subnet_name') or f"Subnet {sub.get('netuid')}")} ({_esc(audit.get('token_symbol') or 'α')})</h3>
                  <p class="muted">Block #{_esc(sub.get('block_number'))} · Tempo {_esc(metrics.get('tempo'))} · Moving Price {_esc(metrics.get('moving_price'))}</p>
                </div>
                <div class="score {score_cls}">
                  <div class="score-num">{score}</div>
                  <div class="score-lbl">Health</div>
                </div>
              </div>
              <div class="kpis">
                <div><span>Neurons</span><strong>{_esc(metrics.get('active_neurons'))}/{_esc(metrics.get('total_neurons'))}</strong></div>
                <div><span>Val Permits</span><strong>{_esc(metrics.get('validator_permits'))} ({_esc(metrics.get('validators_with_revealed_weights'))} weights)</strong></div>
                <div><span>TAO Reserve</span><strong>{_esc(metrics.get('tao_in'))} τ</strong></div>
                <div><span>Incentive Gini</span><strong>{_esc(metrics.get('incentive_gini'))}</strong></div>
                <div><span>Top-1 Stake</span><strong>{_esc(round(float(metrics.get('top1_stake_share', 0)) * 100, 2))}%</strong></div>
                <div><span>Commit-Reveal</span><strong>{'ON' if metrics.get('commit_reveal_weights_enabled') else 'OFF'}</strong></div>
              </div>
              <h4>Consensus &amp; Telemetry Findings</h4>
              <ul class="anomalies">{anomaly_items}</ul>
              <h4>Top Miners by Incentive</h4>
              <table class="mini-table">
                <thead><tr><th>UID</th><th>Hotkey</th><th>Incentive</th><th>Trust</th><th>State</th></tr></thead>
                <tbody>{top_miners or '<tr><td colspan="5" class="muted">No miner rows</td></tr>'}</tbody>
              </table>
            </article>
            """
        )

    compact_summary = json.dumps(
        {
            "schema_version": bundle.get("schema_version"),
            "captured_at_utc": captured,
            "canonical_digest": digest,
            "verification": verification,
            "endpoints": endpoints,
            "subnets": [
                {
                    "network": s.get("network"),
                    "netuid": s.get("netuid"),
                    "block_number": s.get("block_number"),
                    "audit": s.get("audit"),
                }
                for s in subnets
            ],
        },
        ensure_ascii=False,
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>TaoPulse Audit — Read-Only Bittensor Subtensor Observatory</title>
  <style>
    :root {{
      --bg: #070b12; --card: #0f1724; --border: #1f2b3d; --text: #e5edf7;
      --muted: #8fa3bf; --accent: #38bdf8; --ok: #22c55e; --warn: #f59e0b; --err: #ef4444;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background: var(--bg); color: var(--text); line-height: 1.5; }}
    .wrap {{ max-width: 1180px; margin: 0 auto; padding: 28px 20px 64px; }}
    header {{ display: flex; flex-wrap: wrap; justify-content: space-between; gap: 16px; align-items: center; border-bottom: 1px solid var(--border); padding-bottom: 20px; margin-bottom: 24px; }}
    h1 {{ margin: 0; font-size: 1.7rem; letter-spacing: -0.02em; }}
    .subtitle {{ margin: 4px 0 0; color: var(--muted); font-size: 0.95rem; }}
    .seal {{ background: #0c192b; border: 1px solid var(--border); border-radius: 10px; padding: 10px 14px; font-size: 0.85rem; }}
    .seal code {{ color: var(--accent); word-break: break-all; }}
    .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.72rem; font-weight: 700; letter-spacing: 0.04em; }}
    .badge.ok {{ background: rgba(34,197,94,.16); color: var(--ok); }}
    .badge.warn, .badge.medium {{ background: rgba(245,158,11,.16); color: var(--warn); }}
    .badge.err, .badge.high {{ background: rgba(239,68,68,.18); color: var(--err); }}
    .pill {{ display: inline-block; font-size: 0.75rem; color: var(--accent); background: rgba(56,189,248,.12); padding: 2px 9px; border-radius: 6px; font-weight: 600; }}
    .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 18px; margin-bottom: 18px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 18px; }}
    .card-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; }}
    .card-head h3 {{ margin: 6px 0 2px; }}
    .score {{ text-align: center; min-width: 68px; padding: 8px 10px; border-radius: 10px; border: 1px solid var(--border); }}
    .score.ok {{ border-color: rgba(34,197,94,.5); color: var(--ok); }}
    .score.warn {{ border-color: rgba(245,158,11,.5); color: var(--warn); }}
    .score.err {{ border-color: rgba(239,68,68,.5); color: var(--err); }}
    .score-num {{ font-size: 1.4rem; font-weight: 800; line-height: 1.1; }}
    .score-lbl {{ font-size: 0.7rem; text-transform: uppercase; color: var(--muted); }}
    .kpis {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin: 14px 0; padding: 12px; background: #0a101b; border-radius: 8px; border: 1px solid var(--border); }}
    .kpis span {{ display: block; font-size: 0.75rem; color: var(--muted); }}
    .kpis strong {{ font-size: 0.95rem; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; }}
    th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); }}
    th {{ color: var(--muted); font-weight: 600; font-size: 0.78rem; text-transform: uppercase; }}
    .anomalies {{ margin: 8px 0 14px; padding-left: 18px; font-size: 0.88rem; }}
    .anomalies li {{ margin-bottom: 6px; }}
    .muted {{ color: var(--muted); }}
    .controls {{ display: flex; gap: 10px; align-items: center; margin-bottom: 16px; flex-wrap: wrap; }}
    button {{ background: #132136; color: var(--text); border: 1px solid var(--border); padding: 7px 14px; border-radius: 8px; cursor: pointer; font-weight: 600; }}
    button.active {{ border-color: var(--accent); color: var(--accent); }}
    pre {{ background: #05080f; border: 1px solid var(--border); padding: 14px; border-radius: 10px; overflow: auto; max-height: 320px; font-size: 0.8rem; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>TaoPulse Audit — Bittensor Subtensor Read-Only Observatory</h1>
        <p class="subtitle">Zero-TAO ($0.00) pure-Python SCALE metagraph decoder, consensus anomaly detector &amp; deterministic replay proof</p>
      </div>
      <div class="seal">
        <div>Replay Audit: <span class="badge {'ok' if is_valid else 'err'}">{'VERIFIED' if is_valid else 'FAILED'}</span> · Captured <strong>{_esc(captured)}</strong></div>
        <div>SHA-256: <code>{_esc(digest)}</code></div>
      </div>
    </header>

    <section class="card">
      <h2>Public Subtensor JSON-RPC Probe</h2>
      <div style="overflow-x:auto">
        <table>
          <thead><tr><th>Endpoint</th><th>Network</th><th>URL</th><th>Status</th><th>Block</th><th>Peers</th><th>Latency</th><th>Node Version</th></tr></thead>
          <tbody>{''.join(ep_rows)}</tbody>
        </table>
      </div>
    </section>

    <div class="controls">
      <strong>Filter Network:</strong>
      <button class="active" data-filter="all">All ({len(subnets)})</button>
      <button data-filter="testnet">Testnet</button>
      <button data-filter="finney">Finney Mainnet</button>
      <a href="./live_subnet_snapshot.json" style="margin-left:auto;color:var(--accent);font-size:0.88rem;">Download Full Replay Snapshot JSON</a>
    </div>

    <section class="grid" id="subnet-grid">
      {''.join(subnet_cards)}
    </section>

    <section class="card">
      <h2>Deterministic Audit Summary Payload</h2>
      <pre id="raw-json">{_esc(json.dumps(json.loads(compact_summary), indent=2, ensure_ascii=False))}</pre>
    </section>
  </div>
  <script>
    const buttons = document.querySelectorAll('button[data-filter]');
    const cards = document.querySelectorAll('.subnet-card');
    buttons.forEach(btn => btn.addEventListener('click', () => {{
      buttons.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const net = btn.dataset.filter;
      cards.forEach(c => {{
        c.style.display = (net === 'all' || c.dataset.network === net) ? '' : 'none';
      }});
    }}));
  </script>
</body>
</html>
"""


def render_live_proof_markdown(bundle: dict[str, Any], verification: dict[str, Any]) -> str:
    """Render Markdown proof report summarizing live read-only Bittensor RPC captures."""
    lines = [
        "# Live Bittensor Testnet & Finney Read-Only Audit Proof",
        "",
        f"> **Captured At (UTC)**: `{bundle.get('captured_at_utc')}`  ",
        f"> **Schema Version**: `{bundle.get('schema_version')}`  ",
        f"> **Read-Only Mode**: `{bundle.get('read_only_mode')}` (`zero_tao_spent = {bundle.get('zero_tao_spent')}`)  ",
        f"> **Deterministic Replay Verified**: `{verification.get('valid')}`  ",
        f"> **Canonical SHA-256 Digest**: `{bundle.get('canonical_digest')}`",
        "",
        "## 1. Public Subtensor JSON-RPC Endpoints Probed",
        "",
        "| Endpoint | Network | URL | Reachable | Block Height | Peers | Latency | Node Version |",
        "|---|---|---|---|---:|---:|---:|---|",
    ]
    for ep in bundle.get("endpoints") or []:
        lines.append(
            f"| `{ep.get('endpoint_name', '-')}` | `{ep.get('network', '-')}` | "
            f"`{ep.get('url', '-')}` | `{ep.get('reachable')}` | "
            f"`{ep.get('block_number', '-')}` | `{ep.get('peers', '-')}` | "
            f"`{ep.get('latency_ms', '-')} ms` | `{ep.get('node_version', '-')}` |"
        )

    lines.extend(
        [
            "",
            "## 2. Audited Subnets & Consensus Anomaly Summary",
            "",
            "| Network | NetUID | Name | Block | Health Score | Active / Total | Validators (Weights) | TAO Reserve | Incentive Gini | Top-1 Stake | Commit-Reveal |",
            "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for sub in bundle.get("subnets") or []:
        audit = sub.get("audit") or {}
        m = audit.get("metrics") or {}
        lines.append(
            f"| `{sub.get('network')}` | `{sub.get('netuid')}` | `{audit.get('subnet_name')}` | "
            f"`{sub.get('block_number')}` | `{audit.get('health_score')}/100` | "
            f"`{m.get('active_neurons')}/{m.get('total_neurons')}` | "
            f"`{m.get('validator_permits')} ({m.get('validators_with_revealed_weights')})` | "
            f"`{m.get('tao_in')} τ` | `{m.get('incentive_gini')}` | "
            f"`{round(float(m.get('top1_stake_share', 0)) * 100, 2)}%` | "
            f"`{m.get('commit_reveal_weights_enabled')}` |"
        )

    lines.extend(["", "## 3. Detected Findings per Subnet", ""])
    for sub in bundle.get("subnets") or []:
        audit = sub.get("audit") or {}
        anomalies = audit.get("anomalies") or []
        lines.append(f"### `{sub.get('network')}` NetUID `{sub.get('netuid')}` (`{audit.get('subnet_name')}`)")
        if not anomalies:
            lines.append("- `PASS`: No consensus or concentration anomalies detected.")
        else:
            for item in anomalies:
                lines.append(
                    f"- **[{str(item.get('severity', '')).upper()}] `{item.get('code')}`**: {item.get('message')}"
                )
        lines.append("")

    lines.extend(
        [
            "## 4. Reproduce Offline Verification",
            "",
            "```bash",
            "python -m taopulse_audit audit --snapshot docs/live_subnet_snapshot.json --strict",
            "```",
        ]
    )
    return "\n".join(lines) + "\n"


def write_dashboard_artifacts(
    bundle: dict[str, Any],
    verification: dict[str, Any],
    *,
    docs_dir: Path,
    proof_md: Path | None = None,
) -> None:
    """Write `index.html` (and optional Markdown proof) from a verified snapshot bundle."""
    docs_dir.mkdir(parents=True, exist_ok=True)
    (docs_dir / "index.html").write_text(
        render_dashboard_html(bundle, verification), encoding="utf-8"
    )
    if proof_md is not None:
        proof_md.parent.mkdir(parents=True, exist_ok=True)
        proof_md.write_text(
            render_live_proof_markdown(bundle, verification), encoding="utf-8"
        )

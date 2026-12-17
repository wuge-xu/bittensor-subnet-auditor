# 2026 Bittensor Global Hackathon Submission Draft (`HackQuest`)

> **Event**: 2026 Bittensor Global Hackathon (`$17,000 USD` Total Pool)  
> **Target Track**: **Track 2 — Developer Tools & Infrastructure** (`$3,000 USD`: 1st `$1,500`, 2nd `$1,000`, 5× Community `$100`)  
> **HackQuest URL**: https://www.hackquest.io/hackathons/2026-Bittensor-Global-Hackathon  
> **Submission Deadline**: `2027-01-19 23:59 (UTC+8)` / `2027-01-19 15:59 UTC`  
> **Capital Cost**: `$0.00` (Track 2 does **not** require Testnet NetUID deployment or spending TAO)

---

## 4 Core HackQuest Submission Links

1. **GitHub Repository**: `https://github.com/wuge-xu/bittensor-subnet-auditor` (`main`)
2. **Live App / Observatory URL**: `https://wuge-xu.github.io/bittensor-subnet-auditor/` (GitHub Pages from `docs/`, verified HTTP `200`)
3. **Demo Video (101.6s, 1080p H.264/AAC)**: `https://github.com/wuge-xu/bittensor-subnet-auditor/blob/main/docs/demo/taopulse-audit-demo.mp4` (local file: `workspace/hackathon_mvps/bittensor_global_2026/docs/demo/taopulse-audit-demo.mp4` — upload directly or via YouTube/Loom on HackQuest)
4. **X (Twitter) Post**: *(Draft below — publish from account & paste URL at submission)*

---

## HackQuest Submission Fields (Copy-Paste Ready)

- **Project Name**: `taopulse-audit (Bittensor Subnet Auditor)`
- **Selected Track**: `Track 2: Developer Tools and Infrastructure`
- **One-Line Tagline**: `Zero-dependency pure-Python Subtensor read-only RPC probe, SCALE metagraph decoder, consensus anomaly detector, and deterministic replay observatory.`
- **GitHub Repository**: `https://github.com/wuge-xu/bittensor-subnet-auditor`
- **Live App / Observatory URL**: `https://wuge-xu.github.io/bittensor-subnet-auditor/`
- **Demo Video**: `https://github.com/wuge-xu/bittensor-subnet-auditor/blob/main/docs/demo/taopulse-audit-demo.mp4`
- **Testnet NetUID**: `N/A — Track 2 Developer Tools (only required for Track 1)`

---

## Project Description

> `taopulse-audit` is a zero-dependency (`Python >= 3.10` stdlib only) developer tool and consensus auditor for Bittensor subnets. Instead of requiring heavy Rust/C Substrate SDKs or funded hotkeys, it connects exclusively via an explicit read-only JSON-RPC allowlist (`author_submitExtrinsic` blocked) to public Testnet and Finney Subtensor nodes, decodes `DynamicInfo`, `SubnetHyperparams`, and `NeuronInfo` (including full validator `weights` and `bonds`) directly from Substrate SCALE bytes, and detects consensus anomalies in seconds:
> - **Validator Weight-Copying Risk**: Pairwise sparse cosine similarity (`>= 0.995`) across validator weight vectors, cross-referenced with `commit_reveal_weights_enabled`.
> - **Incentive & Stake Centralization**: Gini coefficients and Top-1 / Top-3 concentration ratios.
> - **Stale Validator Permits & Epoch Stalls**: Compares `last_update` against `activity_cutoff` and `blocks_since_last_step` against `2x tempo`.
> - **Deterministic Offline Replay**: Every snapshot is sealed with a canonical SHA-256 digest (`taopulse-audit/v1`) and can be deterministically re-verified offline via `taopulse-audit audit --strict` in CI.

---

## Short Pitch / Go-To-Market Summary

- **Target Users**: Bittensor subnet creators, validators monitoring weight-copying and epoch health, and dApp/analytics builders who want lightweight telemetry without managing full `bittensor` SDK dependencies.
- **Why It Wins Track 2 Criteria**:
  - *Practical Utility & Execution (50%)*: Immediately auditable live Testnet + Finney evidence (`4` subnets across `3/3` public RPC endpoints, `16/16` passing offline tests).
  - *Developer Experience & Interoperability (30%)*: `pip install -e .` with zero third-party runtime dependencies, strict read-only safety guard, JSON replay artifacts, and zero-dependency static HTML observatory.
- **Adoption Path**: Open-source MIT toolkit + GitHub Action template so any subnet team can run `taopulse-audit snapshot` + `audit --strict` on cron and publish a verifiable health dashboard via GitHub Pages.

---

## X (Twitter) English Post Draft

```text
Just shipped taopulse-audit for the 2026 @bittensor_ Global Hackathon (Track 2 Developer Tools)!

A zero-dependency pure-Python Subtensor read-only RPC probe, Substrate SCALE metagraph decoder & consensus anomaly auditor ($0 TAO cost):
- Live Testnet & Finney probe across 3/3 public RPC endpoints
- Detects validator weight copying (cosine >= 0.995), stake monopolies & stale permits
- Canonical SHA-256 deterministic offline replay (`audit --strict`) + 16/16 tests

Live Observatory: https://wuge-xu.github.io/bittensor-subnet-auditor/
Repo: https://github.com/wuge-xu/bittensor-subnet-auditor

#Bittensor #TAO #Subtensor #DevTools #OpenSource
```

---

## Pre-Submit Verification & Demo Checklist

- [x] **HackQuest Rules & Deadlines Verified**: `HACKATHON_RULES.md`
- [x] **Public GitHub Repo (`main`)**: `https://github.com/wuge-xu/bittensor-subnet-auditor`
- [x] **GitHub Pages Live (`HTTP 200`)**: `https://wuge-xu.github.io/bittensor-subnet-auditor/`
- [x] **Live Public Subtensor Capture (`$0` cost)**: `docs/live_subnet_snapshot.json` + `LIVE_TESTNET_PROOF.md` (`3/3` endpoints, `4` subnets, `canonical_digest = a4a8ee2bf4212d2f1dcdf826d7a79606e86caee83dee29a4ced8c415ecdb512b`)
- [x] **Playwright Chrome Observatory Screenshots**: `docs/demo/audit_dashboard.png`, `docs/demo/dashboard_top.png`, `docs/demo/dashboard_finney.png`, `docs/demo/dashboard_payload.png`
- [x] **Demo Video (`101.6s`, 1080p H.264/AAC walkthrough)**: `docs/demo/taopulse-audit-demo.mp4` (covers `pytest`, live `taopulse-audit probe`, `audit --strict` SHA-256 replay, `leak_guard.py`, and Playwright `docs/index.html` observatory)
- [x] **Offline Unit Tests**: `16/16` passing (`pytest tests -v`)
- [x] **Security Leak Scan**: `python scripts/leak_guard.py` (`0` leaks)
- [ ] **Submit on HackQuest**: Open `https://www.hackquest.io/hackathons/2026-Bittensor-Global-Hackathon`, register under **Track 2: Developer Tools & Infrastructure**, post X draft & paste repo + GitHub Pages URL + demo video before `2027-01-19 23:59 (UTC+8)`.

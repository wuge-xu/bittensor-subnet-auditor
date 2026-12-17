# taopulse-audit (`bittensor-subnet-auditor`)

> **2026 Bittensor Global Hackathon** (`$17,000 USD` Pool) — **Track 2: Developer Tools & Infrastructure (`$3,000 USD`)**  
> **Zero-TAO Cost (`$0.00`)**: Pure read-only Bittensor Subtensor JSON-RPC & offline deterministic replay — **no NetUID registration or TAO staking required**.  
> **HackQuest URL**: https://www.hackquest.io/hackathons/2026-Bittensor-Global-Hackathon

**`taopulse-audit`** is a zero-dependency Python (`>=3.10` stdlib only) Bittensor Subtensor read-only RPC probe, pure-Python Substrate SCALE metagraph decoder, consensus anomaly detector, and deterministic replay verifier with a static HTML audit observatory (`docs/index.html`).

---

## Why This Matters (Track 2 Pain Points Solved)

Bittensor subnet builders, validators, and ecosystem researchers routinely face three tooling hurdles:
1. **Heavy Binary / SDK Dependencies**: Pulling full `bittensor` + Rust/C Substrate toolchains just to inspect subnet health, hyperparameters, or validator weights slows down CI pipelines and lightweight dashboards.
2. **Opaque Weight-Copying & Centralization Risks**: Identifying validators with near-identical weight vectors (`cosine_similarity >= 0.995`), unenabled commit-reveal windows, stale validator permits, or single-UID incentive/stake monopolies normally requires custom scripts.
3. **Non-Reproducible Telemetry**: Live metagraph queries mutate every 12-second block; without canonical hashing and deterministic offline replay, CI regression tests and post-mortem incident audits cannot verify integrity.

`taopulse-audit` solves all three in **zero third-party runtime dependencies**.

---

## Architecture

```text
Public Read-Only Subtensor JSON-RPC Nodes ($0.00)
  ├── https://test.finney.opentensor.ai:443       (Testnet)
  ├── https://entrypoint-finney.opentensor.ai:443 (Finney Mainnet)
  └── https://bittensor-finney.api.onfinality.io/public
         │  (Strict READ_ONLY_METHODS allowlist; author_submitExtrinsic blocked)
         ▼
taopulse_audit.scale (Pure-Python SCALE Codec + Blake2b SS58)
  ├── Option<DynamicInfo>         (subnetInfo_getDynamicInfo)
  ├── Option<SubnetHyperparams>   (subnetInfo_getSubnetHyperparams)
  └── Vec<NeuronInfo / Lite>      (neuronInfo_getNeurons / Lite)
         │
         ▼
taopulse_audit.analyzer (Consensus & Telemetry Anomaly Engine)
  ├── Validator weight-copying detector (sparse cosine similarity >= 0.995)
  ├── Incentive & stake Gini + Top-1 / Top-3 concentration metrics
  ├── Stale validator-permit ratio (vs activity_cutoff) & epoch stall check
  └── Canonical SHA-256 digest + offline deterministic replay (`audit --strict`)
         │
         ▼
docs/index.html + docs/live_subnet_snapshot.json + LIVE_TESTNET_PROOF.md
```

---

## Verified Live Proof (`docs/live_subnet_snapshot.json`)

Captured live on `2026-12-17T11:09:21Z` across **3/3 reachable public endpoints** and **4 subnets** (`canonical_digest = a4a8ee2bf4212d2f1dcdf826d7a79606e86caee83dee29a4ced8c415ecdb512b`):

| Network | NetUID | Subnet | Block | Health | Key Findings |
|---|---:|---|---:|---:|---|
| `testnet` | `1` | `apex` | `8680125` | `90/100` | `HIGH_STALE_VALIDATOR_RATIO` (`129/129` > cutoff `4950`) |
| `testnet` | `3` | `templar` | `8680125` | `80/100` | `HIGH_STALE_VALIDATOR_RATIO` (`59/59`), `STAKE_CENTRALIZATION_RISK` (`61.83%` Top-1) |
| `finney` | `1` | `Apex` | `9741774` | `70/100` | `36` weight-mirror validator pairs (`commit_reveal=True`), `53.65%` Top-1 incentive, `73.62%` Top-1 stake |
| `finney` | `19` | `blockmachine` | `9741774` | `75/100` | **[HIGH]** `VALIDATOR_WEIGHT_COPYING_RISK` (`28` pairs `cos>=0.995`, `commit_reveal=False`) |

See [LIVE_TESTNET_PROOF.md](LIVE_TESTNET_PROOF.md) and [HACKATHON_RULES.md](HACKATHON_RULES.md) for full details.

---

## Quickstart

### 1. Run Offline Unit Tests (`16/16` Passing)
```bash
python -m pip install -e ".[dev]"
pytest tests -v
```

### 2. Verify the Live Snapshot Offline (Deterministic Replay)
```bash
python -m taopulse_audit audit --snapshot docs/live_subnet_snapshot.json --strict
```

### 3. Probe Live Public Subtensor Endpoints (`$0`)
```bash
python -m taopulse_audit probe --network all
```

### 4. Capture a Fresh Live Multi-Subnet Snapshot & Rebuild Dashboard
```bash
python -m taopulse_audit snapshot \
  --targets testnet:1 testnet:3 finney:1 finney:19 \
  --out docs/live_subnet_snapshot.json \
  --docs-dir docs \
  --proof-md LIVE_TESTNET_PROOF.md
```

---

## Repository Layout

- `src/taopulse_audit/scale.py` — Pure-Python Substrate SCALE reader/encoder, SS58 Blake2b encoder, and Subtensor v4.0.0 `DynamicInfo`, `SubnetHyperparams`, `NeuronInfo` decoders.
- `src/taopulse_audit/rpc.py` — Strict read-only Subtensor JSON-RPC client & multi-endpoint health prober.
- `src/taopulse_audit/analyzer.py` — Weight-copying cosine detector, Gini/concentration analyzer, health scorer, and deterministic SHA-256 replay verifier.
- `src/taopulse_audit/dashboard.py` — Zero-dependency static HTML observatory & Markdown proof generator.
- `src/taopulse_audit/cli.py` — CLI (`probe`, `snapshot`, `audit`, `build-dashboard`).
- `tests/` — `16` offline `pytest` unit tests covering SCALE roundtrips, anomaly rules, RPC allowlist, CLI, and HTML escaping.
- `docs/` — Static GitHub Pages observatory (`index.html`, `live_subnet_snapshot.json`) and demo assets (`docs/demo/taopulse-audit-demo.mp4`, Playwright PNG screenshots).
- `scripts/` — `capture_demo_screenshots.py` (Playwright Chrome capture) and `make_demo_video.py` (1080p H.264/AAC narrated walkthrough generator).

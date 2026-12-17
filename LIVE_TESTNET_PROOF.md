# Live Bittensor Testnet & Finney Read-Only Audit Proof

> **Captured At (UTC)**: `2026-12-17T11:09:21Z`  
> **Schema Version**: `taopulse-audit/v1`  
> **Read-Only Mode**: `True` (`zero_tao_spent = True`)  
> **Deterministic Replay Verified**: `True`  
> **Canonical SHA-256 Digest**: `a4a8ee2bf4212d2f1dcdf826d7a79606e86caee83dee29a4ced8c415ecdb512b`

## 1. Public Subtensor JSON-RPC Endpoints Probed

| Endpoint | Network | URL | Reachable | Block Height | Peers | Latency | Node Version |
|---|---|---|---|---:|---:|---:|---|
| `opentensor-testnet` | `testnet` | `https://test.finney.opentensor.ai:443` | `True` | `8680125` | `22` | `7408.72 ms` | `4.0.0-dev-5e9fae3aadd` |
| `opentensor-finney` | `finney` | `https://entrypoint-finney.opentensor.ai:443` | `True` | `9741774` | `129` | `7294.57 ms` | `4.0.0-dev-5e9fae3aadd` |
| `onfinality-finney` | `finney` | `https://bittensor-finney.api.onfinality.io/public` | `True` | `9741774` | `50` | `5089.58 ms` | `4.0.0-dev-unknown` |

## 2. Audited Subnets & Consensus Anomaly Summary

| Network | NetUID | Name | Block | Health Score | Active / Total | Validators (Weights) | TAO Reserve | Incentive Gini | Top-1 Stake | Commit-Reveal |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| `testnet` | `1` | `apex` | `8680125` | `90/100` | `0/256` | `129 (5)` | `112.287680529 τ` | `0.0` | `42.35%` | `True` |
| `testnet` | `3` | `templar` | `8680125` | `80/100` | `0/256` | `59 (14)` | `216192.833663323 τ` | `0.0` | `61.83%` | `True` |
| `finney` | `1` | `Apex` | `9741774` | `70/100` | `10/256` | `11 (10)` | `19845.569944128 τ` | `0.341289` | `73.62%` | `True` |
| `finney` | `19` | `blockmachine` | `9741774` | `75/100` | `9/256` | `12 (9)` | `27933.939126834 τ` | `0.649638` | `50.49%` | `False` |

## 3. Detected Findings per Subnet

### `testnet` NetUID `1` (`apex`)
- **[MEDIUM] `HIGH_STALE_VALIDATOR_RATIO`**: 129/129 validator-permit neurons exceed activity_cutoff=4950 blocks.

### `testnet` NetUID `3` (`templar`)
- **[MEDIUM] `HIGH_STALE_VALIDATOR_RATIO`**: 59/59 validator-permit neurons exceed activity_cutoff=4950 blocks.
- **[MEDIUM] `STAKE_CENTRALIZATION_RISK`**: Top-1 UID holds 61.83% of total subnet stake.

### `finney` NetUID `1` (`Apex`)
- **[MEDIUM] `VALIDATOR_WEIGHT_COPYING_RISK`**: Detected 36 validator pair(s) with weight cosine similarity >= 0.995 (commit_reveal=True).
- **[MEDIUM] `INCENTIVE_MONOPOLY_CONCENTRATION`**: Top-1 neuron captures 53.65% of subnet incentive.
- **[MEDIUM] `STAKE_CENTRALIZATION_RISK`**: Top-1 UID holds 73.62% of total subnet stake.

### `finney` NetUID `19` (`blockmachine`)
- **[HIGH] `VALIDATOR_WEIGHT_COPYING_RISK`**: Detected 28 validator pair(s) with weight cosine similarity >= 0.995 (commit_reveal=False).

## 4. Reproduce Offline Verification

```bash
python -m taopulse_audit audit --snapshot docs/live_subnet_snapshot.json --strict
```

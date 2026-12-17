"""Offline unit tests for consensus anomaly detection and deterministic replay."""

from __future__ import annotations

from taopulse_audit.analyzer import (
    analyze_subnet,
    build_snapshot_bundle,
    compute_gini,
    cosine_similarity,
    verify_snapshot,
)


def _sample_dynamic_info(blocks_since_last_step: int = 10) -> dict:
    return {
        "netuid": 1,
        "subnet_name": "apex",
        "token_symbol": "α",
        "tempo": 99,
        "blocks_since_last_step": blocks_since_last_step,
        "tao_in": 120.5,
        "alpha_in": 4000.0,
        "alpha_out": 8000.0,
        "moving_price": 0.03,
    }


def _sample_hyperparams(commit_reveal: bool = False) -> dict:
    return {
        "tempo": 99,
        "activity_cutoff": 500,
        "commit_reveal_weights_enabled": commit_reveal,
        "liquid_alpha_enabled": False,
    }


def test_gini_and_cosine_similarity_bounds() -> None:
    assert compute_gini([]) == 0.0
    assert compute_gini([10.0, 10.0, 10.0, 10.0]) == 0.0
    assert compute_gini([0.0, 0.0, 0.0, 100.0]) == 0.0  # single positive item
    assert compute_gini([1.0, 1.0, 1.0, 100.0]) > 0.7

    assert cosine_similarity({1: 10.0, 2: 0.0}, {3: 10.0}) == 0.0
    assert cosine_similarity({1: 10.0, 2: 20.0}, {1: 20.0, 2: 40.0}) == 1.0


def test_detects_validator_weight_copying_anomaly() -> None:
    neurons = [
        {
            "uid": 0,
            "hotkey": "hk-val-0",
            "active": True,
            "validator_permit": True,
            "last_update": 9900,
            "stake_tao": 50.0,
            "incentive": 0.0,
            "emission_tao": 0.1,
            "trust": 0.0,
            "validator_trust": 0.9,
            "dividends": 0.5,
            "weights": [[2, 10000], [3, 20000], [4, 30000]],
        },
        {
            "uid": 1,
            "hotkey": "hk-val-1",
            "active": True,
            "validator_permit": True,
            "last_update": 9900,
            "stake_tao": 50.0,
            "incentive": 0.0,
            "emission_tao": 0.1,
            "trust": 0.0,
            "validator_trust": 0.9,
            "dividends": 0.5,
            "weights": [[2, 10000], [3, 20000], [4, 30000]],
        },
        {
            "uid": 2,
            "hotkey": "hk-miner-2",
            "active": True,
            "validator_permit": False,
            "last_update": 9900,
            "stake_tao": 1.0,
            "incentive": 0.4,
            "emission_tao": 0.2,
            "trust": 0.9,
            "validator_trust": 0.0,
            "dividends": 0.0,
            "weights": [],
        },
    ]
    report = analyze_subnet(
        _sample_dynamic_info(),
        _sample_hyperparams(commit_reveal=False),
        neurons,
        current_block=10000,
    )
    codes = {a["code"]: a["severity"] for a in report["anomalies"]}
    assert codes["VALIDATOR_WEIGHT_COPYING_RISK"] == "high"
    assert report["metrics"]["weight_mirror_pairs_count"] == 1
    assert report["health_score"] < 100


def test_detects_stale_validators_stake_monopoly_and_epoch_delay() -> None:
    neurons = [
        {
            "uid": 0,
            "hotkey": "hk-whale",
            "active": False,
            "validator_permit": True,
            "last_update": 100,
            "stake_tao": 950.0,
            "incentive": 0.9,
            "emission_tao": 1.0,
            "trust": 1.0,
            "validator_trust": 0.0,
            "dividends": 0.0,
            "weights": [],
        },
        {
            "uid": 1,
            "hotkey": "hk-small",
            "active": True,
            "validator_permit": True,
            "last_update": 9990,
            "stake_tao": 50.0,
            "incentive": 0.1,
            "emission_tao": 0.1,
            "trust": 0.5,
            "validator_trust": 0.5,
            "dividends": 0.1,
            "weights": [],
        },
    ]
    report = analyze_subnet(
        _sample_dynamic_info(blocks_since_last_step=350),
        _sample_hyperparams(commit_reveal=True),
        neurons,
        current_block=10000,
    )
    codes = {a["code"] for a in report["anomalies"]}
    assert {
        "EPOCH_STEP_DELAYED",
        "HIGH_STALE_VALIDATOR_RATIO",
        "INCENTIVE_MONOPOLY_CONCENTRATION",
        "STAKE_CENTRALIZATION_RISK",
    }.issubset(codes)


def test_empty_metagraph_flags_high_severity() -> None:
    report = analyze_subnet(_sample_dynamic_info(), _sample_hyperparams(), [], current_block=100)
    assert report["anomalies"][0]["code"] == "EMPTY_METAGRAPH"
    assert report["anomalies"][0]["severity"] == "high"


def test_snapshot_bundle_deterministic_replay_and_tamper_detection() -> None:
    dyn = _sample_dynamic_info()
    hp = _sample_hyperparams()
    neurons = [
        {
            "uid": 0,
            "hotkey": "hk0",
            "active": True,
            "validator_permit": False,
            "last_update": 9900,
            "stake_tao": 10.0,
            "incentive": 0.5,
            "emission_tao": 0.5,
            "trust": 0.9,
            "validator_trust": 0.0,
            "dividends": 0.0,
            "weights": [],
        }
    ]
    audit = analyze_subnet(dyn, hp, neurons, current_block=10000)
    bundle = build_snapshot_bundle(
        endpoints=[{"endpoint_name": "mock", "network": "testnet", "url": "https://mock", "reachable": True}],
        subnets=[
            {
                "network": "testnet",
                "netuid": 1,
                "block_number": 10000,
                "dynamic_info": dyn,
                "hyperparams": hp,
                "neurons": neurons,
                "audit": audit,
            }
        ],
        captured_at_utc="2026-12-17T11:00:00Z",
    )
    verified = verify_snapshot(bundle)
    assert verified["valid"] is True
    assert verified["errors"] == []

    # Mutate health_score without updating canonical_digest -> must fail verification
    tampered = json_clone(bundle)
    tampered["subnets"][0]["audit"]["health_score"] = 99
    failed = verify_snapshot(tampered)
    assert failed["valid"] is False
    assert any("Canonical digest mismatch" in err for err in failed["errors"])


def test_verify_snapshot_rejects_unreachable_endpoints_or_mutating_mode() -> None:
    bundle = build_snapshot_bundle(
        endpoints=[{"endpoint_name": "down", "network": "testnet", "reachable": False}],
        subnets=[],
    )
    bundle["read_only_mode"] = False
    res = verify_snapshot(bundle)
    assert res["valid"] is False
    assert len(res["errors"]) >= 3


def json_clone(obj: dict) -> dict:
    import json

    return json.loads(json.dumps(obj))

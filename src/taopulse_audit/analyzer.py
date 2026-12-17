"""Consensus, weight-copying, concentration, and deterministic replay auditor."""

from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from typing import Any

SCHEMA_VERSION = "taopulse-audit/v1"


def compute_gini(values: list[float]) -> float:
    """Compute the Gini inequality coefficient in [0.0, 1.0] for non-negative values."""
    clean = sorted(v for v in values if v > 0.0)
    n = len(clean)
    if n == 0:
        return 0.0
    total = sum(clean)
    if total <= 0.0:
        return 0.0
    weighted_sum = sum((idx + 1) * val for idx, val in enumerate(clean))
    gini = (2.0 * weighted_sum) / (n * total) - (n + 1) / n
    return round(max(0.0, min(1.0, gini)), 6)


def cosine_similarity(vec_a: dict[int, float], vec_b: dict[int, float]) -> float:
    """Compute sparse cosine similarity between two validator weight maps."""
    if not vec_a or not vec_b:
        return 0.0
    dot = sum(val * vec_b.get(uid, 0.0) for uid, val in vec_a.items())
    norm_a = math.sqrt(sum(v * v for v in vec_a.values()))
    norm_b = math.sqrt(sum(v * v for v in vec_b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return round(min(1.0, max(0.0, dot / (norm_a * norm_b))), 6)


def _top_shares(values: list[float]) -> tuple[float, float]:
    total = sum(v for v in values if v > 0.0)
    if total <= 0.0:
        return 0.0, 0.0
    desc = sorted((v for v in values if v > 0.0), reverse=True)
    top1 = round(desc[0] / total, 6)
    top3 = round(sum(desc[:3]) / total, 6)
    return top1, top3


def _detect_weight_mirroring(
    neurons: list[dict[str, Any]],
    similarity_threshold: float = 0.995,
) -> list[dict[str, Any]]:
    validators = [
        n
        for n in neurons
        if n.get("validator_permit") and len(n.get("weights") or []) >= 2
    ]
    sparse_vecs: list[tuple[int, str, dict[int, float]]] = []
    for v in validators:
        vec = {int(uid): float(w) for uid, w in v.get("weights", []) if float(w) > 0.0}
        if len(vec) >= 2:
            sparse_vecs.append((int(v["uid"]), str(v["hotkey"]), vec))

    pairs: list[dict[str, Any]] = []
    for i in range(len(sparse_vecs)):
        uid_a, hk_a, va = sparse_vecs[i]
        for j in range(i + 1, len(sparse_vecs)):
            uid_b, hk_b, vb = sparse_vecs[j]
            sim = cosine_similarity(va, vb)
            if sim >= similarity_threshold:
                pairs.append(
                    {
                        "uid_a": uid_a,
                        "uid_b": uid_b,
                        "hotkey_a": hk_a,
                        "hotkey_b": hk_b,
                        "cosine_similarity": sim,
                        "shared_targets": len(set(va) & set(vb)),
                    }
                )
    return pairs


def analyze_subnet(
    dynamic_info: dict[str, Any],
    hyperparams: dict[str, Any] | None,
    neurons: list[dict[str, Any]],
    current_block: int,
    *,
    weight_similarity_threshold: float = 0.995,
) -> dict[str, Any]:
    """Run deterministic telemetry & consensus anomaly checks for a single subnet."""
    n_total = len(neurons)
    active_count = sum(1 for n in neurons if n.get("active"))
    val_permits = [n for n in neurons if n.get("validator_permit")]
    val_count = len(val_permits)
    val_with_weights = [n for n in val_permits if len(n.get("weights") or []) > 0]

    tempo = int((hyperparams or {}).get("tempo") or dynamic_info.get("tempo") or 99)
    activity_cutoff = int((hyperparams or {}).get("activity_cutoff") or max(tempo * 10, 500))
    commit_reveal = bool((hyperparams or {}).get("commit_reveal_weights_enabled", False))

    stale_validators = [
        n
        for n in val_permits
        if current_block - int(n.get("last_update", 0)) > activity_cutoff
    ]
    stale_val_ratio = round(len(stale_validators) / val_count, 6) if val_count else 0.0

    incentives = [float(n.get("incentive", 0.0)) for n in neurons]
    stakes = [float(n.get("stake_tao", 0.0)) for n in neurons]
    total_stake_tao = round(sum(stakes), 6)
    incentive_gini = compute_gini(incentives)
    stake_gini = compute_gini(stakes)
    top1_incentive_share, top3_incentive_share = _top_shares(incentives)
    top1_stake_share, top3_stake_share = _top_shares(stakes)

    mirror_pairs = _detect_weight_mirroring(
        neurons, similarity_threshold=weight_similarity_threshold
    )

    anomalies: list[dict[str, Any]] = []
    if n_total == 0:
        anomalies.append(
            {
                "code": "EMPTY_METAGRAPH",
                "severity": "high",
                "message": "Subnet has zero registered neurons.",
            }
        )
    if dynamic_info.get("blocks_since_last_step", 0) > max(tempo * 2, 100):
        anomalies.append(
            {
                "code": "EPOCH_STEP_DELAYED",
                "severity": "medium",
                "message": (
                    f"blocks_since_last_step={dynamic_info['blocks_since_last_step']} "
                    f"exceeds 2x tempo ({tempo * 2})."
                ),
            }
        )
    if val_count > 0 and stale_val_ratio >= 0.5:
        anomalies.append(
            {
                "code": "HIGH_STALE_VALIDATOR_RATIO",
                "severity": "medium",
                "message": (
                    f"{len(stale_validators)}/{val_count} validator-permit neurons "
                    f"exceed activity_cutoff={activity_cutoff} blocks."
                ),
            }
        )
    if len(mirror_pairs) > 0:
        anomalies.append(
            {
                "code": "VALIDATOR_WEIGHT_COPYING_RISK",
                "severity": "high" if not commit_reveal else "medium",
                "message": (
                    f"Detected {len(mirror_pairs)} validator pair(s) with weight cosine "
                    f"similarity >= {weight_similarity_threshold} "
                    f"(commit_reveal={commit_reveal})."
                ),
            }
        )
    if top1_incentive_share >= 0.5:
        anomalies.append(
            {
                "code": "INCENTIVE_MONOPOLY_CONCENTRATION",
                "severity": "medium",
                "message": f"Top-1 neuron captures {top1_incentive_share * 100:.2f}% of subnet incentive.",
            }
        )
    if top1_stake_share >= 0.6 and total_stake_tao > 0.0:
        anomalies.append(
            {
                "code": "STAKE_CENTRALIZATION_RISK",
                "severity": "medium",
                "message": f"Top-1 UID holds {top1_stake_share * 100:.2f}% of total subnet stake.",
            }
        )

    score = 100
    for item in anomalies:
        if item["severity"] == "high":
            score -= 25
        elif item["severity"] == "medium":
            score -= 10
        else:
            score -= 5
    health_score = max(0, score)

    top_miners = sorted(
        (
            {
                "uid": n["uid"],
                "hotkey": n["hotkey"],
                "incentive": n["incentive"],
                "emission_tao": n["emission_tao"],
                "trust": n["trust"],
                "active": n["active"],
            }
            for n in neurons
        ),
        key=lambda x: (x["incentive"], x["emission_tao"]),
        reverse=True,
    )[:5]

    top_validators = sorted(
        (
            {
                "uid": n["uid"],
                "hotkey": n["hotkey"],
                "stake_tao": n["stake_tao"],
                "dividends": n["dividends"],
                "validator_trust": n["validator_trust"],
                "last_update": n["last_update"],
                "weights_count": len(n.get("weights") or []),
            }
            for n in val_permits
        ),
        key=lambda x: x["stake_tao"],
        reverse=True,
    )[:5]

    return {
        "netuid": dynamic_info["netuid"],
        "subnet_name": dynamic_info["subnet_name"],
        "token_symbol": dynamic_info["token_symbol"],
        "block": current_block,
        "health_score": health_score,
        "metrics": {
            "total_neurons": n_total,
            "active_neurons": active_count,
            "validator_permits": val_count,
            "validators_with_revealed_weights": len(val_with_weights),
            "stale_validators": len(stale_validators),
            "stale_validator_ratio": stale_val_ratio,
            "tempo": tempo,
            "blocks_since_last_step": dynamic_info.get("blocks_since_last_step", 0),
            "commit_reveal_weights_enabled": commit_reveal,
            "liquid_alpha_enabled": bool((hyperparams or {}).get("liquid_alpha_enabled", False)),
            "tao_in": dynamic_info.get("tao_in", 0.0),
            "alpha_in": dynamic_info.get("alpha_in", 0.0),
            "alpha_out": dynamic_info.get("alpha_out", 0.0),
            "moving_price": dynamic_info.get("moving_price", 0.0),
            "total_stake_tao": total_stake_tao,
            "incentive_gini": incentive_gini,
            "stake_gini": stake_gini,
            "top1_incentive_share": top1_incentive_share,
            "top3_incentive_share": top3_incentive_share,
            "top1_stake_share": top1_stake_share,
            "top3_stake_share": top3_stake_share,
            "weight_mirror_pairs_count": len(mirror_pairs),
        },
        "weight_mirror_pairs": mirror_pairs[:10],
        "anomalies": anomalies,
        "top_miners": top_miners,
        "top_validators": top_validators,
    }


def compute_canonical_digest(payload: dict[str, Any]) -> str:
    """Compute deterministic SHA-256 hex digest over normalized snapshot content."""
    clone = dict(payload)
    clone.pop("canonical_digest", None)
    canonical_bytes = json.dumps(
        clone, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(canonical_bytes).hexdigest()


def build_snapshot_bundle(
    *,
    endpoints: list[dict[str, Any]],
    subnets: list[dict[str, Any]],
    captured_at_utc: str | None = None,
) -> dict[str, Any]:
    """Assemble a canonical, replay-verifiable multi-subnet audit snapshot bundle."""
    bundle: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "read_only_mode": True,
        "zero_tao_spent": True,
        "captured_at_utc": captured_at_utc
        or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "endpoints": endpoints,
        "subnets": subnets,
    }
    bundle["canonical_digest"] = compute_canonical_digest(bundle)
    return bundle


def verify_snapshot(bundle: dict[str, Any]) -> dict[str, Any]:
    """Deterministically verify snapshot schema, integrity digest, and replayable invariants."""
    errors: list[str] = []
    if bundle.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"Unexpected schema_version: {bundle.get('schema_version')}")
    if bundle.get("read_only_mode") is not True:
        errors.append("read_only_mode must be true")
    if bundle.get("zero_tao_spent") is not True:
        errors.append("zero_tao_spent must be true")

    expected_digest = compute_canonical_digest(bundle)
    recorded_digest = bundle.get("canonical_digest")
    if expected_digest != recorded_digest:
        errors.append(
            f"Canonical digest mismatch: expected {expected_digest}, got {recorded_digest}"
        )

    endpoints = bundle.get("endpoints") or []
    reachable_endpoints = [ep for ep in endpoints if ep.get("reachable")]
    if not reachable_endpoints:
        errors.append("No reachable Subtensor RPC endpoints recorded in snapshot")

    subnets = bundle.get("subnets") or []
    if not subnets:
        errors.append("Snapshot contains zero audited subnets")

    for sub in subnets:
        audit = sub.get("audit") or {}
        metrics = audit.get("metrics") or {}
        neurons = sub.get("neurons") or []
        dynamic_info = sub.get("dynamic_info") or {}
        hyperparams = sub.get("hyperparams")
        block = int(sub.get("block_number", 0))
        if neurons and dynamic_info:
            replayed = analyze_subnet(
                dynamic_info=dynamic_info,
                hyperparams=hyperparams,
                neurons=neurons,
                current_block=block,
            )
            if replayed["metrics"] != metrics or replayed["anomalies"] != audit.get("anomalies"):
                errors.append(
                    f"Deterministic replay mismatch on {sub.get('network')} netuid={sub.get('netuid')}"
                )

    return {
        "valid": len(errors) == 0,
        "schema_version": bundle.get("schema_version"),
        "canonical_digest": recorded_digest,
        "computed_digest": expected_digest,
        "endpoints_reachable": len(reachable_endpoints),
        "endpoints_total": len(endpoints),
        "subnets_audited": len(subnets),
        "errors": errors,
    }

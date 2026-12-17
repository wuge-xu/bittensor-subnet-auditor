"""Offline unit tests for read-only RPC guard, CLI, and HTML dashboard rendering."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from taopulse_audit.analyzer import analyze_subnet, build_snapshot_bundle, verify_snapshot
from taopulse_audit.cli import main as cli_main
from taopulse_audit.dashboard import render_dashboard_html, write_dashboard_artifacts
from taopulse_audit.rpc import SubtensorRpcClient, SubtensorRpcError


def test_rpc_blocks_mutating_and_unknown_methods() -> None:
    called = False

    def fake_transport(url: str, payload: bytes, timeout: float) -> bytes:
        nonlocal called
        called = True
        return b"{}"

    client = SubtensorRpcClient("https://example.invalid", transport=fake_transport)
    with pytest.raises(SubtensorRpcError, match="read-only mode"):
        client.call("author_submitExtrinsic", ["0xdeadbeef"])
    with pytest.raises(SubtensorRpcError, match="read-only mode"):
        client.call("state_setStorage", [])
    assert called is False


def test_rpc_probe_node_with_mock_transport() -> None:
    responses = {
        "system_chain": "Bittensor",
        "system_name": "Subtensor Node",
        "system_version": "4.0.0-dev",
        "system_health": {"isSyncing": False, "peers": 24, "shouldHavePeers": True},
        "system_properties": {"ss58Format": 42, "tokenDecimals": 9, "tokenSymbol": "testTAO"},
        "chain_getHeader": {"number": "0x100", "parentHash": "0xabc"},
        "chain_getBlockHash": "0xdef",
        "subnetInfo_getLockCost": 1_000_000_000,
    }

    def mock_transport(url: str, payload: bytes, timeout: float) -> bytes:
        req = json.loads(payload.decode("utf-8"))
        return json.dumps({"jsonrpc": "2.0", "id": req["id"], "result": responses[req["method"]]}).encode()

    client = SubtensorRpcClient("https://mock.opentensor.ai", network="testnet", transport=mock_transport)
    probe = client.probe_node()
    assert probe["reachable"] is True
    assert probe["block_number"] == 256
    assert probe["token_symbol"] == "testTAO"
    assert probe["subnet_lock_cost_rao"] == 1_000_000_000


def test_cli_audit_strict_passes_and_detects_tampering(tmp_path: Path) -> None:
    dyn = {
        "netuid": 1,
        "subnet_name": "apex",
        "token_symbol": "α",
        "tempo": 99,
        "blocks_since_last_step": 5,
        "tao_in": 10.0,
        "alpha_in": 100.0,
        "alpha_out": 200.0,
        "moving_price": 0.1,
    }
    hp = {"tempo": 99, "activity_cutoff": 500, "commit_reveal_weights_enabled": True, "liquid_alpha_enabled": False}
    neurons = []
    audit = analyze_subnet(dyn, hp, neurons, current_block=500)
    bundle = build_snapshot_bundle(
        endpoints=[{"endpoint_name": "mock", "network": "testnet", "url": "https://mock", "reachable": True}],
        subnets=[{"network": "testnet", "netuid": 1, "block_number": 500, "dynamic_info": dyn, "hyperparams": hp, "neurons": neurons, "audit": audit}],
    )
    snap_path = tmp_path / "snap.json"
    snap_path.write_text(json.dumps(bundle), encoding="utf-8")

    assert cli_main(["audit", "--snapshot", str(snap_path), "--strict"]) == 0

    bundle["zero_tao_spent"] = False
    snap_path.write_text(json.dumps(bundle), encoding="utf-8")
    assert cli_main(["audit", "--snapshot", str(snap_path), "--strict"]) == 1


def test_dashboard_html_escapes_untrusted_subnet_names_and_writes_files(tmp_path: Path) -> None:
    dyn = {
        "netuid": 9,
        "subnet_name": "<script>alert(1)</script>",
        "token_symbol": "α",
        "tempo": 99,
        "blocks_since_last_step": 5,
        "tao_in": 10.0,
        "alpha_in": 100.0,
        "alpha_out": 200.0,
        "moving_price": 0.1,
    }
    audit = analyze_subnet(dyn, None, [], current_block=100)
    bundle = build_snapshot_bundle(
        endpoints=[{"endpoint_name": "mock", "network": "finney", "url": "https://mock", "reachable": True, "block_number": 100, "peers": 5, "latency_ms": 12.3, "node_version": "4.0"}],
        subnets=[{"network": "finney", "netuid": 9, "block_number": 100, "dynamic_info": dyn, "hyperparams": None, "neurons": [], "audit": audit}],
    )
    verification = verify_snapshot(bundle)
    html_text = render_dashboard_html(bundle, verification)
    assert "<script>alert(1)</script>" not in html_text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_text

    docs_dir = tmp_path / "docs"
    proof_md = tmp_path / "PROOF.md"
    write_dashboard_artifacts(bundle, verification, docs_dir=docs_dir, proof_md=proof_md)
    assert (docs_dir / "index.html").is_file()
    assert proof_md.is_file()

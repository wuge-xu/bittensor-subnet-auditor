"""CLI entrypoint for taopulse-audit."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .analyzer import analyze_subnet, build_snapshot_bundle, verify_snapshot
from .dashboard import write_dashboard_artifacts
from .rpc import DEFAULT_ENDPOINTS, SubtensorRpcClient, probe_endpoints


def _parse_targets(targets_spec: list[str]) -> list[tuple[str, int]]:
    parsed: list[tuple[str, int]] = []
    for raw in targets_spec:
        if ":" in raw:
            net, nid = raw.split(":", 1)
            parsed.append((net.strip().lower(), int(nid.strip())))
        else:
            parsed.append(("testnet", int(raw.strip())))
    return parsed


def cmd_probe(args: argparse.Namespace) -> int:
    targets = list(DEFAULT_ENDPOINTS.values())
    if args.network != "all":
        targets = [t for t in targets if t["network"] == args.network]
    results = probe_endpoints(targets=targets, timeout=args.timeout)
    output = json.dumps(results, indent=2, ensure_ascii=False)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output + "\n", encoding="utf-8")
    print(output)
    return 0 if any(r.get("reachable") for r in results) else 1


def cmd_snapshot(args: argparse.Namespace) -> int:
    endpoints = probe_endpoints(timeout=args.timeout)
    clients: dict[str, tuple[SubtensorRpcClient, dict[str, Any]]] = {}
    for ep in endpoints:
        if ep.get("reachable") and ep["network"] not in clients:
            clients[ep["network"]] = (
                SubtensorRpcClient(url=ep["url"], network=ep["network"], timeout=args.timeout),
                ep,
            )

    targets = _parse_targets(args.targets)
    subnets: list[dict[str, Any]] = []
    for network, netuid in targets:
        if network not in clients:
            raise RuntimeError(f"No reachable RPC endpoint for network '{network}'")
        client, ep = clients[network]
        ss58_prefix = int(ep.get("ss58_format", 42))
        block_number = int(ep["block_number"])
        dynamic_info = client.fetch_dynamic_info(netuid, ss58_prefix=ss58_prefix)
        if dynamic_info is None:
            raise RuntimeError(f"Subnet {network}:{netuid} returned None from getDynamicInfo")
        hyperparams = client.fetch_subnet_hyperparams(netuid)
        neurons = client.fetch_neurons(netuid, lite=args.lite, ss58_prefix=ss58_prefix)
        audit = analyze_subnet(
            dynamic_info=dynamic_info,
            hyperparams=hyperparams,
            neurons=neurons,
            current_block=block_number,
        )
        subnets.append(
            {
                "network": network,
                "netuid": netuid,
                "rpc_url": ep["url"],
                "block_number": block_number,
                "block_hash": ep.get("block_hash"),
                "dynamic_info": dynamic_info,
                "hyperparams": hyperparams,
                "neurons": neurons,
                "audit": audit,
            }
        )

    bundle = build_snapshot_bundle(endpoints=endpoints, subnets=subnets)
    verification = verify_snapshot(bundle)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    if args.docs_dir or args.proof_md:
        write_dashboard_artifacts(
            bundle,
            verification,
            docs_dir=Path(args.docs_dir or out_path.parent),
            proof_md=Path(args.proof_md) if args.proof_md else None,
        )
    print(json.dumps(verification, indent=2, ensure_ascii=False))
    return 0 if verification["valid"] else 1


def cmd_audit(args: argparse.Namespace) -> int:
    bundle = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    verification = verify_snapshot(bundle)
    print(json.dumps(verification, indent=2, ensure_ascii=False))
    if args.strict and not verification["valid"]:
        return 1
    return 0


def cmd_build_dashboard(args: argparse.Namespace) -> int:
    bundle = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    verification = verify_snapshot(bundle)
    write_dashboard_artifacts(
        bundle,
        verification,
        docs_dir=Path(args.docs_dir),
        proof_md=Path(args.proof_md) if args.proof_md else None,
    )
    print(json.dumps(verification, indent=2, ensure_ascii=False))
    return 0 if verification["valid"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="taopulse-audit",
        description="Read-only Bittensor Subtensor RPC probe, metagraph auditor, and replay verifier.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_probe = sub.add_parser("probe", help="Probe public Bittensor Testnet & Finney RPC nodes.")
    p_probe.add_argument("--network", choices=["all", "testnet", "finney"], default="all")
    p_probe.add_argument("--timeout", type=float, default=15.0)
    p_probe.add_argument("--out", help="Optional JSON output path")
    p_probe.set_defaults(func=cmd_probe)

    p_snap = sub.add_parser("snapshot", help="Capture live read-only subnet metagraph snapshot.")
    p_snap.add_argument(
        "--targets",
        nargs="+",
        default=["testnet:1", "testnet:3", "finney:1", "finney:19"],
        help="List of network:netuid targets (default: testnet:1 testnet:3 finney:1 finney:19)",
    )
    p_snap.add_argument("--lite", action="store_true", help="Use NeuronInfoLite (omit weights/bonds)")
    p_snap.add_argument("--timeout", type=float, default=25.0)
    p_snap.add_argument("--out", default="docs/live_subnet_snapshot.json")
    p_snap.add_argument("--docs-dir", default="docs")
    p_snap.add_argument("--proof-md", default="LIVE_TESTNET_PROOF.md")
    p_snap.set_defaults(func=cmd_snapshot)

    p_audit = sub.add_parser("audit", help="Deterministically replay & verify a snapshot JSON.")
    p_audit.add_argument("--snapshot", required=True)
    p_audit.add_argument("--strict", action="store_true")
    p_audit.set_defaults(func=cmd_audit)

    p_dash = sub.add_parser("build-dashboard", help="Render static HTML dashboard & proof.")
    p_dash.add_argument("--snapshot", required=True)
    p_dash.add_argument("--docs-dir", default="docs")
    p_dash.add_argument("--proof-md", default="LIVE_TESTNET_PROOF.md")
    p_dash.set_defaults(func=cmd_build_dashboard)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())

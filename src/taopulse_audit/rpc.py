"""Read-only Bittensor Subtensor JSON-RPC client & endpoint health prober."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any, Callable

from .scale import (
    decode_all_dynamic_info,
    decode_dynamic_info,
    decode_neurons,
    decode_subnet_hyperparams,
)

DEFAULT_ENDPOINTS: dict[str, dict[str, str]] = {
    "testnet": {
        "name": "opentensor-testnet",
        "network": "testnet",
        "url": "https://test.finney.opentensor.ai:443",
    },
    "finney": {
        "name": "opentensor-finney",
        "network": "finney",
        "url": "https://entrypoint-finney.opentensor.ai:443",
    },
    "finney_onfinality": {
        "name": "onfinality-finney",
        "network": "finney",
        "url": "https://bittensor-finney.api.onfinality.io/public",
    },
}

# Strict read-only allowlist: mutating / extrinsic submission methods are explicitly rejected.
READ_ONLY_METHODS: frozenset[str] = frozenset(
    {
        "system_chain",
        "system_name",
        "system_version",
        "system_health",
        "system_properties",
        "chain_getHeader",
        "chain_getBlockHash",
        "chain_getFinalizedHead",
        "rpc_methods",
        "subnetInfo_getLockCost",
        "subnetInfo_getDynamicInfo",
        "subnetInfo_getAllDynamicInfo",
        "subnetInfo_getSubnetHyperparams",
        "neuronInfo_getNeurons",
        "neuronInfo_getNeuronsLite",
    }
)


class SubtensorRpcError(RuntimeError):
    """Raised when an RPC call is disallowed, unreachable, or returns a JSON-RPC error."""


def _default_transport(url: str, payload: bytes, timeout: float) -> bytes:
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "taopulse-audit/0.1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


class SubtensorRpcClient:
    """Zero-dependency, fail-closed read-only Subtensor JSON-RPC client."""

    def __init__(
        self,
        url: str,
        network: str = "testnet",
        timeout: float = 20.0,
        transport: Callable[[str, bytes, float], bytes] | None = None,
    ) -> None:
        self.url = url
        self.network = network
        self.timeout = timeout
        self._transport = transport or _default_transport
        self._next_id = 1

    def call(self, method: str, params: list[Any] | None = None) -> Any:
        """Execute a strictly read-only JSON-RPC 2.0 call."""
        if method not in READ_ONLY_METHODS:
            raise SubtensorRpcError(
                f"Blocked non-allowlisted or mutating RPC method '{method}'. "
                "taopulse-audit operates strictly in read-only mode."
            )
        req_id = self._next_id
        self._next_id += 1
        body = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": req_id,
                "method": method,
                "params": params or [],
            }
        ).encode("utf-8")
        try:
            raw = self._transport(self.url, body, self.timeout)
        except urllib.error.URLError as exc:
            raise SubtensorRpcError(f"Transport error calling {method} on {self.url}: {exc}") from exc
        except Exception as exc:
            raise SubtensorRpcError(f"RPC failure calling {method} on {self.url}: {exc}") from exc

        try:
            decoded = json.loads(raw.decode("utf-8"))
        except Exception as exc:
            raise SubtensorRpcError(f"Invalid JSON response from {self.url}: {exc}") from exc

        if "error" in decoded and decoded["error"] is not None:
            raise SubtensorRpcError(f"JSON-RPC error from {self.url} ({method}): {decoded['error']}")
        return decoded.get("result")

    def probe_node(self) -> dict[str, Any]:
        """Collect chain properties, health, version, finalized head, and subnet lock cost."""
        started = time.perf_counter()
        chain = self.call("system_chain")
        name = self.call("system_name")
        version = self.call("system_version")
        health = self.call("system_health")
        props = self.call("system_properties")
        header = self.call("chain_getHeader")
        block_number = int(header["number"], 16)
        block_hash = self.call("chain_getBlockHash", [block_number])
        lock_cost_rao = self.call("subnetInfo_getLockCost")
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return {
            "network": self.network,
            "url": self.url,
            "reachable": True,
            "latency_ms": latency_ms,
            "chain": chain,
            "node_name": name,
            "node_version": version,
            "is_syncing": bool(health.get("isSyncing")),
            "peers": int(health.get("peers", 0)),
            "ss58_format": int(props.get("ss58Format", 42)),
            "token_symbol": props.get("tokenSymbol", "TAO"),
            "token_decimals": int(props.get("tokenDecimals", 9)),
            "block_number": block_number,
            "block_hash": block_hash,
            "parent_hash": header.get("parentHash"),
            "subnet_lock_cost_rao": int(lock_cost_rao),
        }

    def fetch_dynamic_info(self, netuid: int, ss58_prefix: int = 42) -> dict[str, Any] | None:
        raw = self.call("subnetInfo_getDynamicInfo", [netuid])
        if not raw:
            return None
        return decode_dynamic_info(bytes(raw), ss58_prefix=ss58_prefix)

    def fetch_all_dynamic_info(self, ss58_prefix: int = 42) -> list[dict[str, Any]]:
        raw = self.call("subnetInfo_getAllDynamicInfo")
        if not raw:
            return []
        return decode_all_dynamic_info(bytes(raw), ss58_prefix=ss58_prefix)

    def fetch_subnet_hyperparams(self, netuid: int) -> dict[str, Any] | None:
        raw = self.call("subnetInfo_getSubnetHyperparams", [netuid])
        if not raw:
            return None
        return decode_subnet_hyperparams(bytes(raw))

    def fetch_neurons(
        self, netuid: int, lite: bool = False, ss58_prefix: int = 42
    ) -> list[dict[str, Any]]:
        method = "neuronInfo_getNeuronsLite" if lite else "neuronInfo_getNeurons"
        raw = self.call(method, [netuid])
        if not raw:
            return []
        return decode_neurons(bytes(raw), lite=lite, ss58_prefix=ss58_prefix)


def probe_endpoints(
    targets: list[dict[str, str]] | None = None,
    timeout: float = 15.0,
) -> list[dict[str, Any]]:
    """Probe multiple Subtensor public RPC endpoints without failing on individual errors."""
    endpoints = targets or list(DEFAULT_ENDPOINTS.values())
    results: list[dict[str, Any]] = []
    for entry in endpoints:
        client = SubtensorRpcClient(
            url=entry["url"],
            network=entry.get("network", "unknown"),
            timeout=timeout,
        )
        try:
            probe = client.probe_node()
            probe["endpoint_name"] = entry.get("name", entry["url"])
            results.append(probe)
        except Exception as exc:
            results.append(
                {
                    "endpoint_name": entry.get("name", entry["url"]),
                    "network": entry.get("network", "unknown"),
                    "url": entry["url"],
                    "reachable": False,
                    "error": str(exc),
                }
            )
    return results

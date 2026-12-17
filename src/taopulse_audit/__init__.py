"""taopulse_audit — Zero-dependency read-only Bittensor Subtensor auditor."""

from .analyzer import (
    analyze_subnet,
    build_snapshot_bundle,
    compute_canonical_digest,
    compute_gini,
    cosine_similarity,
    verify_snapshot,
)
from .rpc import DEFAULT_ENDPOINTS, READ_ONLY_METHODS, SubtensorRpcClient, SubtensorRpcError
from .scale import (
    ScaleReader,
    decode_all_dynamic_info,
    decode_dynamic_info,
    decode_neurons,
    decode_subnet_hyperparams,
    encode_compact,
    encode_ss58,
    peru16_to_float,
    rao_to_tao,
)

__all__ = [
    "DEFAULT_ENDPOINTS",
    "READ_ONLY_METHODS",
    "ScaleReader",
    "SubtensorRpcClient",
    "SubtensorRpcError",
    "analyze_subnet",
    "build_snapshot_bundle",
    "compute_canonical_digest",
    "compute_gini",
    "cosine_similarity",
    "decode_all_dynamic_info",
    "decode_dynamic_info",
    "decode_neurons",
    "decode_subnet_hyperparams",
    "encode_compact",
    "encode_ss58",
    "peru16_to_float",
    "rao_to_tao",
    "verify_snapshot",
]

__version__ = "0.1.0"

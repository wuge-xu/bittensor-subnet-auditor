"""Pure-Python Substrate SCALE codec & Subtensor v4.0.0 struct decoders."""

from __future__ import annotations

import hashlib
import ipaddress
from typing import Any, Callable, TypeVar

T = TypeVar("T")

RAO_PER_TAO = 1_000_000_000
PERU16_MAX = 65_535
_BASE58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_SS58_PREFIX = b"SS58PRE"


def rao_to_tao(rao: int) -> float:
    """Convert RAO (1e-9 TAO) integer balance to TAO float."""
    return round(rao / RAO_PER_TAO, 9)


def peru16_to_float(raw: int) -> float:
    """Convert Substrate PerU16 (0..65535) to normalized [0.0, 1.0] float."""
    return round(raw / PERU16_MAX, 6)


def base58_encode(data: bytes) -> str:
    """Encode arbitrary bytes using Bitcoin/Substrate Base58 alphabet."""
    num = int.from_bytes(data, "big")
    chars: list[str] = []
    while num > 0:
        num, rem = divmod(num, 58)
        chars.append(_BASE58_ALPHABET[rem])
    leading_zeros = len(data) - len(data.lstrip(b"\x00"))
    return ("1" * leading_zeros) + "".join(reversed(chars))


def encode_ss58(account_bytes: bytes, prefix: int = 42) -> str:
    """Encode a 32-byte Substrate AccountId into an SS58 address."""
    if len(account_bytes) != 32:
        raise ValueError(f"Expected 32-byte AccountId, got {len(account_bytes)}")
    if not (0 <= prefix < 16384):
        raise ValueError(f"SS58 prefix out of range: {prefix}")
    if prefix < 64:
        prefix_bytes = bytes([prefix])
    else:
        first = ((prefix & 0b0000_0000_1111_1100) >> 2) | 0b0100_0000
        second = (prefix >> 8) | ((prefix & 0b0000_0000_0000_0011) << 6)
        prefix_bytes = bytes([first, second])
    payload = prefix_bytes + account_bytes
    checksum = hashlib.blake2b(_SS58_PREFIX + payload, digest_size=64).digest()[:2]
    return base58_encode(payload + checksum)


def encode_compact(value: int) -> bytes:
    """Encode a non-negative integer as Substrate SCALE Compact<uN>."""
    if value < 0:
        raise ValueError("Compact integer cannot be negative")
    if value < 1 << 6:
        return bytes([(value << 2) | 0x00])
    if value < 1 << 14:
        return ((value << 2) | 0x01).to_bytes(2, "little")
    if value < 1 << 30:
        return ((value << 2) | 0x02).to_bytes(4, "little")
    nbytes = (value.bit_length() + 7) // 8
    if nbytes > 67:
        raise ValueError("Compact integer too large")
    header = ((nbytes - 4) << 2) | 0x03
    return bytes([header]) + value.to_bytes(nbytes, "little")


class ScaleReader:
    """Zero-dependency sequential reader for Substrate SCALE-encoded bytes."""

    def __init__(self, data: bytes) -> None:
        self.data = data
        self.pos = 0

    @property
    def remaining(self) -> int:
        return len(self.data) - self.pos

    def read(self, n: int) -> bytes:
        if n < 0 or self.pos + n > len(self.data):
            raise EOFError(f"Requested {n} bytes at offset {self.pos}/{len(self.data)}")
        chunk = self.data[self.pos : self.pos + n]
        self.pos += n
        return chunk

    def bool(self) -> bool:
        return self.read(1)[0] != 0

    def u8(self) -> int:
        return self.read(1)[0]

    def u16(self) -> int:
        return int.from_bytes(self.read(2), "little")

    def u32(self) -> int:
        return int.from_bytes(self.read(4), "little")

    def u64(self) -> int:
        return int.from_bytes(self.read(8), "little")

    def u128(self) -> int:
        return int.from_bytes(self.read(16), "little")

    def i128(self) -> int:
        return int.from_bytes(self.read(16), "little", signed=True)

    def compact(self) -> int:
        b0 = self.u8()
        mode = b0 & 0x03
        if mode == 0:
            return b0 >> 2
        if mode == 1:
            return (b0 | (self.u8() << 8)) >> 2
        if mode == 2:
            b1, b2, b3 = self.read(3)
            return (b0 | (b1 << 8) | (b2 << 16) | (b3 << 24)) >> 2
        nbytes = (b0 >> 2) + 4
        return int.from_bytes(self.read(nbytes), "little")

    def account_ss58(self, prefix: int = 42) -> str:
        return encode_ss58(self.read(32), prefix=prefix)

    def bytes_vec(self) -> bytes:
        return self.read(self.compact())

    def utf8(self) -> str:
        return self.bytes_vec().decode("utf-8", errors="replace")

    def compact_u8_text(self) -> str:
        length = self.compact()
        return bytes(self.compact() for _ in range(length)).decode("utf-8", errors="replace")

    def vec(self, item_fn: Callable[[], T]) -> list[T]:
        return [item_fn() for _ in range(self.compact())]

    def option(self, item_fn: Callable[[], T]) -> T | None:
        tag = self.u8()
        if tag == 0:
            return None
        if tag == 1:
            return item_fn()
        raise ValueError(f"Invalid SCALE Option tag {tag} at offset {self.pos - 1}")

    def assert_exhausted(self, label: str) -> None:
        if self.remaining != 0:
            raise ValueError(f"{label}: {self.remaining} trailing unparsed SCALE bytes")


def _format_ip(ip_int: int, ip_type: int) -> str:
    if ip_int == 0:
        return "0.0.0.0"
    try:
        if ip_type == 4:
            return str(ipaddress.IPv4Address(ip_int & 0xFFFF_FFFF))
        if ip_type == 6:
            return str(ipaddress.IPv6Address(ip_int))
    except ValueError:
        pass
    return str(ip_int)


def _decode_identity_v3(r: ScaleReader) -> dict[str, str]:
    return {
        "subnet_name": r.utf8(),
        "github_repo": r.utf8(),
        "subnet_contact": r.utf8(),
        "subnet_url": r.utf8(),
        "discord": r.utf8(),
        "description": r.utf8(),
        "logo_url": r.utf8(),
        "additional": r.utf8(),
    }


def _decode_dynamic_info_fields(r: ScaleReader, ss58_prefix: int = 42) -> dict[str, Any]:
    netuid = r.compact()
    owner_hotkey = r.account_ss58(ss58_prefix)
    owner_coldkey = r.account_ss58(ss58_prefix)
    subnet_name = r.compact_u8_text()
    token_symbol = r.compact_u8_text()
    tempo = r.compact()
    last_step = r.compact()
    blocks_since_last_step = r.compact()
    emission = r.compact()
    alpha_in_rao = r.compact()
    alpha_out_rao = r.compact()
    tao_in_rao = r.compact()
    alpha_out_emission = r.compact()
    alpha_in_emission = r.compact()
    tao_in_emission = r.compact()
    pending_alpha_emission = r.compact()
    pending_root_emission = r.compact()
    subnet_volume_rao = r.compact()
    network_registered_at = r.compact()
    subnet_identity = r.option(lambda: _decode_identity_v3(r))
    moving_price = round(r.i128() / (2**32), 12)
    return {
        "netuid": netuid,
        "owner_hotkey": owner_hotkey,
        "owner_coldkey": owner_coldkey,
        "subnet_name": subnet_name,
        "token_symbol": token_symbol,
        "tempo": tempo,
        "last_step": last_step,
        "blocks_since_last_step": blocks_since_last_step,
        "emission": emission,
        "alpha_in_rao_hex": hex(alpha_in_rao),
        "alpha_out_rao_hex": hex(alpha_out_rao),
        "tao_in_rao_hex": hex(tao_in_rao),
        "tao_in": rao_to_tao(tao_in_rao),
        "alpha_in": rao_to_tao(alpha_in_rao),
        "alpha_out": rao_to_tao(alpha_out_rao),
        "alpha_out_emission": alpha_out_emission,
        "alpha_in_emission": alpha_in_emission,
        "tao_in_emission": tao_in_emission,
        "pending_alpha_emission": pending_alpha_emission,
        "pending_root_emission": pending_root_emission,
        "subnet_volume_rao_hex": hex(subnet_volume_rao),
        "subnet_volume_tao": rao_to_tao(subnet_volume_rao),
        "network_registered_at": network_registered_at,
        "subnet_identity": subnet_identity,
        "moving_price": moving_price,
    }


def decode_dynamic_info(buf: bytes, ss58_prefix: int = 42) -> dict[str, Any] | None:
    """Decode `Option<DynamicInfo<AccountId>>` returned by `subnetInfo_getDynamicInfo`."""
    r = ScaleReader(buf)
    result = r.option(lambda: _decode_dynamic_info_fields(r, ss58_prefix=ss58_prefix))
    r.assert_exhausted("DynamicInfo")
    return result


def decode_all_dynamic_info(buf: bytes, ss58_prefix: int = 42) -> list[dict[str, Any]]:
    """Decode `Vec<Option<DynamicInfo<AccountId>>>` returned by `subnetInfo_getAllDynamicInfo`."""
    r = ScaleReader(buf)
    items = r.vec(lambda: r.option(lambda: _decode_dynamic_info_fields(r, ss58_prefix=ss58_prefix)))
    r.assert_exhausted("AllDynamicInfo")
    return [item for item in items if item is not None]


def decode_subnet_hyperparams(buf: bytes) -> dict[str, Any] | None:
    """Decode `Option<SubnetHyperparams>` returned by `subnetInfo_getSubnetHyperparams`."""
    r = ScaleReader(buf)
    result = r.option(
        lambda: {
            "rho": r.compact(),
            "kappa": r.compact(),
            "immunity_period": r.compact(),
            "min_allowed_weights": r.compact(),
            "max_weights_limit": r.compact(),
            "tempo": r.compact(),
            "min_difficulty_hex": hex(r.compact()),
            "max_difficulty_hex": hex(r.compact()),
            "weights_version": r.compact(),
            "weights_rate_limit": r.compact(),
            "adjustment_interval": r.compact(),
            "activity_cutoff": r.compact(),
            "registration_allowed": r.bool(),
            "target_regs_per_interval": r.compact(),
            "min_burn_rao_hex": hex(r.compact()),
            "max_burn_rao_hex": hex(r.compact()),
            "bonds_moving_avg": r.compact(),
            "max_regs_per_block": r.compact(),
            "serving_rate_limit": r.compact(),
            "max_validators": r.compact(),
            "adjustment_alpha_hex": hex(r.compact()),
            "difficulty_hex": hex(r.compact()),
            "commit_reveal_period": r.compact(),
            "commit_reveal_weights_enabled": r.bool(),
            "alpha_high": r.compact(),
            "alpha_low": r.compact(),
            "liquid_alpha_enabled": r.bool(),
        }
    )
    r.assert_exhausted("SubnetHyperparams")
    return result


def _decode_axon(r: ScaleReader) -> dict[str, Any]:
    block = r.u64()
    version = r.u32()
    ip_int = r.u128()
    port = r.u16()
    ip_type = r.u8()
    protocol = r.u8()
    placeholder1 = r.u8()
    placeholder2 = r.u8()
    return {
        "block": block,
        "version": version,
        "ip": _format_ip(ip_int, ip_type),
        "port": port,
        "ip_type": ip_type,
        "protocol": protocol,
        "placeholder1": placeholder1,
        "placeholder2": placeholder2,
    }


def _decode_prometheus(r: ScaleReader) -> dict[str, Any]:
    block = r.u64()
    version = r.u32()
    ip_int = r.u128()
    port = r.u16()
    ip_type = r.u8()
    return {
        "block": block,
        "version": version,
        "ip": _format_ip(ip_int, ip_type),
        "port": port,
        "ip_type": ip_type,
    }


def decode_neurons(buf: bytes, lite: bool = False, ss58_prefix: int = 42) -> list[dict[str, Any]]:
    """Decode `Vec<NeuronInfo>` or `Vec<NeuronInfoLite>` from Subtensor RPC bytes."""
    r = ScaleReader(buf)

    def _one() -> dict[str, Any]:
        hotkey = r.account_ss58(ss58_prefix)
        coldkey = r.account_ss58(ss58_prefix)
        uid = r.compact()
        netuid = r.compact()
        active = r.bool()
        axon_info = _decode_axon(r)
        prometheus_info = _decode_prometheus(r)
        stake_pairs = r.vec(lambda: (r.account_ss58(ss58_prefix), r.compact()))
        total_stake_rao = sum(amt for _, amt in stake_pairs)
        rank = r.compact()
        emission_rao = r.compact()
        incentive_raw = r.compact()
        consensus_raw = r.compact()
        trust_raw = r.compact()
        validator_trust_raw = r.compact()
        dividends_raw = r.compact()
        last_update = r.compact()
        validator_permit = r.bool()
        weights: list[list[int]] = []
        bonds: list[list[int]] = []
        if not lite:
            weights = r.vec(lambda: [r.compact(), r.compact()])
            bonds = r.vec(lambda: [r.compact(), r.compact()])
        pruning_score = r.compact()
        return {
            "uid": uid,
            "netuid": netuid,
            "hotkey": hotkey,
            "coldkey": coldkey,
            "active": active,
            "validator_permit": validator_permit,
            "last_update": last_update,
            "stake_rao_hex": hex(total_stake_rao),
            "stake_tao": rao_to_tao(total_stake_rao),
            "delegator_count": len(stake_pairs),
            "rank": rank,
            "emission_rao_hex": hex(emission_rao),
            "emission_tao": rao_to_tao(emission_rao),
            "incentive": peru16_to_float(incentive_raw),
            "consensus": peru16_to_float(consensus_raw),
            "trust": peru16_to_float(trust_raw),
            "validator_trust": peru16_to_float(validator_trust_raw),
            "dividends": peru16_to_float(dividends_raw),
            "pruning_score": pruning_score,
            "axon": axon_info,
            "prometheus": prometheus_info,
            "weights": weights,
            "bonds": bonds,
        }

    neurons = r.vec(_one)
    r.assert_exhausted("NeuronInfoLite" if lite else "NeuronInfo")
    return neurons

"""Offline unit tests for pure-Python Substrate SCALE codec & Subtensor decoders."""

from __future__ import annotations

import pytest

from taopulse_audit.scale import (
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


def _encode_bytes_vec(raw: bytes) -> bytes:
    return encode_compact(len(raw)) + raw


def _encode_compact_u8_text(text: str) -> bytes:
    raw = text.encode("utf-8")
    return encode_compact(len(raw)) + b"".join(encode_compact(b) for b in raw)


def test_compact_integer_roundtrip_across_all_four_modes() -> None:
    samples = [0, 1, 63, 64, 16383, 16384, (1 << 30) - 1, 1 << 30, 10**18]
    for val in samples:
        encoded = encode_compact(val)
        reader = ScaleReader(encoded)
        assert reader.compact() == val
        reader.assert_exhausted(f"compact({val})")


def test_ss58_alice_canonical_encoding() -> None:
    alice_pubkey = bytes.fromhex(
        "d43593c715fdd31c61141abd04a99fd6822c8558854ccde39a5684e7a56da27d"
    )
    assert encode_ss58(alice_pubkey, prefix=42) == (
        "5GrwvaEF5zXb26Fz9rcQpDWS57CtERHpNehXCPcNoHGKutQY"
    )
    with pytest.raises(ValueError):
        encode_ss58(b"\x00" * 31)


def test_dynamic_info_decode_and_trailing_bytes_guard() -> None:
    assert decode_dynamic_info(b"\x00") is None

    acct = bytes(range(32))
    payload = (
        b"\x01"
        + encode_compact(7)
        + acct
        + acct
        + _encode_compact_u8_text("apex")
        + _encode_compact_u8_text("α")
        + encode_compact(99)
        + encode_compact(1000)
        + encode_compact(12)
        + encode_compact(0)
        + encode_compact(5_000_000_000)
        + encode_compact(8_000_000_000)
        + encode_compact(2_500_000_000)
        + encode_compact(100)
        + encode_compact(200)
        + encode_compact(300)
        + encode_compact(400)
        + encode_compact(0)
        + encode_compact(9_000_000_000)
        + encode_compact(42)
        + b"\x00"  # subnet_identity: None
        + (1 << 32).to_bytes(16, "little", signed=True)  # moving_price = 1.0
    )
    decoded = decode_dynamic_info(payload)
    assert decoded is not None
    assert decoded["netuid"] == 7
    assert decoded["subnet_name"] == "apex"
    assert decoded["token_symbol"] == "α"
    assert decoded["tao_in"] == 2.5
    assert decoded["moving_price"] == 1.0

    # Vec<Option<DynamicInfo>> skips None entries cleanly
    vec_payload = encode_compact(2) + b"\x00" + payload
    items = decode_all_dynamic_info(vec_payload)
    assert len(items) == 1 and items[0]["netuid"] == 7

    with pytest.raises(ValueError, match="trailing"):
        decode_dynamic_info(payload + b"\xff")


def test_subnet_hyperparams_decode_roundtrip() -> None:
    assert decode_subnet_hyperparams(b"\x00") is None
    body = (
        b"\x01"
        + encode_compact(10)
        + encode_compact(32767)
        + encode_compact(100)
        + encode_compact(1)
        + encode_compact(65535)
        + encode_compact(99)
        + encode_compact(10_000_000)
        + encode_compact(100_000_000)
        + encode_compact(0)
        + encode_compact(100)
        + encode_compact(100)
        + encode_compact(5000)
        + b"\x01"  # registration_allowed
        + encode_compact(2)
        + encode_compact(500_000)
        + encode_compact(1_000_000_000)
        + encode_compact(900_000)
        + encode_compact(1)
        + encode_compact(50)
        + encode_compact(64)
        + encode_compact(0)
        + encode_compact(10_000_000)
        + encode_compact(1)
        + b"\x01"  # commit_reveal_weights_enabled
        + encode_compact(58982)
        + encode_compact(45875)
        + b"\x00"  # liquid_alpha_enabled
    )
    hp = decode_subnet_hyperparams(body)
    assert hp is not None
    assert hp["tempo"] == 99
    assert hp["registration_allowed"] is True
    assert hp["commit_reveal_weights_enabled"] is True
    assert hp["liquid_alpha_enabled"] is False


def test_neuron_info_and_lite_decoding() -> None:
    acct = bytes([0x11] * 32)
    axon = (
        (1234).to_bytes(8, "little")
        + (700).to_bytes(4, "little")
        + ((127 << 24) | 1).to_bytes(16, "little")
        + (8091).to_bytes(2, "little")
        + bytes([4, 0, 0, 0])
    )
    prom = (
        (1234).to_bytes(8, "little")
        + (700).to_bytes(4, "little")
        + (0).to_bytes(16, "little")
        + (0).to_bytes(2, "little")
        + bytes([0])
    )
    common_head = (
        encode_compact(1)
        + acct
        + acct
        + encode_compact(0)
        + encode_compact(1)
        + b"\x01"
        + axon
        + prom
        + encode_compact(1)
        + acct
        + encode_compact(3_000_000_000)
        + encode_compact(10)
        + encode_compact(500_000_000)
        + encode_compact(65535)
        + encode_compact(32768)
        + encode_compact(65535)
        + encode_compact(65535)
        + encode_compact(0)
        + encode_compact(1200)
        + b"\x01"
    )
    full_tail = (
        encode_compact(2)
        + encode_compact(1)
        + encode_compact(30000)
        + encode_compact(2)
        + encode_compact(35535)
        + encode_compact(0)  # bonds
        + encode_compact(100)  # pruning_score
    )
    lite_tail = encode_compact(100)

    full = decode_neurons(common_head + full_tail, lite=False)
    lite = decode_neurons(common_head + lite_tail, lite=True)
    assert len(full) == 1 and len(lite) == 1
    assert full[0]["stake_tao"] == 3.0
    assert full[0]["axon"]["ip"] == "127.0.0.1"
    assert full[0]["weights"] == [[1, 30000], [2, 35535]]
    assert lite[0]["weights"] == []


def test_unit_conversions() -> None:
    assert rao_to_tao(1_500_000_000) == 1.5
    assert peru16_to_float(65535) == 1.0
    assert peru16_to_float(0) == 0.0

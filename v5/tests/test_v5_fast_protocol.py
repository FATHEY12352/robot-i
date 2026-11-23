import pytest
from core.fast_protocol import (
    PREAMBLE,
    BROADCAST_ID,
    compute_checksum,
    build_ping_packet,
    build_read_packet,
    build_write_packet,
    build_sync_write_positions,
    parse_response_packet,
    decode_telemetry_chunk,
)


def test_checksum_computation():
    # STS3215 inverted checksum: (~sum(body)) & 0xFF
    body = [0x01, 0x02, 0x01]  # ID 1, len 2, Ping
    chk = compute_checksum(body)
    assert (chk + sum(body)) & 0xFF == 0xFF


def test_build_ping_packet():
    pkt = build_ping_packet(servo_id=1)
    assert pkt[:2] == PREAMBLE
    assert pkt[2] == 0x01  # ID
    assert pkt[3] == 0x02  # Len
    assert pkt[4] == 0x01  # Inst Ping
    assert len(pkt) == 6


def test_build_sync_write():
    targets = {1: 2048, 2: 1500, 3: 3000}
    pkt = build_sync_write_positions(targets)
    assert pkt[:2] == PREAMBLE
    assert pkt[2] == BROADCAST_ID
    assert pkt[4] == 0x83  # INST_SYNC_WRITE
    assert len(pkt) > 10


def test_parse_response_packet():
    # Construct a valid response frame: FF FF 01 02 00 CHK
    cand = bytearray([0x01, 0x02, 0x00])
    chk = compute_checksum(cand)
    raw = PREAMBLE + bytes(cand) + bytes([chk])

    payload, err, rem = parse_response_packet(raw, expected_id=1)
    assert err == 0
    assert payload == b""
    assert rem == b""


def test_decode_telemetry():
    # 15-byte mock telemetry: pos=2048, spd=100, load=250, volt=12.2V(122), temp=38C, reg=0, stat=0, mob=0, curr=450mA
    raw = bytearray()
    raw.extend((2048).to_bytes(2, "little"))
    raw.extend((100).to_bytes(2, "little", signed=True))
    raw.extend((250).to_bytes(2, "little", signed=True))
    raw.append(122)
    raw.append(38)
    raw.append(0)
    raw.append(0)
    raw.append(0)
    raw.extend((450).to_bytes(2, "little", signed=True))

    telem = decode_telemetry_chunk(bytes(raw))
    assert telem["position"] == 2048
    assert telem["angle_deg"] == 180.0
    assert telem["voltage"] == 12.2
    assert telem["temp_c"] == 38
    assert telem["current_ma"] == 450
    assert telem["is_overheat"] is False

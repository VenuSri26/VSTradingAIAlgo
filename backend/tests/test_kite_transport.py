"""Wire-format and read-only contract tests. No credentials or network needed."""

from datetime import datetime, timezone
import json
from struct import pack, pack_into
from unittest.mock import Mock

import httpx
import pytest

from app import kite_reads, kite_socket
from app.kite_reads import KiteConnect, TokenException
from app.kite_socket import KiteTicker, decode


def packets():
    index = bytearray(32)
    pack_into(">II", index, 0, 256265, 2401100)
    pack_into(">I", index, 28, 1700000000)
    option = bytearray(184)
    pack_into(">II", option, 0, 258, 6510)
    for offset, value in [(16, 650), (48, 325), (60, 1700000001)]:
        pack_into(">I", option, offset, value)
    pack_into(">IIH", option, 64, 130, 6500, 3)
    pack_into(">IIH", option, 124, 260, 6520, 5)
    return pack(">HH", 2, 32) + index + pack(">H", 184) + option


def test_full_mode_depth_and_index():
    index, leg = decode(packets())
    assert index["instrument_token"] == 256265 and index["last_price"] == 24011
    assert index["exchange_timestamp"].timestamp() == 1700000000
    assert leg["exchange_timestamp"].timestamp() == 1700000001
    assert leg["volume_traded"] == 650 and leg["oi"] == 325
    assert leg["depth"]["buy"][0] == dict(quantity=130, price=65, orders=3)
    assert leg["depth"]["sell"][0] == dict(quantity=260, price=65.2, orders=5)
    assert len(leg["depth"]["sell"]) == 5
    assert decode(b"x") == []
    assert decode(pack(">HHII", 1, 8, 258, 123)) == []


@pytest.mark.parametrize("body", [b"", b"xx", packets()[:-1], packets() + b"x"])
def test_invalid_frame_rejected(body):
    with pytest.raises(ValueError):
        decode(body)


def test_reconnect_and_ignore_text(monkeypatch):
    socket = Mock()
    socket.recv.side_effect = [
        b"x",
        '{"type":"order","data":{}}',
        packets(),
        TimeoutError("sensitive"),
    ]
    from contextlib import nullcontext

    monkeypatch.setattr(
        kite_socket, "connect", Mock(side_effect=lambda *a, **k: nullcontext(socket))
    )
    ticker = KiteTicker("test", "dummy")
    ticker.on_connect = lambda ws, response: (
        ws.subscribe([258]),
        ws.set_mode("full", [258]),
    )
    ticker.on_ticks = Mock()
    ticker.on_error = Mock()
    ticker.on_close = Mock()
    ticker._stop.wait = Mock(side_effect=[False, True])
    ticker._run()
    assert ticker.on_ticks.call_count == 1 and ticker.on_close.call_count == 2
    assert "sensitive" not in str(ticker.on_error.call_args)
    assert [json.loads(call.args[0])["a"] for call in socket.send.call_args_list] == [
        "subscribe",
        "mode",
    ] * 2


def test_reads_and_login(monkeypatch):
    client = KiteConnect("key")
    responses = [
        httpx.Response(
            200, json={"status": "success", "data": {"access_token": "dummy"}}
        ),
        httpx.Response(
            200,
            text="instrument_token,exchange_token,lot_size,expiry,strike,tick_size,last_price\n258,1,65,2026-12-29,24000,0.05,65\n",
        ),
        httpx.Response(
            200,
            json={
                "status": "success",
                "data": {"NSE:NIFTY 50": {"timestamp": "2026-12-28 09:30:00"}},
            },
        ),
        httpx.Response(
            200,
            json={
                "status": "success",
                "data": {"candles": [["2026-12-28T09:15:00+0530", 1, 2, 1, 2, 65]]},
            },
        ),
        httpx.Response(403, text="do not log this"),
    ]
    request = Mock(side_effect=responses)
    monkeypatch.setattr(kite_reads.httpx, "request", request)
    client.set_access_token(client.generate_session("sample", "secret")["access_token"])
    assert client.instruments("NFO")[0]["expiry"].day == 29
    assert client.quote(["NSE:NIFTY 50"])["NSE:NIFTY 50"]["timestamp"].hour == 9
    stamp = datetime(2026, 12, 28, 4, tzinfo=timezone.utc)
    assert client.historical_data(256265, stamp, stamp, "3minute")[0]["volume"] == 65
    assert request.call_args.kwargs["params"]["from"].endswith("09:30:00")
    with pytest.raises(TokenException, match="session rejected"):
        client.profile()
    assert [c.args[0] for c in request.call_args_list] == [
        "POST",
        "GET",
        "GET",
        "GET",
        "GET",
    ]
    assert request.call_args_list[0].args[1] == "https://api.kite.trade/session/token"
    assert not any(c.kwargs["follow_redirects"] for c in request.call_args_list)
    assert not hasattr(client, "place_order")
    with pytest.raises(ValueError):
        client._request("/orders", session={})

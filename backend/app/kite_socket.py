"""Kite v3 full-mode binary market feed. Ignore all non-market text updates."""

from datetime import datetime
import json
import logging
from struct import unpack_from
from threading import Event, Thread
from urllib.parse import urlencode

from websockets.sync.client import connect
from app.market_time import IST


def decode(frame):
    if len(frame) == 1:
        return []  # heartbeat
    if len(frame) < 2:
        raise ValueError("Short header")
    (count,) = unpack_from(">H", frame)
    offset = 2
    rows = []
    for _ in range(count):
        if offset + 2 > len(frame):
            raise ValueError("Missing packet length")
        (size,) = unpack_from(">H", frame, offset)
        offset += 2
        if offset + size > len(frame):
            raise ValueError("Truncated quote")
        packet = frame[offset : offset + size]
        offset += size
        if size not in (32, 184):
            continue  # partial modes lack exchange time
        token, price = unpack_from(">II", packet)
        divisor = {3: 10000000, 6: 10000}.get(token & 255, 100)
        (stamp,) = unpack_from(">I", packet, 28 if size == 32 else 60)
        if not stamp or not price:
            continue
        row = dict(
            instrument_token=token,
            last_price=price / divisor,
            exchange_timestamp=datetime.fromtimestamp(stamp, IST),
        )
        if size == 184:
            row["average_traded_price"] = unpack_from(">I", packet, 12)[0] / divisor
            (row["volume_traded"],) = unpack_from(">I", packet, 16)
            (row["oi"],) = unpack_from(">I", packet, 48)
            depth = {"buy": [], "sell": []}
            for i in range(10):
                qty, value, orders = unpack_from(">IIH", packet, 64 + i * 12)
                depth["buy" if i < 5 else "sell"].append(
                    dict(quantity=qty, price=value / divisor, orders=orders)
                )
            row["depth"] = depth
        rows.append(row)
    if offset != len(frame):
        raise ValueError("Unexpected trailing data")
    return rows


class KiteTicker:
    MODE_FULL = "full"

    def __init__(self, api_key, access_token, reconnect=True):
        self._endpoint = "wss://ws.kite.trade/?" + urlencode(
            dict(api_key=api_key, access_token=access_token)
        )
        self._retry = reconnect
        self._stop = Event()
        self._socket = None

    def connect(self, threaded=True):
        if not threaded:
            raise ValueError("Background connection required")
        Thread(target=self._run, daemon=True, name="kite-read-only").start()

    def close(self):
        self._stop.set()
        socket = self._socket
        if socket:
            socket.close()

    def _send(self, action, value):
        socket = self._socket
        if not socket or self._stop.is_set():
            raise RuntimeError("Market socket offline")
        socket.send(json.dumps({"a": action, "v": value}))

    def subscribe(self, tokens):
        self._send("subscribe", tokens)

    def unsubscribe(self, tokens):
        self._send("unsubscribe", tokens)

    def set_mode(self, mode, tokens):
        if mode != self.MODE_FULL:
            raise ValueError("Full quotes required")
        self._send("mode", [mode, tokens])

    def _run(self):
        # A handshake URL contains secrets. Never send library debug logs or
        # raw provider errors to process logs, UI, notifications or callbacks.
        logger = logging.Logger("kite-private")
        logger.disabled = True
        delay = 2
        while not self._stop.is_set():
            try:
                with connect(
                    self._endpoint,
                    logger=logger,
                    proxy=None,
                    open_timeout=8,
                    close_timeout=2,
                    compression=None,
                    max_size=1048576,
                ) as socket:
                    self._socket = socket
                    if self._stop.is_set():
                        return
                    self.on_connect(self, None)
                    while not self._stop.is_set():
                        frame = socket.recv(timeout=15)
                        if isinstance(frame, str):
                            if json.loads(frame).get("type") == "error":
                                raise RuntimeError("Kite subscription rejected")
                            continue
                        ticks = decode(frame)
                        if ticks:
                            delay = 2
                            self.on_ticks(self, ticks)
            except Exception:
                if not self._stop.is_set():
                    self.on_error(self, 0, "Kite feed unavailable")
                    self.on_close(self, 0, "Kite feed disconnected")
            finally:
                self._socket = None
            if not self._retry or self._stop.wait(delay):
                return
            delay = min(delay * 2, 30)

"""Kite Connect v3. Authentication and explicit reads only, no order submission."""

import csv
from datetime import date, datetime
from hashlib import sha256
from io import StringIO
from urllib.parse import urlencode

import httpx

from app.market_time import IST


class TokenException(RuntimeError):
    pass


class PermissionException(RuntimeError):
    pass


class KiteConnect:
    def __init__(self, api_key, access_token=None, timeout=10):
        self._key = api_key
        self._token = access_token
        self._timeout = timeout

    def set_access_token(self, value):
        self._token = value

    def login_url(self):
        return "https://kite.zerodha.com/connect/login?" + urlencode(
            {"v": 3, "api_key": self._key}
        )

    def _request(self, path, *, params=None, session=None, csv_data=False):
        headers = {"X-Kite-Version": "3"}
        if session is not None:
            if path != "/session/token":
                raise ValueError("Only token exchange may POST")
        else:
            headers["Authorization"] = f"token {self._key}:{self._token}"
        try:
            response = httpx.request(
                "GET" if session is None else "POST",
                "https://api.kite.trade" + path,
                headers=headers,
                params=params,
                data=session,
                timeout=self._timeout,
                follow_redirects=False,
                trust_env=False,
            )
            if response.status_code in (401, 403):
                raise TokenException("Kite session rejected")
            if response.status_code != 200:
                raise RuntimeError(f"Kite HTTP {response.status_code}")
            if csv_data:
                return response.content.decode("utf-8-sig")
            body = response.json()
            if body.get("status") != "success":
                raise RuntimeError("Kite rejected request")
            return body["data"]
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            raise RuntimeError("Kite read failed: " + type(exc).__name__) from None

    def generate_session(self, request_token, api_secret):
        checksum = sha256((self._key + request_token + api_secret).encode()).hexdigest()
        return self._request(
            "/session/token",
            session=dict(
                api_key=self._key, request_token=request_token, checksum=checksum
            ),
        )

    def profile(self):
        return self._request("/user/profile")

    # Legacy read-only reconciliation. Desktop MarketReads exposes none of these.
    def orders(self):
        return self._request("/orders")

    def trades(self):
        return self._request("/trades")

    def positions(self):
        return self._request("/portfolio/positions")

    def instruments(self, exchange):
        if exchange not in {"NFO", "NSE", "BSE", "BFO", "MCX", "CDS"}:
            raise ValueError("Unknown exchange")
        text = self._request("/instruments/" + exchange, csv_data=True)
        rows = list(csv.DictReader(StringIO(text)))
        for row in rows:
            row["expiry"] = (
                date.fromisoformat(row["expiry"]) if row.get("expiry") else None
            )
            for field in ("instrument_token", "exchange_token", "lot_size"):
                row[field] = int(row[field])
            for field in ("last_price", "strike", "tick_size"):
                row[field] = float(row[field] or 0)
        return rows

    def ltp(self, symbols):
        return self._request("/quote/ltp", params={"i": list(symbols)})

    def quote(self, symbols):
        data = self._request("/quote", params={"i": list(symbols)})
        for row in data.values():
            for field in ("timestamp", "last_trade_time"):
                if row.get(field):
                    row[field] = datetime.fromisoformat(row[field])
        return data

    def historical_data(self, instrument_token, from_date, to_date, interval):
        if interval not in {
            "minute",
            "3minute",
            "5minute",
            "10minute",
            "15minute",
            "30minute",
            "60minute",
            "day",
        }:
            raise ValueError("Unsupported interval")

        def local(stamp):
            if stamp.tzinfo:
                stamp = stamp.astimezone(IST)
            return stamp.strftime("%Y-%m-%d %H:%M:%S")

        data = self._request(
            f"/instruments/historical/{int(instrument_token)}/{interval}",
            params={"from": local(from_date), "to": local(to_date)},
        )
        rows = []
        for stamp, op, high, low, close, volume, *extra in data["candles"]:
            row = dict(
                date=datetime.fromisoformat(stamp),
                open=op,
                high=high,
                low=low,
                close=close,
                volume=volume,
            )
            if extra:
                row["oi"] = extra[0]
            rows.append(row)
        return rows

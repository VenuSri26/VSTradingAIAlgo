"""Windows desktop feed. Only the supervisor refreshes the shared quote snapshot."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from math import isfinite
from pathlib import Path
from runpy import run_path
from threading import RLock
from time import monotonic, sleep

from .base import DataUnavailable
from .zerodha_client import ZerodhaDataSource, _exchange_timestamp_iso
from app.market_time import previous_session, IST, is_regular_nse_fo_day, nse_index_session_bounds

LOADER_HASH = "647995cd51ab0212af5b54bbfeb50031af7ee01b807b575aa4d5b835c2c35e34"
INDEX = "NSE:NIFTY 50"
VIX = "NSE:INDIA VIX"


class LoaderChanged(DataUnavailable):
    pass


def cache_owner_matches(path):
    """Diagnostic only. File ownership alone cannot establish DPAPI access."""
    try:
        import win32api
        import win32con
        import win32security as security
        owner = security.GetFileSecurity(str(path), security.OWNER_SECURITY_INFORMATION)
        token = security.OpenProcessToken(win32api.GetCurrentProcess(), win32con.TOKEN_QUERY)
        try:
            user = security.GetTokenInformation(token, security.TokenUser)[0]
            return user == owner.GetSecurityDescriptorOwner()
        finally:
            token.Close()
    except Exception:
        return None


def cache_evidence(path, stamp, now):
    saved = datetime.fromtimestamp(stamp / 1e9, IST)
    # Option Watch saves at login. This is an estimate, never proof of broker acceptance.
    cutoff = (saved + timedelta(days=1)).replace(hour=6, minute=0, second=0, microsecond=0)
    return dict(saved_at=saved.isoformat(), estimated_expiry=cutoff.isoformat(),
                past_expiry_window=now >= cutoff, same_windows_owner=cache_owner_matches(path))


def watch_loader(folder: Path):
    source = folder / "session_cache.py"
    if sha256(source.read_bytes()).hexdigest() != LOADER_HASH:
        raise LoaderChanged("Option Watch loader changed")
    return run_path(str(source))["load_session"](folder / ".kite-session.dpapi")


def session_open(now):
    day = now.astimezone(IST).date()
    start, end = nse_index_session_bounds(day)
    return is_regular_nse_fo_day(day) and start <= now < end


class MarketReads:
    """Expose market-data methods only. Cache repeated chart reads across tabs."""

    def __init__(self, sdk):
        self.__sdk = sdk
        self.lock = RLock()
        self.history = {}
        self.next_history = 0
        self.options = {}

    def indices(self):
        return self.__sdk.quote([INDEX, VIX])

    def instruments(self, exchange):
        return self.__sdk.instruments(exchange)

    def quote(self, symbols):
        # During refresh one request supplies the full supported strike window.
        if self.options is None:
            self.options = self.__sdk.quote(symbols)
        return self.options

    def historical_data(self, token, start, end, interval):
        key = (token, interval, round((end - start).total_seconds()))
        with self.lock:
            stamp, candles = self.history.get(key, (float('-inf'), None))
            if monotonic() - stamp > 45:
                sleep(max(0, self.next_history - monotonic()))
                self.next_history = monotonic() + .55
                try:
                    candles = self.__sdk.historical_data(token, start.astimezone(IST), end.astimezone(IST), interval)
                except Exception:
                    raise DataUnavailable("Historical quotes unavailable") from None
                self.history[key] = monotonic(), candles
            return candles


class SharedMarket(ZerodhaDataSource):
    """No profile, account, order, login or logout calls. Never use mock fallback."""

    def __init__(self, folder, max_age, loader=watch_loader, factory=None, session_file=".kite-session.dpapi"):
        self.schedule = None
        self.session_file = session_file
        self.folder, self.max_age = folder, max_age
        self.loader, self.factory = loader, factory
        self.lock = RLock()
        self.generation = None
        self.next_check = 0
        self.was_open = False
        self._connected = False
        self._kite = None
        self._instrument_cache = self._instrument_cache_day = None
        self.prices = {}
        self.reason = "WAITING_FOR_SESSION"
        self.checked_at = None
        self.session_info = {}
        self._last_market_timestamp = None

    def _reset(self):
        self._connected = False
        self._kite = self.generation = self._last_market_timestamp = None
        self._instrument_cache = self._instrument_cache_day = None
        self.prices = {}

    def _refresh(self):
        now = datetime.now(timezone.utc)
        if self.schedule and self.schedule(now) == "OFF":
            self._reset()
            self.reason = "OUTSIDE_ANALYSIS_WINDOW"
            return
        try:
            path = self.folder / self.session_file
            stamp = path.stat().st_mtime_ns
        except OSError as exc:
            self._reset()
            self.session_info = {}
            self.checked_at = now.isoformat()
            self.reason = "SESSION_MISSING" if isinstance(exc, FileNotFoundError) else "SESSION_ACCESS_ERROR"
            return
        opened = self.schedule(now) == "MARKET" if self.schedule else session_open(now)
        just_opened = opened and not self.was_open
        self.was_open = opened
        if not just_opened and stamp == self.generation and monotonic() < self.next_check:
            return
        self.checked_at = now.isoformat()
        self.next_check = monotonic() + (5 if opened else 600)
        try:
            if stamp != self.generation or self._kite is None:
                self._reset()
                self.session_info = cache_evidence(path, stamp, now)
                pair = self.loader(self.folder)
                if not pair:
                    mismatch = self.session_info["same_windows_owner"] is False
                    self.reason = "WINDOWS_USER_MISMATCH" if mismatch else "SESSION_UNAVAILABLE"
                    self.generation = stamp
                    # Still check the file generation on every poll for atomic replacement.
                    self.next_check = monotonic() + (600 if mismatch else 60)
                    return
                factory = self.factory
                if factory is None:
                    from app.kite_reads import KiteConnect
                    factory = KiteConnect
                self._kite = MarketReads(factory(api_key=pair[0], access_token=pair[1], timeout=6))
                self.generation = stamp
            ticks = self._kite.indices()
            self.prices = {n: float(ticks[n]["last_price"]) for n in (INDEX, VIX)}
            stamps = [_exchange_timestamp_iso(ticks[n].get("timestamp")) for n in self.prices]
            if not all(stamps) or not all(isfinite(v) and v > 0 for v in self.prices.values()):
                raise DataUnavailable("Incomplete index quote")
            self._connected = True
            self._kite.options = None
            # Space the two quote calls even when the instrument master is cached.
            sleep(1.2)
            full = super().get_option_chain(atm_range=20)
            legs = [x for side in ("CE", "PE") for x in full["chain"][side]
                    if abs(x["strike"] - full["atm"]) <= 400]
            if not legs or not all(any(x["option_type"] == side and x["strike"] == full["atm"]
                                       for x in legs) for side in ("CE", "PE")):
                raise DataUnavailable("ATM pair unavailable")
            for leg in legs:
                if not leg["quote_timestamp"] or not leg["ltp"] or leg["ltp"] <= 0:
                    raise DataUnavailable("Incomplete option quote")
                stamps.append(leg["quote_timestamp"])
            if max(map(datetime.fromisoformat, stamps)) > datetime.now(timezone.utc):
                raise DataUnavailable("Future timestamp")
            self._last_market_timestamp = min(stamps)
            self.reason = None
        except Exception as exc:
            self._reset()
            self.generation = stamp
            self.next_check = monotonic() + 60
            self.reason = {"LoaderChanged": "SESSION_LOADER_CHANGED",
                           "TokenException": "SESSION_REJECTED",
                           "PermissionException": "DATA_PERMISSION_DENIED",
                           "DataUnavailable": "QUOTE_INCOMPLETE"}.get(type(exc).__name__, "FEED_UNAVAILABLE")

    def prior_levels(self, now):
        with self.lock:
            if self._kite is None:
                return None
            day = now.astimezone(IST).date()
            prior = previous_session(day, getattr(self, "bounds", is_regular_nse_fo_day))
            if not prior:
                return None
            bars = self._kite.historical_data(256265, now-timedelta(days=15), now, "day")
            past = [r for r in bars if r["date"].astimezone(IST).date() == prior]
            if len(past) != 1:
                return None
            values = {k: float(past[0][k]) for k in ("open", "high", "low", "close")}
            if (all(isfinite(v) for v in values.values()) and
                    all(0 < values["low"] <= values[k] <= values["high"] for k in ("open", "close"))):
                return dict(values, date=str(prior))

    def token_health(self):
        with self.lock:
            self._refresh()
            return self.status()

    def status(self):
        with self.lock:
            return self._status()

    def _status(self):
        now = datetime.now(timezone.utc)
        stamp = self._last_market_timestamp
        age = (now - datetime.fromisoformat(stamp)).total_seconds() if stamp else None
        opened = self.schedule(now) == "MARKET" if self.schedule else session_open(now)
        fresh = self._connected and opened and age is not None and 0 <= age <= self.max_age
        info = dict(self.session_info)
        if info:
            info["past_expiry_window"] = now >= datetime.fromisoformat(info["estimated_expiry"])
        return dict(source=self.source_name, connected=self._connected, checked_at=self.checked_at,
                    session=info,
                    market_open=opened, fresh=fresh, oldest_quote=stamp, age_sec=age,
                    reason=self.reason or (None if fresh else "STALE" if opened else "MARKET_CLOSED"))

    def _price(self, symbol):
        with self.lock:
            if not self._connected:
                raise DataUnavailable(self.reason or "Session unavailable")
            return self.prices[symbol]

    def get_spot(self):
        return self._price(INDEX)

    def get_vix(self):
        return self._price(VIX)

    def get_option_chain(self, atm_range=5):
        with self.lock:
            stamp = self._last_market_timestamp
            try:
                return super().get_option_chain(atm_range)
            finally:
                self._last_market_timestamp = stamp

    def get_ohlc(self, timeframe, lookback):
        with self.lock:
            state = self._status()
            if not state["fresh"]:
                raise DataUnavailable(state["reason"] or "Feed unavailable")
            stamp = self._last_market_timestamp
            try:
                return super().get_ohlc(timeframe, lookback)
            finally:
                self._last_market_timestamp = stamp

    def get_last_tick_timestamp(self):
        with self.lock:
            return super().get_last_tick_timestamp()

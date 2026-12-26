"""Identity of a Nifty option as returned by the provider instrument master."""

from dataclasses import dataclass
from datetime import date
from typing import Literal


@dataclass(frozen=True)
class OptionContract:
    symbol: str
    token: int
    expiry: date
    side: Literal["CE", "PE"]
    strike: int
    lot_size: int

    def __post_init__(self):
        if (
            self.side not in ("CE", "PE") or not isinstance(self.symbol, str)
            or not self.symbol.startswith("NIFTY") or not self.symbol.endswith(self.side)
            or not isinstance(self.expiry, date)
            or any(type(value) is not int or value <= 0 for value in (self.token, self.strike, self.lot_size))
        ):
            raise ValueError("Invalid Nifty option contract")

    @classmethod
    def from_dict(cls, payload: dict):
        return cls(
            symbol=payload["symbol"], token=payload["token"], expiry=date.fromisoformat(payload["expiry"]),
            side=payload["side"], strike=payload["strike"], lot_size=payload["lot_size"],
        )

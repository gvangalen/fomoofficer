"""Resolve and explain an explicitly dated, owner-scoped Paper snapshot."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
import re
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


MONTHS = ("januari", "februari", "maart", "april", "mei", "juni", "juli",
          "augustus", "september", "oktober", "november", "december")
WEEKDAYS = ("maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag")


def historical_time_zone(name: str | None) -> ZoneInfo:
    try:
        return ZoneInfo(name or "Europe/Amsterdam")
    except (ZoneInfoNotFoundError, TypeError, ValueError):
        return ZoneInfo("Europe/Amsterdam")


def requested_historical_paper_day(message: str, *, today: date | None = None,
                                   time_zone: str | None = None) -> tuple[date, bool] | None:
    today = today or datetime.now(historical_time_zone(time_zone)).date()
    if not re.search(r"\bPaper[-\s]+portefeuille\b", message, re.I):
        return None
    if not re.search(r"\b(?:stond|was|waarde|cash|kas|positie\w*|bezit)\b", message, re.I):
        return None
    iso = re.search(r"\b(20\d{2})-(\d{2})-(\d{2})\b", message)
    dutch = re.search(r"\b([0-3]?\d)\s+(" + "|".join(MONTHS)
                      + r")(?:\s+(20\d{2}))?\b", message, re.I)
    try:
        if iso:
            day = date(int(iso.group(1)), int(iso.group(2)), int(iso.group(3)))
        elif dutch:
            year = int(dutch.group(3)) if dutch.group(3) else today.year
            day = date(year, MONTHS.index(dutch.group(2).lower()) + 1, int(dutch.group(1)))
            if not dutch.group(3) and day > today:
                day = day.replace(year=year - 1)
        else:
            return None
    except ValueError:
        return None
    if day >= today:
        return None
    named_weekday = re.search(r"\b(" + "|".join(WEEKDAYS) + r")(?:avond|ochtend|middag)?\b", message, re.I)
    if named_weekday and WEEKDAYS.index(named_weekday.group(1).lower()) != day.weekday():
        return None
    return day, bool(re.search(r"\b(?:avond|[a-z]+avond)\b", message, re.I))


def historical_day_utc_bounds(day: date, *, time_zone: str | None = None) -> tuple[datetime, datetime]:
    start = datetime(day.year, day.month, day.day, tzinfo=historical_time_zone(time_zone))
    return start.astimezone(ZoneInfo("UTC")), (start + timedelta(days=1)).astimezone(ZoneInfo("UTC"))


def _eur(value: Any) -> str | None:
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not amount.is_finite() or amount < 0:
        return None
    return f"€{amount:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def render_historical_paper_portfolio(
    result: dict[str, Any], *, day: date, evening: bool, asset: str | None,
    time_zone: str | None = None,
) -> str:
    rows = [item for item in result.get("results") or []
            if isinstance(item, dict) and item.get("scope") == "read_portfolio"
            and item.get("status") == "completed" and isinstance(item.get("data"), dict)]
    snapshot = rows[0]["data"].get("historical_snapshot") if len(rows) == 1 else None
    label = f"{day.day} {MONTHS[day.month - 1]} {day.year}"
    if not isinstance(snapshot, dict):
        return (f"Ik vind geen controleerbare Paper-portefeuillemeting voor {label}. "
                "Ik gebruik je huidige saldo niet als antwoord op die historische vraag. "
                "Controleer de waardeontwikkeling of het rapport van die datum.")
    observed = snapshot.get("captured_at")
    try:
        moment = datetime.fromisoformat(str(observed).replace("Z", "+00:00"))
        if moment.tzinfo is None:
            raise ValueError("snapshot_moment_unzoned")
        local = moment.astimezone(historical_time_zone(time_zone))
    except (TypeError, ValueError):
        return f"De Paper-portefeuillemeting voor {label} heeft geen betrouwbaar tijdstip. Controleer de waardeontwikkeling."
    if local.date() != day:
        return f"Ik vind geen Paper-portefeuillemeting op {label}. Controleer de waardeontwikkeling."
    total, cash, positions = (_eur(snapshot.get(key)) for key in
                              ("equity_eur", "cash_eur", "position_value_eur"))
    if not all((total, cash, positions)):
        return f"De Paper-portefeuillemeting voor {label} mist een controleerbaar bedrag. Controleer de waardeontwikkeling."
    time_label = local.strftime("%H:%M CET" if local.utcoffset() == timedelta(hours=1) else "%H:%M CEST")
    prefix = (f"Voor {label} heb ik geen avondmeting; de laatst beschikbare meting "
              f"van die dag hoort bij het uurvak vanaf {time_label}. " if evening and local.hour < 18 else
              f"Het Paper-portefeuilleuurvak van {label} vanaf {time_label} toont: ")
    answer = (f"{prefix}Totale waarde {total}, cash {cash} en posities {positions}.")
    if asset:
        saved = [item for item in snapshot.get("positions") or []
                 if isinstance(item, dict) and str(item.get("symbol") or "").upper() == asset]
        if saved and snapshot.get("position_coverage_complete") is True:
            try:
                quantity = sum(Decimal(str(item.get("quantity") or 0)) for item in saved)
                if not quantity.is_finite() or quantity < 0:
                    raise ValueError("invalid_quantity")
                qty = format(quantity.normalize(), "f").replace(".", ",")
                answer += f" De vastgelegde {asset}-botposities samen waren {qty} {asset}."
            except (InvalidOperation, TypeError, ValueError):
                answer += f" De {asset}-hoeveelheid kan ik uit deze meting niet bevestigen."
        else:
            answer += f" De {asset}-hoeveelheid kan ik uit deze meting niet bevestigen."
    return (answer + " Volgende controle: vergelijk deze meting met de eerstvolgende "
            "Paper-portefeuillemeting en bekijk apart of je botplan een nieuw voorstel maakte.")

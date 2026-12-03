# motore/tempo.py
"""Date di Torino: lettura da valori TOML o ISO, con fuso Europe/Rome."""
import re
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

ROME = ZoneInfo("Europe/Rome")
DATE_ONLY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ErroreTempo(ValueError):
    """Una data non valida."""


def rome_datetime(value, end: bool) -> datetime:
    """Parse a Turin date or date-time; date-only means the whole day.

    Accepts ISO strings and TOML values (date, naive or aware datetime)."""
    try:
        if isinstance(value, datetime):  # before date: datetime is a date subclass
            dt = value
        elif isinstance(value, date):
            return datetime.combine(value, time(23, 59, 59) if end else time(0, 0, 0), tzinfo=ROME)
        elif isinstance(value, str):
            if DATE_ONLY_RE.match(value):
                d = date.fromisoformat(value)
                return datetime.combine(d, time(23, 59, 59) if end else time(0, 0, 0), tzinfo=ROME)
            dt = datetime.fromisoformat(value)
        else:
            raise ErroreTempo(f"data non valida: {value!r}")
    except ValueError as e:
        raise ErroreTempo(f"data non valida: {value!r}") from e
    if dt.tzinfo is None:
        return dt.replace(tzinfo=ROME)
    # An explicit offset must be the real Turin offset at that moment.
    rome = dt.astimezone(ROME)
    if rome.utcoffset() != dt.utcoffset():
        raise ErroreTempo(f"{value!r}: lo scostamento non è quello di Torino in quella data ({rome.isoformat()})")
    return rome


def iso(dt: datetime) -> str:
    return dt.astimezone(ROME).replace(microsecond=0).isoformat()

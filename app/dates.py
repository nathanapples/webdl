"""Shows dates as 2026-11-20, however a site or engine gives them.

Known forms: 20261120, 2026-11-20T10:00:00Z, a Unix timestamp (seconds or milliseconds) and a
real datetime. Only fields that are named like a date are touched, so an id that looks like a
timestamp stays an id. A format written in a template, such as {date:%d.%m.%Y}, always wins.

app/static/index.html has the same rules (isDateKey / niceDate). Only the standard library, so it
runs in the app and in both engine environments.
"""
import re
from datetime import date, datetime, timedelta, timezone

FORMAT = "%Y-%m-%d"
KEY = re.compile(r"(^|_)(date|timestamp|created|published|uploaded|updated|modified)$|_(at|utc)$|[a-z](Date|At|Timestamp)$")
TEXT = re.compile(r"(\d{4})-(\d\d)-(\d\d)(?:[T ](\d\d):(\d\d)(?::(\d\d)(?:\.\d+)?)?\s*(Z|[+-]\d\d:?\d\d)?)?")


def is_date_key(key) -> bool:
    return bool(KEY.search(str(key)))


def parse(v):
    """The UTC datetime in a value, or None if it isn't clearly a date."""
    if isinstance(v, datetime):
        return v
    if isinstance(v, date):
        return datetime(v.year, v.month, v.day)
    if isinstance(v, bool) or not isinstance(v, (str, int, float)):
        return None
    s = str(v).strip()
    try:
        if re.fullmatch(r"(19|20)\d{6}", s):
            return datetime.strptime(s, "%Y%m%d")
        if re.fullmatch(r"\d{9,10}(\.\d+)?|\d{12,13}", s):
            n = float(s)
            return datetime(1970, 1, 1) + timedelta(seconds=n / 1000 if n > 1e11 else n)
        m = TEXT.fullmatch(s)
        if m:
            d = datetime(*(int(x or 0) for x in m.groups()[:6]))
            if m[7] and m[7] != "Z":
                off = datetime.strptime(m[7].replace(":", ""), "%z").utcoffset()
                d = (d.replace(tzinfo=timezone(off))).astimezone(timezone.utc).replace(tzinfo=None)
            return d
    except (ValueError, OverflowError):
        pass
    return None


def show(v, fmt=""):
    """A date value as text; anything that isn't a date comes back as plain text."""
    d = parse(v)
    return d.strftime(fmt or FORMAT) if d else str(v)


class _Nice:
    """Prints as 2026-11-20 but is still the original value for conversions, slices and maths."""

    def __str__(self):
        return show(self._raw)

    def __format__(self, spec):
        return show(self._raw, spec) if not spec or "%" in spec else format(self._raw, spec)


class _Int(_Nice, int):
    pass


class _Float(_Nice, float):
    pass


class _Str(_Nice, str):
    pass


class _DateTime(datetime):
    def __str__(self):
        return self.strftime(FORMAT)

    def __format__(self, spec):
        return self.strftime(spec or FORMAT)


def wrap(key, v):
    """The value to hand to a template: dates get their short form unless the template has a format."""
    if isinstance(v, datetime):
        return _DateTime(v.year, v.month, v.day, v.hour, v.minute, v.second, v.microsecond, v.tzinfo)
    if not is_date_key(key) or parse(v) is None:
        return v
    out = {int: _Int, float: _Float, str: _Str}.get(type(v))
    if out is None:
        return v
    out = out(v)
    out._raw = v
    return out

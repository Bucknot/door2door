"""Israeli calendar & holiday awareness (2025-2027) for clean workday filtering."""
from __future__ import annotations

import datetime as dt

# Major Israeli national/public holidays & eve days where bus schedules or traffic are abnormal.
# Dates span 2025-2027 (Gregorian) so historical queries stay accurate.
ISRAELI_HOLIDAYS: dict[str, tuple[str, str]] = {
    # 2025
    "2025-03-14": ("פורים", "Purim"),
    "2025-04-12": ("ערב פסח", "Passover Eve"),
    "2025-04-13": ("פסח", "Passover Day 1"),
    "2025-04-14": ("חול המועד פסח", "Chol HaMoed Passover"),
    "2025-04-15": ("חול המועד פסח", "Chol HaMoed Passover"),
    "2025-04-16": ("חול המועד פסח", "Chol HaMoed Passover"),
    "2025-04-17": ("חול המועד פסח", "Chol HaMoed Passover"),
    "2025-04-18": ("ערב שביעי של פסח", "Passover 7th Eve"),
    "2025-04-19": ("שביעי של פסח", "Passover 7th Day"),
    "2025-04-30": ("יום הזיכרון", "Yom HaZikaron"),
    "2025-05-01": ("יום העצמאות", "Independence Day"),
    "2025-06-01": ("ערב שבועות", "Shavuot Eve"),
    "2025-06-02": ("שבועות", "Shavuot"),
    "2025-09-22": ("ערב ראש השנה", "Rosh Hashanah Eve"),
    "2025-09-23": ("ראש השנה א׳", "Rosh Hashanah Day 1"),
    "2025-09-24": ("ראש השנה ב׳", "Rosh Hashanah Day 2"),
    "2025-10-01": ("ערב יום כיפור", "Yom Kippur Eve"),
    "2025-10-02": ("יום כיפור", "Yom Kippur"),
    "2025-10-06": ("ערב סוכות", "Sukkot Eve"),
    "2025-10-07": ("סוכות", "Sukkot"),
    "2025-10-08": ("חול המועד סוכות", "Chol HaMoed Sukkot"),
    "2025-10-09": ("חול המועד סוכות", "Chol HaMoed Sukkot"),
    "2025-10-10": ("חול המועד סוכות", "Chol HaMoed Sukkot"),
    "2025-10-11": ("חול המועד סוכות", "Chol HaMoed Sukkot"),
    "2025-10-12": ("חול המועד סוכות", "Chol HaMoed Sukkot"),
    "2025-10-13": ("הושענא רבה", "Hoshana Rabbah"),
    "2025-10-14": ("שמחת תורה", "Simchat Torah"),
    # 2026
    "2026-03-03": ("פורים", "Purim"),
    "2026-04-01": ("ערב פסח", "Passover Eve"),
    "2026-04-02": ("פסח", "Passover Day 1"),
    "2026-04-03": ("חול המועד פסח", "Chol HaMoed Passover"),
    "2026-04-04": ("חול המועד פסח", "Chol HaMoed Passover"),
    "2026-04-05": ("חול המועד פסח", "Chol HaMoed Passover"),
    "2026-04-06": ("חול המועד פסח", "Chol HaMoed Passover"),
    "2026-04-07": ("ערב שביעי של פסח", "Passover 7th Eve"),
    "2026-04-08": ("שביעי של פסח", "Passover 7th Day"),
    "2026-04-21": ("יום הזיכרון", "Yom HaZikaron"),
    "2026-04-22": ("יום העצמאות", "Independence Day"),
    "2026-05-21": ("ערב שבועות", "Shavuot Eve"),
    "2026-05-22": ("שבועות", "Shavuot"),
    "2026-09-11": ("ערב ראש השנה", "Rosh Hashanah Eve"),
    "2026-09-12": ("ראש השנה א׳", "Rosh Hashanah Day 1"),
    "2026-09-13": ("ראש השנה ב׳", "Rosh Hashanah Day 2"),
    "2026-09-20": ("ערב יום כיפור", "Yom Kippur Eve"),
    "2026-09-21": ("יום כיפור", "Yom Kippur"),
    "2026-09-25": ("ערב סוכות", "Sukkot Eve"),
    "2026-09-26": ("סוכות", "Sukkot"),
    "2026-09-27": ("חול המועד סוכות", "Chol HaMoed Sukkot"),
    "2026-09-28": ("חול המועד סוכות", "Chol HaMoed Sukkot"),
    "2026-09-29": ("חול המועד סוכות", "Chol HaMoed Sukkot"),
    "2026-09-30": ("חול המועד סוכות", "Chol HaMoed Sukkot"),
    "2026-10-01": ("חול המועד סוכות", "Chol HaMoed Sukkot"),
    "2026-10-02": ("הושענא רבה", "Hoshana Rabbah"),
    "2026-10-03": ("שמחת תורה", "Simchat Torah"),
    "2026-12-05": ("חנוכה", "Hanukkah"),
    "2026-12-06": ("חנוכה", "Hanukkah"),
    "2026-12-07": ("חנוכה", "Hanukkah"),
    "2026-12-08": ("חנוכה", "Hanukkah"),
    "2026-12-09": ("חנוכה", "Hanukkah"),
    "2026-12-10": ("חנוכה", "Hanukkah"),
    "2026-12-11": ("חנוכה", "Hanukkah"),
    "2026-12-12": ("חנוכה", "Hanukkah"),
    # 2027
    "2027-03-23": ("פורים", "Purim"),
    "2027-04-21": ("ערב פסח", "Passover Eve"),
    "2027-04-22": ("פסח", "Passover Day 1"),
    "2027-04-23": ("חול המועד פסח", "Chol HaMoed Passover"),
    "2027-04-24": ("חול המועד פסח", "Chol HaMoed Passover"),
    "2027-04-25": ("חול המועד פסח", "Chol HaMoed Passover"),
    "2027-04-26": ("חול המועד פסח", "Chol HaMoed Passover"),
    "2027-04-27": ("ערב שביעי של פסח", "Passover 7th Eve"),
    "2027-04-28": ("שביעי של פסח", "Passover 7th Day"),
    "2027-05-11": ("יום הזיכרון", "Yom HaZikaron"),
    "2027-05-12": ("יום העצמאות", "Independence Day"),
    "2027-06-10": ("ערב שבועות", "Shavuot Eve"),
    "2027-06-11": ("שבועות", "Shavuot"),
}

# Python weekday(): Mon=0, Tue=1, Wed=2, Thu=3, Fri=4, Sat=5, Sun=6
WEEKDAY_DOWS = ("Sun", "Mon", "Tue", "Wed", "Thu")
VALID_DOWS = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri")
PY_TO_DOW = {6: "Sun", 0: "Mon", 1: "Tue", 2: "Wed", 3: "Thu", 4: "Fri", 5: "Sat"}
DOW_TO_PY = {v: k for k, v in PY_TO_DOW.items()}


def normalize_days_of_week(
    days_of_week: list[str] | tuple[str, ...] | None = None,
    include_friday: bool = False,
) -> list[str]:
    """Return canonical ordered list of selected Israeli commute days ('Sun'..'Fri')."""
    if days_of_week is not None:
        cleaned = [d for d in VALID_DOWS if d in days_of_week]
        if cleaned:
            return cleaned
    base = list(WEEKDAY_DOWS)
    if include_friday:
        base.append("Fri")
    return base


def is_israeli_workday(d: dt.date) -> bool:
    return d.weekday() in (6, 0, 1, 2, 3)


def holiday_info(d: dt.date) -> tuple[str, str] | None:
    return ISRAELI_HOLIDAYS.get(d.isoformat())


def build_date_list(
    end_date: dt.date,
    num_days: int = 15,
    include_friday: bool = False,
    exclude_holidays: bool = True,
    start_date: dt.date | None = None,
    days_of_week: list[str] | tuple[str, ...] | None = None,
) -> tuple[list[dt.date], list[dict[str, str]]]:
    """
    Build a list of historical dates to analyze.
    If start_date is given, scans [start_date .. end_date].
    Otherwise walks backwards from end_date until num_days qualifying days are collected.
    If days_of_week is provided (e.g. ['Sun', 'Tue', 'Thu']), only those days of the week are collected.
    Returns (selected_dates_sorted_asc, skipped_holidays).
    """
    selected_dows = normalize_days_of_week(days_of_week, include_friday=include_friday)
    allowed_weekdays = {DOW_TO_PY[d] for d in selected_dows}

    selected: list[dt.date] = []
    skipped_holidays: list[dict[str, str]] = []

    if start_date is not None:
        cur = start_date
        while cur <= end_date:
            if cur.weekday() in allowed_weekdays:
                hol = holiday_info(cur)
                if exclude_holidays and hol is not None:
                    skipped_holidays.append({"date": cur.isoformat(), "he": hol[0], "en": hol[1]})
                else:
                    selected.append(cur)
            cur += dt.timedelta(days=1)
        return selected, skipped_holidays

    cur = end_date
    guard = 0
    # When filtering to 1-2 specific days of the week, we need to scan further back to collect num_days
    max_guard = max(120, num_days * (7 // max(1, len(allowed_weekdays)) + 3) + 35)
    while len(selected) < num_days and guard < max_guard:
        guard += 1
        if cur.weekday() in allowed_weekdays:
            hol = holiday_info(cur)
            if exclude_holidays and hol is not None:
                skipped_holidays.append({"date": cur.isoformat(), "he": hol[0], "en": hol[1]})
            else:
                selected.append(cur)
        cur -= dt.timedelta(days=1)

    selected.sort()
    skipped_holidays.sort(key=lambda x: x["date"])
    return selected, skipped_holidays

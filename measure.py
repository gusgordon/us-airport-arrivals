"""Rebuild the gate arrival distributions from the original quarterly source files."""

import csv
import hashlib
import io
import json
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from zipfile import ZipFile

FILES = [
    "61d657eb17f5b6f800ed2f05262a2223c5edf66fe7d9cfb3598c6664a34ed0b6",
    "203509350f574f81728ca51175a17360d0413aa990512f8e0c8f1342f5baf23a",
    "df860a15cf6fa004db86f9449bd17650492b10f0e3854a55acfcb517186f87b0",
]
# Scheduled, on time, late, canceled, diverted in the BTS monthly report.
CHECKS = [
    (631970, 438577, 173461, 16530, 3402),
    (608389, 434571, 159636, 11313, 2869),
    (570266, 434758, 128833, 4864, 1811),
]

OUT = Path(__file__).resolve().parent / "docs"
FIELDS = (
    "FlightDate",
    "Origin",
    "OriginCityName",
    "Dest",
    "DestCityName",
    "CRSArrTime",
    "ArrDelay",
    "ArrDel15",
    "Cancelled",
    "Diverted",
    "Flights",
)
MIN_ARRIVALS = 200
MIN_DATES = 60


def read_month(path, month):
    with path.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != FILES[month - 7]:
            raise ValueError(f"Expected the original 2026-{month:02} ZIP")
    with ZipFile(path) as archive:
        (member,) = [name for name in archive.namelist() if name.endswith(".csv")]
        with archive.open(member) as file:
            rows = csv.reader(io.TextIOWrapper(file, encoding="utf-8-sig", newline=""))
            header = next(rows)
            index = [header.index(field) for field in FIELDS]
            for row in rows:
                (
                    day,
                    origin,
                    city,
                    dst,
                    name,
                    clock,
                    delay,
                    late,
                    canceled,
                    diverted,
                    flights,
                ) = (row[i] for i in index)
                hour, minute = divmod(int(clock), 100)
                if (
                    not day.startswith(f"2026-{month:02}-")
                    or float(flights) != 1
                    or not 0 <= hour < 24
                    or not 0 <= minute < 60
                ):
                    raise ValueError(
                        "Unexpected flight date, count or local arrival time"
                    )
                c, d = float(canceled), float(diverted)
                if c not in (0, 1) or d not in (0, 1) or c + d > 1:
                    raise ValueError("Invalid cancellation/diversion flags")
                if c or d:
                    if delay or late:
                        raise ValueError("Unexpected arrival observation")
                    outcome = "c" if c else "d"
                else:
                    minutes = float(delay)
                    if not minutes.is_integer() or float(late) != (minutes >= 15):
                        raise ValueError("Inconsistent signed delay or threshold flag")
                    outcome = int(minutes)
                yield day, origin, city, dst, name, hour // 6, outcome


def packed(values):
    return {
        "canceled": values["c"],
        "diverted": values["d"],
        "minutes": sorted((k, n) for k, n in values.items() if isinstance(k, int)),
    }


def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, separators=(",", ":"), ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def collect(paths):
    names = {}
    dates = defaultdict(set)
    months = defaultdict(Counter)
    routes = defaultdict(lambda: defaultdict(Counter))
    days = defaultdict(lambda: defaultdict(Counter))
    national = Counter()
    for month, path in enumerate(paths, 7):
        totals = Counter()
        for day, origin, city, dst, name, window, outcome in read_month(path, month):
            for code, market in ((origin, city), (dst, name)):
                if (
                    len(code) != 3
                    or not code.isascii()
                    or not code.isalpha()
                    or code.upper() != code
                    or names.setdefault(code, market) != market
                ):
                    raise ValueError(f"Check airport code and city for {code}")
            if isinstance(outcome, int):
                dates[dst].add(day)
            totals[outcome] += 1
            routes[dst][origin, window][outcome] += 1
            months[dst, month][outcome] += 1
            days[dst][day][outcome] += 1
        on_time = sum(n for m, n in totals.items() if isinstance(m, int) and m < 15)
        late = sum(n for m, n in totals.items() if isinstance(m, int) and m >= 15)
        if (totals.total(), on_time, late, totals["c"], totals["d"]) != CHECKS[
            month - 7
        ]:
            raise ValueError(
                f"Month {month} disagrees with the published monthly totals"
            )
        national.update(totals)
        print(f"Verified {month:02}/2026 · {totals.total():,} scheduled", flush=True)

    coverage = []
    for dst in sorted(routes):
        n = sum(
            n
            for row in days[dst].values()
            for k, n in row.items()
            if isinstance(k, int)
        )
        seen = len(dates[dst])
        coverage.append(
            (dst, names[dst], n, seen, int(n >= MIN_ARRIVALS and seen >= MIN_DATES))
        )
        if not coverage[-1][-1]:
            continue
        weekdays = [Counter() for _ in range(7)]
        for day, counts in days[dst].items():
            weekdays[date.fromisoformat(day).weekday()].update(counts)
        dump(
            OUT / dst / "counts.json",
            {
                "destination": dst,
                "city": names[dst],
                "dates": seen,
                "origins": {
                    code: names[code] for code in sorted({o for o, _ in routes[dst]})
                },
                "groups": [
                    {"origin": o, "window": w, **packed(counts)}
                    for (o, w), counts in sorted(routes[dst].items())
                ],
                "months": [packed(months[dst, m]) for m in (7, 8, 9)],
                "weekdays": [packed(row) for row in weekdays],
            },
        )
    dump(OUT / "national.json", packed(national))
    with (OUT / "coverage.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(
            ["airport", "city", "measured", "dates_with_arrivals", "included"]
        )
        writer.writerows(coverage)
    print(
        sum(row[-1] for row in coverage),
        "airport reports from",
        len(coverage),
        "destinations",
    )


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("Usage: python3 measure.py july.zip august.zip september.zip")
    collect([Path(name) for name in sys.argv[1:]])

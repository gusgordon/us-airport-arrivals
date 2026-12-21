"""Render a static airport directory and public, shareable destination reports."""

import csv
import json
from collections import Counter, defaultdict
from html import escape

from measure import MIN_ARRIVALS, MIN_DATES, OUT

ROOT = "https://gusgordon.github.io/us-airport-arrivals/"
REPO = "https://github.com/gusgordon/us-airport-arrivals"
BTS = "https://www.transtats.bts.gov/"
SOURCE = BTS + "TableInfo.asp?QO_fu146_anzr=b0-gvzr&amp;gnoyr_VQ=FGJ"
PERIOD = "July–September 2026"
MIN_N = 30
WINDOWS = ("00:00–05:59", "06:00–11:59", "12:00–17:59", "18:00–23:59")
MONTHS = ("July", "August", "September")
WEEKDAYS = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)
COLUMNS = (
    "scheduled",
    "measured",
    "canceled",
    "diverted",
    "by_schedule",
    "within_14",
    "within_30",
    "within_60",
    "p50",
    "p75",
    "p90",
    "p95",
)
MARK = '<svg aria-hidden="true" viewBox="0 0 38 38" width="37" height="37" fill="none"><rect width="38" height="38" rx="10" fill="#17363a"/><g stroke="#caff76" stroke-width="2.6" stroke-linecap="round"><path d="M9 26h20M10 10l18 10m-11 0 6-3-2-8m-11 1-1 5"/></g></svg>'


def summarize(rows):
    hist = Counter()
    c = d = 0
    for row in rows:
        hist.update(dict(row["minutes"]))
        c += row["canceled"]
        d += row["diverted"]
    n = hist.total()
    result = {"scheduled": n + c + d, "measured": n, "canceled": c, "diverted": d}
    for label, cut in zip(COLUMNS[4:8], (0, 14, 30, 60), strict=True):
        result[label] = sum(count for minute, count in hist.items() if minute <= cut)
    cumulative = 0
    for delay, num in sorted(hist.items()):
        cumulative += num
        for q in (50, 75, 90, 95):
            if cumulative * 100 >= q * n:
                result.setdefault(f"p{q}", delay)
    return result


def csvrow(row):
    return [
        row.get(k) if not k.startswith("p") or row["measured"] >= MIN_N else None
        for k in COLUMNS
    ]


def share(num, den):
    return f"{num / den:.1%}"


def signed(num):
    return f"+{num}" if num > 0 else str(num).replace("-", "−")


def timing(num):
    if not num:
        return "on schedule"
    unit = "minute" if abs(num) == 1 else "minutes"
    return f"{abs(num)} {unit} {'early' if num < 0 else 'late'}"


def metadata():
    data = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "Arrival Windows · U.S. domestic gate arrivals, July–September 2026",
        "description": "Counts and signed gate delay percentiles from U.S. BTS reporting-carrier records, with 260 airport destinations, 6,144 directional routes and a coverage table for all 355 destinations.",
        "creator": {
            "@type": "Organization",
            "name": "Ignav",
            "url": "https://ignav.com/",
        },
        "url": ROOT + "methods/",
        "isBasedOn": SOURCE.replace("&amp;", "&"),
        "temporalCoverage": "2026-07-01/2026-09-30",
        "spatialCoverage": {"@type": "Place", "name": "United States"},
        "isAccessibleForFree": True,
        "variableMeasured": [
            "Scheduled flights",
            "Gate arrival delay in minutes",
            "Canceled flights",
            "Diverted flights",
        ],
        "distribution": [
            {
                "@type": "DataDownload",
                "name": label,
                "contentUrl": ROOT + file + ".csv",
                "encodingFormat": "text/csv",
            }
            for file, label in (
                ("airports", "Airport statistics"),
                ("routes", "Route statistics"),
                ("coverage", "Destination coverage"),
            )
        ],
    }
    return (
        '<script type="application/ld+json">'
        + json.dumps(data, ensure_ascii=False)
        + "</script>"
    )


def head(title, description, path=""):
    prefix = "../" if path else "./"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · Arrival Windows</title>
<meta name="description" content="{escape(description)}">
<link rel="canonical" href="{ROOT}{path}">
<link rel="icon" href="{prefix}mark.svg" type="image/svg+xml">
<link rel="stylesheet" href="{prefix}site.css">
<script src="{prefix}explore.js" defer></script>
{metadata() if path == "methods/" else ""}
</head>
<body>
<a class="skip" href="#report">Skip to report</a>
<header><nav aria-label="Main">
<a class="brand" href="{prefix}">{MARK}Arrival Windows</a>
<div><a href="{prefix}#airports">All airports</a><a href="{prefix}methods/">Methods</a><a href="{REPO}">Code ↗</a></div>
</nav></header>
<main id="report">
"""


def end(prefix="../"):
    return f"""</main>
<footer><div><strong>Arrival Windows</strong><span>U.S. domestic flights · Q3 2026</span></div>
<div><a href="{prefix}airports.csv" download>Airport CSV</a><a href="{prefix}coverage.csv" download>Coverage</a><a href="{prefix}methods/">How to cite</a></div></footer>
</body>
</html>
"""


def tile(label, value, helptext):
    return f'<div class="stat"><span>{label}</span><b>{value}</b><small>{helptext}</small></div>'


def hero_stats(row):
    n = row["measured"]
    return (
        '<div class="stats">'
        + "".join(
            [
                tile(
                    "50th percentile", signed(row["p50"]) + " min", "Median gate delay"
                ),
                tile(
                    "90th percentile",
                    signed(row["p90"]) + " min",
                    "At least 9 in 10 arrived by then",
                ),
                tile(
                    "95th percentile",
                    signed(row["p95"]) + " min",
                    "At least 19 in 20 arrived by then",
                ),
                tile(
                    "On schedule or early",
                    share(row["by_schedule"], n),
                    f"{row['by_schedule']:,} of {n:,} arrivals",
                ),
            ]
        )
        + "</div>"
    )


def distribution(row):
    n = row["measured"]
    stops = (
        0,
        row["by_schedule"],
        row["within_14"],
        row["within_30"],
        row["within_60"],
        n,
    )
    labels = (
        "Early or exact",
        "1–14 min late",
        "15–30 min late",
        "31–60 min late",
        "Over 60 min late",
    )
    stripes = ""
    figures = ""
    for i, label in enumerate(labels):
        count = stops[i + 1] - stops[i]
        stripes += f'<i class="tone{i}" style="width:{count / n:.6%}"></i>'
        figures += f'<div><span><i class="tone{i}"></i>{label}</span><b>{share(count, n)}</b><small>{count:,} flights</small></div>'
    return f"""<section><h2>When did flights reach the gate?</h2>
<div class="stripes" aria-hidden="true">{stripes}</div><div class="legend">{figures}</div>
<p class="note">In {row["scheduled"]:,} scheduled flights, {row["canceled"]:,} were canceled ({share(row["canceled"], row["scheduled"])}) and {row["diverted"]:,} were diverted ({share(row["diverted"], row["scheduled"])}). The distribution uses the remaining {n:,} arrivals. Each flight counts once.</p></section>"""


def compare_table(first, items, kind, search=False):
    controls = ""
    if search:
        controls = f"""<div class="tools" hidden><label>Filter {first.lower()}<input type="search" id="filter" placeholder="Airport code or city" autocomplete="off"></label>
<label>Sort by<select id="sort"><option value="count">Most arrivals</option><option value="name">Airport code</option><option value="p90">Shortest 90th percentile</option><option value="share">Highest share within 30 min</option></select></label>
<output id="total" aria-live="polite"></output></div>"""
    body = []
    for name, label, row in items:
        n = row["measured"]
        values = ("—", "—", "—")
        attrs = ""
        if n >= MIN_N:
            rate = row["within_30"] / n
            values = (
                signed(row["p50"]),
                signed(row["p90"]),
                share(row["within_30"], n),
            )
            attrs = f' data-p90="{row["p90"]}" data-share="{rate:.10f}"'
        body.append(
            f'<tr data-name="{escape(name)}" data-count="{n}"{attrs}><th scope="row">{label}</th><td>{n:,}</td><td>{values[0]}</td><td>{values[1]}</td><td>{values[2]}</td><td>{row["canceled"]:,}</td><td>{row["diverted"]:,}</td></tr>'
        )
    return f"""{controls}
<div class="scroll" tabindex="0" role="region" aria-label="{kind}">
<table><caption class="sr">{kind}, signed delays in minutes</caption>
<thead><tr><th scope="col">{first}</th><th scope="col">Measured</th><th scope="col">Median</th><th scope="col">90th pct.</th><th scope="col">≤ 30 min</th><th scope="col">Canceled</th><th scope="col">Diverted</th></tr></thead>
<tbody>{"".join(body)}</tbody></table></div>
<p class="note">Negative minutes mean early. The share within 30 minutes includes early flights. An em dash indicates fewer than {MIN_N} measured arrivals.</p>"""


def explore(data, summary):
    options = "".join(
        f'<option value="{o}">{o} · {escape(city)}</option>'
        for o, city in data["origins"].items()
    )
    times = "".join(
        f'<option value="{i}">{label}</option>' for i, label in enumerate(WINDOWS)
    )
    choices = [
        (0, "By schedule"),
        (14, "Under 15"),
        (30, "30 min"),
        (60, "60 min"),
        (summary["p90"], "90th pct."),
    ]
    buttons = "".join(
        f'<button type="button" data-min="{val}">{label}</button>'
        for val, label in choices
    )
    return f"""<section class="explore" id="explore" hidden>
<div class="controls">
<div class="eyebrow">Try a cutoff</div><h2>How many met the cutoff?</h2>
<p>Choose a route and scheduled local arrival time. Early flights always count.</p>
<div class="picks"><label>Flying from<select id="origin"><option value="">All origins</option>{options}</select></label>
<label>Arrival at {data["destination"]}<select id="window"><option value="">All hours</option>{times}</select></label></div>
<label for="limit">Minutes after schedule <b id="minutes">30</b></label>
<input id="limit" type="range" min="0" max="180" step="1" value="30">
<div class="choices">{buttons}</div></div>
<div class="answer"><div aria-live="polite" aria-atomic="true">
<div id="rate"></div><p id="result"></p>
<div class="gauge" aria-hidden="true"><span id="bar"></span></div>
<p id="compare"></p><p id="disruptions"></p></div>
<div class="actions"><a id="permalink" href="#explore">Link to this view</a><button id="reset" type="button">Reset</button></div>
</div></section>
<p class="note" id="fallback">Download <a href="counts.json">the minute counts</a> for custom thresholds. The interactive cutoff tool requires JavaScript.</p>"""


def by_count(items):
    return sorted(items, key=lambda x: (-x[2]["measured"], x[0]))


def table_place(code, city, linked):
    airport = f"<b>{code}</b><span>{escape(city)}</span>"
    return (
        f'<a class="place" href="{code}/">{airport}</a>'
        if linked
        else f'<div class="place">{airport}</div>'
    )


def stat_table(labels, rows, first, kind):
    return compare_table(
        first, [(k, k, r) for k, r in zip(labels, rows, strict=True)], kind
    )


def contrast(windows):
    morning, evening = windows[1], windows[3]
    if min(morning["measured"], evening["measured"]) < MIN_N:
        return "Read the scheduled times on the destination’s local clock. Sparse windows show counts only."
    return f"The 90th percentile was {timing(morning['p90'])} for flights due from 06:00 through 11:59 and {timing(evening['p90'])} for flights due from 18:00 through 23:59. Routes and carriers can differ across windows."


def destination(data, national, export):
    code, city = data["destination"], data["city"]
    group = data["groups"]
    all_flights = summarize(group)
    n = all_flights["measured"]
    count = all_flights["within_30"]
    p90 = all_flights["p90"]
    gap = p90 - national["p90"]
    diff = (
        f"{abs(gap)} minute{'s' if abs(gap) != 1 else ''} {'later' if gap > 0 else 'earlier'} than"
        if gap
        else "equal to"
    )
    name = escape(city)
    windows = [summarize(row for row in group if row["window"] == w) for w in range(4)]
    months = [summarize([row]) for row in data["months"]]
    weekdays = [summarize([row]) for row in data["weekdays"]]
    by_origin = defaultdict(list)
    for row in group:
        by_origin[row["origin"]].append(row)
    origins = []
    for o, rows in sorted(by_origin.items()):
        summary = summarize(rows)
        origins.append((o, table_place(o, data["origins"][o], False), summary))
        export.writerow([o, code, *csvrow(summary)])
    for view in (windows, months, weekdays, [r for _, _, r in origins]):
        if any(
            sum(record[k] for record in view) != all_flights[k] for k in COLUMNS[:8]
        ):
            raise ValueError(f"Subgroup totals differ for {code}")
    title = f"{code} arrival delays in {city} · Q3 2026"
    desc = f"{code} recorded {n:,} measured domestic arrivals. The median was {timing(all_flights['p50'])}. At least 90% arrived within {p90} minutes of schedule or early. Compare routes and time windows."
    html = (
        head(title, desc, code + "/")
        + f"""
<div class="intro">
<div class="eyebrow"><a href="../#airports">All airports</a> <span>/</span> Destination report <span>/</span> {PERIOD}</div>
<h1>{code} <span>{name}</span></h1>
<p>At least 9 in 10 measured domestic flights reached the gate by <strong>{p90} minutes after schedule</strong>. That cutoff was {diff} the national figure of {national["p90"]} minutes. A half-hour allowance covered {count:,} of {n:,} arrivals ({share(count, n)}).</p>
<p class="byline">Analysis by <a rel="author nofollow" href="https://ignav.com/">Ignav</a> · Data from the U.S. Bureau of Transportation Statistics · {data["dates"]} flight dates</p></div>
{hero_stats(all_flights)}
{explore(data, all_flights)}
{distribution(all_flights)}
<section><h2>Scheduled arrival time at {code}</h2><p>{contrast(windows)}</p>
{stat_table(WINDOWS, windows, "Local hour", "Arrival time windows")}</section>
<section id="origins"><h2>Where did flights to {code} start?</h2>
<p>Each row covers the final flight from one origin airport. The counts include all scheduled arrival times.</p>
{compare_table("Origin", by_count(origins), "Flights by origin", True)}</section>
<section><h2>How did the season change?</h2>
<p>Rows use the flight date in the monthly file. An overnight flight can arrive on the next calendar day.</p>
{stat_table(MONTHS, months, "Month", "Flights by month")}
<details><summary>Compare weekdays</summary>
{stat_table(WEEKDAYS, weekdays, "Flight day", "Flights by weekday")}</details></section>
<section class="source"><h2>Use the {code} data</h2>
<p>This is a historical sample of reporting carriers. Gate times leave out deplaning, baggage collection, terminal transfers and onward boarding. A percentile alone cannot tell you whether a particular connection will work.</p>
<p><a href="counts.json" download>Download {code} minute counts</a> · <a href="../methods/">Read the methods</a> · <a href="{SOURCE}">BTS source table</a></p>
<p>Already know how late the flight left? The <a href="https://gusgordon.github.io/flight-delay-recovery-mcp/">departure delay lookup</a> groups arrivals by time lost at departure.</p></section>"""
        + end()
    )
    (OUT / code / "index.html").write_text(html, encoding="utf-8")
    return all_flights


def directory(places, national):
    items = by_count(
        [(code, table_place(code, city, True), row) for code, city, _, row in places]
    )
    measured = sum(row["measured"] for _, _, _, row in places)
    routes = sum(num for _, _, num, _ in places)
    desc = f"Compare arrival delays at {len(places)} U.S. airports, with route and time filters for {PERIOD}. Download flight counts and test your own arrival cutoff."
    html = (
        head("U.S. airport arrival delays · Q3 2026", desc)
        + f"""
<div class="intro"><div class="eyebrow">U.S. domestic aviation <span>/</span> {PERIOD}</div>
<h1>How late did flights arrive?</h1>
<p>At least half of measured domestic flights reached the gate at least <strong>{abs(national["p50"])} minutes early</strong>. To cover nine in ten arrivals, the cutoff moved to <strong>{national["p90"]} minutes late</strong>. See how that changed by airport, origin and time of day.</p>
<p class="byline">Analysis by <a rel="author" href="https://ignav.com/">Ignav</a> · Data from the U.S. Bureau of Transportation Statistics · All {national["scheduled"]:,} reported flights</p></div>
{hero_stats(national)}
<section class="browse" id="airports"><div class="eyebrow">Airport directory</div>
<h2>Find a destination</h2>
<p>Choose an airport to test a cutoff. These {len(places)} reports cover {measured:,} measured arrivals on {routes:,} routes. The national figures include all 355 destinations.</p>
{compare_table("Airport", items, "Domestic arrivals by destination", True)}</section>
{distribution(national)}
<section class="source"><h2>Work with the data</h2>
<p>Compare signed gate delays across <a href="airports.csv">airports</a> or <a href="routes.csv">routes</a>. The <a href="methods/">methods</a> explain the reporting sample, exclusions and data checks. These observations describe a single quarter and cannot predict your next flight.</p>
<p>For a flight search app, see <a href="https://ignav.com/docs/solutions/flight-search-apps#arrival-history">how to match historical arrivals to an itinerary</a>.</p></section>"""
        + end("./")
    )
    (OUT / "index.html").write_text(html, encoding="utf-8")


def methods(national):
    downloads = " · ".join(
        f'<a href="{BTS}PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_{m}.zip">{month} ZIP</a>'
        for m, month in enumerate(MONTHS, 7)
    )
    html = (
        head(
            "Methods and downloads",
            "Source files, definitions, sample sizes and reproducible calculations for the July–September 2026 U.S. airport arrival study.",
            "methods/",
        )
        + f"""
<article class="reading">
<div class="intro"><div class="eyebrow">Research notes <span>/</span> {PERIOD}</div>
<h1>How we measured arrivals</h1><p>We asked how many minutes beyond the published schedule would have covered a given share of actual gate arrivals. A separate count records flights that were canceled or diverted.</p></div>
<section><h2>Source and scope</h2>
<p>We used the U.S. Bureau of Transportation Statistics (BTS) <a href="{SOURCE}">Reporting Carrier On-Time Performance table</a> for domestic flights in July, August and September 2026. Each row represents a scheduled flight reported by a participating carrier. An itinerary with two legs can contribute two observations.</p>
<p>The build checks each archive against its SHA-256 digest and verifies scheduled, on-time, late, canceled and diverted totals against the <a href="{BTS}HomeDrillChart_Month.asp?URL_SelectYear=2026&amp;URL_SelectMonth=9&amp;URL_Time=1">monthly summary</a>. The three files contain {national["scheduled"]:,} flights. Removing {national["canceled"]:,} cancellations and {national["diverted"]:,} diversions leaves {national["measured"]:,} measured arrivals.</p>
<p>{downloads}</p></section>
<section><h2>What the numbers mean</h2>
<p>Subtract the scheduled gate arrival from the reported gate arrival. The signed <a href="{BTS}Fields.asp?gnoyr_VQ=FGJ">ArrDelay field</a> gives whole minutes. Early arrivals retain their negative signs. For each deadline, count measured flights with a delay less than or equal to that deadline. Divide by the measured flight count.</p>
<p>For example, {national["within_14"]:,} of {national["measured"]:,} measured flights arrived less than 15 minutes late ({share(national["within_14"], national["measured"])}). Divide the same count by all {national["scheduled"]:,} scheduled flights and the result is {share(national["within_14"], national["scheduled"])}. Those two questions have different denominators. Our arrival shares answer the first.</p>
<p>Percentiles use the nearest rank. Sort all measured delays and take observation number ⌈p × n⌉, counting from one. With 211 observations, the 90th percentile is the 190th value. Ties can put more than 90% at or below that delay. We round displayed shares to one decimal place.</p>
<p>Arrival windows use the scheduled local time at the destination (<code>CRSArrTime</code>). A flight scheduled at 12:00 goes into 12:00–17:59 even if it arrives early. Months, weekdays and date counts use <code>FlightDate</code>. Airport codes stay separate even when they serve the same city.</p></section>
<section><h2>Which airports are included?</h2>
<p>Of the 355 destinations in the national figures, 260 had at least {MIN_ARRIVALS} measured flights across at least {MIN_DATES} distinct dates with a measured arrival. We publish a report for each of these airports. The <a href="../coverage.csv">coverage file</a> includes all destinations so you can check the thresholds.</p>
<p>We display counts but withhold shares and percentiles for groups below {MIN_N} measured arrivals. Both cutoffs are editorial choices. They do not guarantee statistical precision. The underlying counts are downloadable. An absent route and time combination has zero reported flights in this sample.</p>
<p>Weather, network changes, time of day and carrier mix can all affect comparisons. These results apply to the observed quarter. They measure arrival at the gate, without passenger transfer times, boarding cutoffs or baggage waits.</p></section>
<section><h2>Files and reuse</h2>
<ul><li><a href="../airports.csv">Airport CSV</a> contains one row per published destination.</li>
<li><a href="../routes.csv">Route CSV</a> contains one row for each observed direction into a published destination.</li>
<li><a href="../national.json">National counts</a> and a minute distribution for each airport, such as <a href="../ORD/counts.json">ORD</a>, support custom calculations. See the <a href="{REPO}#data-dictionary">data dictionary</a>.</li>
<li><a href="{REPO}#rebuild">Rebuild the study</a> using the source archives and Python.</li></ul>
<p>For a scheduled trip, use the <a href="https://ignav.com/docs/response-format">flight segment fields</a> to find the last leg’s origin, destination and scheduled local arrival. Use the operating airport pair for that leg, even if the trip began elsewhere.</p>
<h2>Suggested citation</h2>
<p>Ignav. <cite>Arrival Windows, U.S. domestic gate arrivals, July–September 2026</cite>. Analysis of U.S. Bureau of Transportation Statistics reporting-carrier data. Cite the specific airport report and include any origin, arrival window and cutoff you selected.</p></section></article>"""
        + end()
    )
    (OUT / "methods").mkdir(exist_ok=True)
    (OUT / "methods" / "index.html").write_text(html, encoding="utf-8")


def build():
    national = summarize(
        [json.loads((OUT / "national.json").read_text(encoding="utf-8"))]
    )
    places = []
    with (
        (OUT / "airports.csv").open("w", encoding="utf-8", newline="") as a,
        (OUT / "routes.csv").open("w", encoding="utf-8", newline="") as r,
    ):
        airports = csv.writer(a, lineterminator="\n")
        routes = csv.writer(r, lineterminator="\n")
        airports.writerow(
            ["airport", "city", "dates_with_arrivals", "origins", *COLUMNS]
        )
        routes.writerow(["origin", "destination", *COLUMNS])
        with (OUT / "coverage.csv").open(encoding="utf-8", newline="") as coverage:
            for item in csv.DictReader(coverage):
                if item["included"] != "1":
                    continue
                code = item["airport"]
                data = json.loads(
                    (OUT / code / "counts.json").read_text(encoding="utf-8")
                )
                row = destination(data, national, routes)
                count = len(data["origins"])
                airports.writerow(
                    [code, data["city"], data["dates"], count, *csvrow(row)]
                )
                places.append((code, data["city"], count, row))
    directory(places, national)
    methods(national)
    (OUT / ".nojekyll").touch()
    (OUT / "mark.svg").write_text(
        MARK.replace('aria-hidden="true"', 'xmlns="http://www.w3.org/2000/svg"') + "\n",
        encoding="utf-8",
    )
    urls = ["", "methods/", *(p[0] + "/" for p in places)]
    content = "".join(f"<url><loc>{ROOT}{slug}</loc></url>\n" for slug in urls)
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + content
        + "</urlset>\n",
        encoding="utf-8",
    )
    print(f"Rendered {len(places)} airports and {sum(p[2] for p in places):,} routes")


if __name__ == "__main__":
    build()

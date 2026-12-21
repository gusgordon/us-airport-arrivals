# Arrival Windows

[Explore 260 airports](https://gusgordon.github.io/us-airport-arrivals/) · [Download the route table](https://gusgordon.github.io/us-airport-arrivals/routes.csv) · [Read the methods](https://gusgordon.github.io/us-airport-arrivals/methods/)

How many minutes after schedule would have covered nine in ten domestic arrivals? In July through September 2026, the answer was 61 minutes across reporting U.S. carriers. At [Chicago O’Hare](https://gusgordon.github.io/us-airport-arrivals/ORD/) it was 94 minutes. At [Los Angeles](https://gusgordon.github.io/us-airport-arrivals/LAX/) it was 48.

Try [JFK to SFO after 6 p.m. with 17 minutes to spare](https://gusgordon.github.io/us-airport-arrivals/SFO/#explore?from=JFK&time=3&minutes=17). Of 676 scheduled flights, 32 were canceled and one diverted. Among the 643 measured flights, 408 reached the gate by the selected cutoff. Move the slider or change the origin, then use **Link to this view** to share a comparison. The calculation runs in the browser.

This [Ignav](https://ignav.com/) study uses public U.S. Bureau of Transportation Statistics [reporting-carrier records](https://www.transtats.bts.gov/TableInfo.asp?QO_fu146_anzr=b0-gvzr&gnoyr_VQ=FGJ). It describes gate arrivals in one historical quarter. A passenger still needs time to leave the plane, change terminals and reach the next gate. An airport percentile alone cannot determine a safe connection.

## Using these numbers

For a connecting trip, pick the segment that actually arrives at the airport of interest. Match its departure airport, arrival airport and scheduled local arrival clock using the [itinerary fields](https://ignav.com/docs/response-format). A 12:00 scheduled arrival belongs to the afternoon group, even if the plane got in early. The last leg’s origin may differ from the origin of the entire trip.

If departure delay is already known, [group flights by departure delay](https://ignav.com/docs/solutions/flight-search-apps#arrival-history) to ask how much time they recovered. The airport reports here include flights regardless of when they departed.

For a fixed deadline, use the [arrival window skill](skills/compare-arrival-windows/SKILL.md). It works from schedules and public counts. Try comparing a morning and evening flight from JFK to SFO with the same 17-minute allowance.

## Check a ride deadline

The [gate deadline tutorial](https://docs.page/gusgordon/us-airport-arrivals) shows why a flight scheduled for 18:33 would need to arrive three minutes early for an 18:30 cutoff. [Compare three Bay Area airports](https://docs.page/gusgordon/us-airport-arrivals/bay-area) to try a different ground allowance for each one.

The optional [Go reader and command](arrivals) apply that calculation to local files. You can use the fictional schedules included in the repository or the saved result of an [Ignav one-way flight search](https://ignav.com/docs/one-way). The command makes no network requests.

## Compare an earlier fare

[Try two fare quotes](https://gusgordon.github.io/us-airport-arrivals/fare-choice/) against a pickup deadline. How much would a missed van need to cost to justify paying $16 more? The [worked example](https://docs.page/gusgordon/us-airport-arrivals/fare-choice) includes exact fractions. A [comparison skill](skills/compare-flight-premiums/SKILL.md) walks through the assumptions and cases without a positive break-even point. You can obtain a fresh quote in the [Ignav playground](https://ignav.com/playground).

## Ask for a coverage target

How many minutes past schedule would have covered nine in ten flights, including cancellations and diversions? The [worked example](https://docs.page/gusgordon/us-airport-arrivals/gate-targets) compares the 579th and 609th observed delays on evening JFK–SFO flights. The two cutoffs differ by 55 minutes.

The optional local MCP server exposes one read-only tool, `gate_delay_cutoffs`. Pass two airport codes and an integer `target_percent` from 1 to 100 (default 90). Each recorded six-hour window has separate ranks and cutoffs for measured and scheduled flights. If a target needs more arrivals than were recorded, the scheduled cutoff is null. Groups with fewer than 30 measurements return counts alone.

Install [the MCPB release](https://github.com/gusgordon/us-airport-arrivals/releases/tag/mcp-v1.0.0) in a client that supports uv, or check out the `mcp-v1.0.0` tag. With [uv](https://docs.astral.sh/uv/) and Python 3.11 or later, replace the directory below with its absolute path and merge this entry into the client's configuration.

```json
{
  "mcpServers": {
    "arrival-windows": {
      "command": "uv",
      "args": ["run", "--locked", "--isolated", "--directory", "/path/to/us-airport-arrivals", "gate_targets.py"]
    }
  }
}
```

Try asking for JFK to SFO at 90%. For the 18–24 window the result is 93 minutes among measured arrivals and 148 across scheduled flights. The first run installs dependencies. The server only reads bundled historical counts. Use the [live flight search server](https://ignav.com/docs/mcp) separately for present-day options.

From the project root, `uv run --locked python coverage_table.py > coverage-90.csv` recreates the release table. Run `uv run --locked python -m unittest` to check both the study and the tool.

## Data dictionary

- [airports.csv](docs/airports.csv) covers 260 destinations with at least 200 measured flights across at least 60 distinct flight dates. These airports account for 1,754,949 measured gate arrivals.
- [routes.csv](docs/routes.csv) includes 6,144 directed pairs into those airports. Direction is significant. Each row includes all scheduled local arrival times.
- [coverage.csv](docs/coverage.csv) includes every destination, even those below the reporting thresholds. The national totals include all 355.
- [national.json](docs/national.json) and the individual airport files such as [SFO/counts.json](docs/SFO/counts.json) preserve whole-minute distributions. Each `minutes` array contains pairs of signed delay and frequency. Each group also has separate `canceled` and `diverted` counts.

In the airport and route tables, `scheduled` equals `measured` plus `canceled` plus `diverted`. The cumulative counts `by_schedule`, `within_14`, `within_30` and `within_60` include all early flights and those through the named threshold. They overlap. For an aggregate share, sum one of these columns, then divide by total measured arrivals. Leave a share undefined when that denominator is zero.

The columns `p50`, `p75`, `p90` and `p95` are signed minutes, with negative values for early arrivals. We take the observation at rank ⌈p × n⌉, counting from one, and leave percentile columns blank for groups with fewer than 30 measured flights. To combine groups, pool the underlying minute counts before computing the percentile.

In an airport JSON file, `groups` splits records by origin and scheduled local arrival time. Window numbers 0 through 3 represent the six-hour intervals starting at 00:00, 06:00, 12:00 and 18:00. A missing combination has zero records. The `months` array runs from July to September. The `weekdays` array runs from Monday to Sunday. Both use the BTS flight date. Each of the three arrays represents the same scheduled flights viewed a different way.

## Rebuild

Use Python 3.11 or later with the standard library. Download the original [July](https://www.transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_7.zip), [August](https://www.transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_8.zip) and [September](https://www.transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_9.zip) ZIP files. Save them with the names below. Leave them compressed.

```sh
python3 measure.py july.zip august.zip september.zip
python3 report.py
python3 -m unittest test_report
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open [the local site](http://127.0.0.1:8000/). The first step checks archive digests, signed delays, the federal 15-minute flag and the [monthly totals](https://www.transtats.bts.gov/HomeDrillChart_Month.asp?URL_SelectYear=2026&URL_SelectMonth=9&URL_Time=1). The renderer checks totals across groupings. The complete site lives under `docs/`.

The code is available under the [MIT license](LICENSE). Please cite the U.S. Bureau of Transportation Statistics as the original source when reusing the analysis.

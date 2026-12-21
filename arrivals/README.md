# Gate deadlines in Go

How many past flights reached the gate early enough to catch a ride? This package compares a cutoff with U.S. domestic arrival records from July through September 2026. It has no dependencies outside the Go standard library. The data stays separate so you can download just the airport you need.

## Try three flights

From this directory in the [Arrival Windows repository](https://github.com/gusgordon/us-airport-arrivals), run this command with Go 1.22 or later. The example uses synthetic schedules and actual historical counts.

```sh
go run ./cmd/gatecheck ../docs/SFO/counts.json 2027-01-20T18:30:00-08:00 < cmd/gatecheck/flights.json
```

| Scheduled arrival at SFO | Delay allowed | Historical arrivals meeting the cutoff |
| --- | ---: | ---: |
| 17:55 | 35 minutes | 408 of 500 |
| 18:05 | 25 minutes | 452 of 643 |
| 18:33 | 3 minutes early | 280 of 643 |

The [SFO report](https://gusgordon.github.io/us-airport-arrivals/SFO/) groups JFK flights by scheduled local arrival hour. The evening group starts at 18:00. Its 32 cancellations and one diversion are separate. The last two rows reuse the same 643 flights.

## Use a saved search

Pass the JSON body of an [Ignav one-way response](https://ignav.com/docs/one-way) on standard input. Keep it local. The program reads the last outbound [flight segment](https://ignav.com/docs/response-format) and prints the original one-based position. It skips unmatched airports and reports missing timestamps. It never uses a key or sends data over the network.

Set a gate deadline before running the command. For a pickup at 19:15 with 45 minutes to get to the vehicle, use 18:30 and include the correct date and UTC offset. Adjust the allowance for a different pickup point.

## Use the package

In a Go module run `go get github.com/gusgordon/us-airport-arrivals/arrivals@v1.0.0`. Call `arrivals.Parse` on the downloaded bytes of a destination's `counts.json`. Check `Destination()` against the itinerary before looking up the origin, scheduled local hour and time left.

```go
c, found := airport.Lookup("JFK", 18, -3*time.Minute)
```

An unknown combination returns `found == false`. A known group can have no measured arrivals. In either case leave the percentage empty. For small samples, show counts alone. [Compare different arrival times](https://ignav.com/docs/solutions/flight-search-apps#arrival-windows) and keep the time window, cutoff and sample size visible to the reader.

These frequencies describe a single quarter of U.S. Bureau of Transportation Statistics records. They do not account for missed connections or time outside the aircraft. See the [methods](https://gusgordon.github.io/us-airport-arrivals/methods/) for sample selection and attribution.

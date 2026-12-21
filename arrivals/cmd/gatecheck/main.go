// Command gatecheck reads a saved [one-way flight search] on standard input,
// applies one gate deadline to each itinerary, and prints historical counts.
// It runs offline. It needs no credentials and prints no booking references.
//
//	gatecheck SFO.json 2027-01-20T18:30:00-08:00 < flights.json
//
// Use the destination's [counts file] and a dated RFC 3339 deadline with a
// UTC offset. Deduct time needed after gate arrival before running the check.
// Rows use one-based itinerary numbers. A negative allowance means the flight
// must arrive early. A row without matching data gives a reason instead of a rate.
//
// The comparison uses only the last outbound [segment]. It cannot account
// for missing an incoming connection, changing terminals or collecting bags.
//
// [one-way flight search]: https://ignav.com/docs/one-way
// [counts file]: https://gusgordon.github.io/us-airport-arrivals/SFO/counts.json
// [segment]: https://ignav.com/docs/response-format
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"time"

	"github.com/gusgordon/us-airport-arrivals/arrivals"
)

type segment struct {
	Origin      string `json:"departure_airport"`
	Destination string `json:"arrival_airport"`
	Local       string `json:"arrival_time_local"`
	UTC         string `json:"arrival_time_utc"`
}

func describe(a *arrivals.Airport, deadline time.Time, legs []segment) string {
	if len(legs) == 0 {
		return "no outbound segments"
	}
	s := legs[len(legs)-1]
	if s.Destination != a.Destination() {
		return "different or missing destination"
	}
	local, err := time.Parse("2006-01-02T15:04:05", s.Local)
	if err != nil {
		return "missing or invalid local time"
	}
	utc, err := time.Parse(time.RFC3339, s.UTC)
	if err != nil {
		return "missing or invalid UTC time"
	}
	slack := deadline.Sub(utc)
	c, found := a.Lookup(s.Origin, local.Hour(), slack)
	if !found {
		return "no matching route and time window"
	}
	if c.Measured == 0 {
		return fmt.Sprintf("no measured arrivals  canceled %d  diverted %d", c.Canceled, c.Diverted)
	}
	return fmt.Sprintf("%s-%s %s  allowance %s  met %d/%d measured  canceled %d  diverted %d", s.Origin, s.Destination, s.Local, slack, c.Met, c.Measured, c.Canceled, c.Diverted)
}

func run(args []string, r io.Reader, w io.Writer) error {
	if len(args) != 2 {
		return errors.New("usage: gatecheck counts.json deadline-RFC3339 < flights.json")
	}
	deadline, err := time.Parse(time.RFC3339, args[1])
	if err != nil {
		return errors.New("deadline must include a date and UTC offset")
	}
	raw, err := os.ReadFile(args[0])
	if err != nil {
		return err
	}
	a, err := arrivals.Parse(raw)
	if err != nil {
		return err
	}
	var search struct {
		Itineraries []struct {
			Outbound struct{ Segments []segment }
		}
	}
	if err := json.NewDecoder(r).Decode(&search); err != nil || search.Itineraries == nil {
		return errors.New("expected a one-way search with an itineraries array")
	}
	for i, trip := range search.Itineraries {
		if _, err := fmt.Fprintf(w, "%d  %s\n", i+1, describe(a, deadline, trip.Outbound.Segments)); err != nil {
			return err
		}
	}
	return nil
}

func main() {
	if err := run(os.Args[1:], os.Stdin, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

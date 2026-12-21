// Package arrivals counts historical gate arrivals meeting a traveler's
// deadline. It reads one airport's [Arrival Windows] counts.json offline.
// The data covers domestic flights reported to the U.S. Bureau of
// Transportation Statistics from July through September 2026.
//
// Use the last segment into the airport. In [Ignav's flight format], match
// departure_airport and the hour of arrival_time_local. Subtract
// arrival_time_utc from the latest acceptable gate arrival to get the
// allowance. A negative allowance requires an early arrival.
//
// [Arrival Windows]: https://gusgordon.github.io/us-airport-arrivals/
// [Ignav's flight format]: https://ignav.com/docs/response-format
package arrivals

import (
	"encoding/json"
	"errors"
	"time"
)

// Counts keeps cancellations and diversions out of the measured denominator.
// Met is a subset of Measured. Show raw counts rather than percentages for
// fewer than 30 measured flights, as in the [comparison guide].
//
// [comparison guide]: https://ignav.com/docs/solutions/flight-search-apps#arrival-windows
type Counts struct {
	Met, Measured, Canceled, Diverted int
}

type key struct {
	origin string
	window int
}

type group struct {
	Origin             string
	Window             *int
	Canceled, Diverted int
	Minutes            [][]int
}

// Airport holds one destination's records by origin and scheduled arrival
// window. Lookups can share the same Airport across goroutines.
type Airport struct {
	destination string
	groups      map[key]group
}

// Parse reads the groups in a published airport file such as [SFO].
// Months and weekdays summarize the same flights and are ignored.
//
// [SFO]: https://gusgordon.github.io/us-airport-arrivals/SFO/counts.json
func Parse(data []byte) (*Airport, error) {
	var file struct {
		Destination string
		Groups      []group
	}
	if err := json.Unmarshal(data, &file); err != nil {
		return nil, err
	}
	if len(file.Destination) != 3 || len(file.Groups) == 0 {
		return nil, errors.New("arrivals: expected an airport counts file")
	}
	a := &Airport{file.Destination, make(map[key]group, len(file.Groups))}
	for _, g := range file.Groups {
		if g.Window == nil || *g.Window < 0 || *g.Window > 3 || len(g.Origin) != 3 {
			return nil, errors.New("arrivals: invalid origin or arrival window")
		}
		k := key{g.Origin, *g.Window}
		_, dup := a.groups[k]
		if dup || g.Canceled < 0 || g.Diverted < 0 || g.Minutes == nil {
			return nil, errors.New("arrivals: invalid or repeated group")
		}
		for _, pair := range g.Minutes {
			if len(pair) != 2 || pair[1] <= 0 {
				return nil, errors.New("arrivals: invalid delay frequency")
			}
		}
		a.groups[k] = g
	}
	return a, nil
}

// Destination returns the three-letter airport code in the file.
func (a *Airport) Destination() string { return a.destination }

// Lookup counts arrivals at or before the inclusive allowance past schedule.
// Use an uppercase origin and a scheduled local arrival hour from 0 through
// 23. Windows start at 00:00, 06:00, 12:00 and 18:00. The second result
// distinguishes missing coverage (false) from zero measured arrivals (true).
func (a *Airport) Lookup(origin string, hour int, allowance time.Duration) (Counts, bool) {
	g, ok := a.groups[key{origin, hour / 6}]
	if hour < 0 || hour > 23 || !ok {
		return Counts{}, false
	}
	// A cutoff 30 seconds before schedule needs at least one minute early.
	cutoff := int(allowance / time.Minute)
	if allowance%time.Minute < 0 {
		cutoff--
	}
	c := Counts{Canceled: g.Canceled, Diverted: g.Diverted}
	for _, pair := range g.Minutes {
		c.Measured += pair[1]
		if pair[0] <= cutoff {
			c.Met += pair[1]
		}
	}
	return c, true
}

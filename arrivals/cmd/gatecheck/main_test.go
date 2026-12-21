package main

import (
	"bytes"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestLastSegmentAndOffset(t *testing.T) {
	const file = `{"destination":"SFO","groups":[{"origin":"JFK","window":3,"canceled":2,"diverted":0,"minutes":[[-3,1],[0,2]]}]}`
	path := filepath.Join(t.TempDir(), "sfo.json")
	if err := os.WriteFile(path, []byte(file), 0600); err != nil {
		t.Fatal(err)
	}
	const flights = `{"itineraries":[
        {"id":"private","outbound":{"segments":[{"arrival_airport":"JFK"},{"departure_airport":"JFK","arrival_airport":"SFO","arrival_time_local":"2027-01-20T18:33:00","arrival_time_utc":"2027-01-21T02:33:00Z"}]}},
        {"outbound":{"segments":[{"arrival_airport":"SFO","arrival_time_local":"2027-01-20T18:33:00","arrival_time_utc":null}]}},
        {"outbound":{"segments":[{"arrival_airport":"OAK"}]}}
    ]}`
	const want = "1  JFK-SFO 2027-01-20T18:33:00  allowance -3m0s  met 1/3 measured  canceled 2  diverted 0\n2  missing or invalid UTC time\n3  different or missing destination\n"
	var out bytes.Buffer
	if err := run([]string{path, "2027-01-20T18:30:00-08:00"}, strings.NewReader(flights), &out); err != nil {
		t.Fatal(err)
	}
	if out.String() != want {
		t.Fatal(out.String())
	}
}

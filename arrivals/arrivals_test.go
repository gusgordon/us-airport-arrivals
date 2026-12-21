package arrivals_test

import (
	"fmt"
	"testing"
	"time"

	"github.com/gusgordon/us-airport-arrivals/arrivals"
)

const sample = `{"destination":"SFO","groups":[
    {"origin":"JFK","window":2,"canceled":2,"diverted":1,"minutes":[[-3,2],[0,12],[5,7],[6,8]]},
    {"origin":"JFK","window":3,"canceled":1,"diverted":0,"minutes":[]}
]}`

func ExampleAirport_Lookup() {
	a, err := arrivals.Parse([]byte(sample))
	if err != nil {
		panic(err)
	}
	result, found := a.Lookup("JFK", 17, 5*time.Minute)
	fmt.Println(found, result.Met, result.Measured, result.Canceled, result.Diverted)
	// Output: true 21 29 2 1
}

func TestWindowAndCutoff(t *testing.T) {
	a, err := arrivals.Parse([]byte(sample))
	if err != nil {
		t.Fatal(err)
	}
	for _, test := range []struct {
		hour          int
		slack         time.Duration
		met, measured int
		found         bool
	}{
		{11, 0, 0, 0, false},
		{12, -3*time.Minute - time.Nanosecond, 0, 29, true},
		{12, -3 * time.Minute, 2, 29, true},
		{17, -time.Second, 2, 29, true},
		{17, 0, 14, 29, true},
		{17, 6*time.Minute - time.Second, 21, 29, true},
		{18, 6 * time.Minute, 0, 0, true},
		{24, 0, 0, 0, false},
	} {
		c, found := a.Lookup("JFK", test.hour, test.slack)
		if found != test.found || c.Met != test.met || c.Measured != test.measured {
			t.Errorf("%+v: %+v, %t", test, c, found)
		}
	}
}

func TestInvalidFile(t *testing.T) {
	for _, file := range []string{
		`{}`,
		`{"destination":"SFO","groups":[{"origin":"JFK","minutes":[]} ]}`,
		`{"destination":"SFO","groups":[{"origin":"JFK","window":0,"minutes":[[10]]}]}`,
		`{"destination":"SFO","groups":[{"origin":"JFK","window":1,"minutes":[]},{"origin":"JFK","window":1,"minutes":[]}]}`,
	} {
		if _, err := arrivals.Parse([]byte(file)); err == nil {
			t.Errorf("accepted %s", file)
		}
	}
}

---
name: compare-arrival-windows
description: Compare U.S. domestic flights by how often they historically reached the gate within a selected number of minutes after schedule. Use for choosing between routes or arrival times before departure, including early and evening options.
license: MIT
---

# Compare scheduled arrival windows

Use the traveler’s own cutoff. A flight arriving 14 minutes late can meet an official on-time definition and still miss a ten-minute allowance. Distinguish a gate arrival from leaving the terminal, catching a train or boarding another flight.

## Set up the comparison

1. Read the last flight into the airport of interest. For [Ignav itineraries](https://ignav.com/docs/response-format), take that segment’s departure and arrival airports. Read the scheduled clock from `arrival_time_local` and keep its full date. Use `arrival_time_utc` for elapsed durations once both instants are in UTC. Leave the allowance unknown if a time zone or date needed for the calculation is unclear.
2. If the traveler supplies a deadline, subtract the scheduled gate arrival and their allowance for everything after arrival. Use the actual dates and time zones. For example, a 17:00 train, a 16:00 scheduled arrival and a 40-minute transfer leave 20 minutes. Recalculate for each flight. A negative result means an early arrival would be necessary.
3. For a like-for-like comparison, use the same cutoff across options only when the question calls for it. Avoid live searches unless requested. Keep itinerary IDs, passenger data and payment information out of public lookups.

## Read the historical counts

Use [Arrival Windows](https://gusgordon.github.io/us-airport-arrivals/) for U.S. domestic flights in July–September 2026. Choose the destination, exact origin and six-hour window starting at 00:00, 06:00, 12:00 or 18:00 local time. The start is inclusive. Match the scheduled time even if the flight arrived early.

- Set the minutes past schedule from 0 to 180. A delay exactly at the cutoff qualifies. For other thresholds, use the airport’s `counts.json` as described in the [methods](https://gusgordon.github.io/us-airport-arrivals/methods/). Sum the frequencies for signed minutes at or below the allowance. Round a fractional allowance down to a whole minute.
- Divide by all measured arrivals in that group. Keep canceled and diverted counts separate. For the share of all scheduled flights meeting a cutoff, include cancellations and diversions in the denominator only. Label the denominator you used. Show only counts below 30 measured arrivals. An empty sample cannot support a rate.
- If departure delay is already known, switch to [arrival history by departure delay](https://ignav.com/docs/solutions/flight-search-apps#arrival-history). Avoid presenting a whole-day figure as a result for a specific route and time.

## Report the comparison

Give each route, scheduled local window, cutoff, numerator and denominator. Mention the quarter, any excluded outcomes and relevant differences in the options. Historical frequencies cannot predict an individual flight or settle whether a transfer is feasible.

For JFK to SFO with a 17-minute cutoff, [morning arrivals](https://gusgordon.github.io/us-airport-arrivals/SFO/#explore?from=JFK&time=1&minutes=17) met it 362 times in 437 measured flights (82.8%). [Evening arrivals](https://gusgordon.github.io/us-airport-arrivals/SFO/#explore?from=JFK&time=3&minutes=17) met it 408 times in 643 (63.5%). There were six cancellations and one diversion in the morning, 32 cancellations and one diversion in the evening. The morning share was 19.4 percentage points higher using unrounded counts.

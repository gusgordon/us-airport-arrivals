---
name: compare-flight-premiums
description: Compare the extra cost of an earlier flight against the cost of missing a fixed pickup. Use when a traveler has two fares, an airport deadline and a possible fallback expense, or asks for the break-even premium.
license: MIT
---

# Compare flight premiums

A higher fare can buy an earlier arrival. Calculate the cost of a miss at which the premium breaks even under a stated scenario. Do not turn a historical sample into a forecast.

## Make the two options comparable

Use the traveler's actual quotes or their supplied scenario. For [one-way fares](https://ignav.com/docs/one-way), match the whole party, currency, cabin, baggage and required extras. Distinguish a verified quote from an estimate. Do not treat a missing or unverified price as free. A new search needs an explicit request.

Write down the pickup deadline and the traveler's allowance for everything after gate arrival. Convert the remaining gate deadline to a dated instant. Subtract the scheduled arrival instant for each flight. A negative allowance requires an early arrival. Use the last flight's [two airport codes and scheduled local clock](https://ignav.com/docs/response-format) for the historical match, even when a connection starts elsewhere.

## Test the cost of a miss

For same-day U.S. domestic options on the same final route, the [fare comparison](https://gusgordon.github.io/us-airport-arrivals/fare-choice/) includes July through September 2026 data. Keep account details, passenger data, keys and itinerary identifiers private. Use local timestamps only for a single unambiguous day. Decline a historical comparison if either route and time group is absent or has fewer than 30 measured arrivals.

1. For each option, take the count meeting its own cutoff and divide by **all scheduled flights** in the group, including cancellations and diversions. Let these fractions be A and B.
2. For the same nonnegative cost C on any miss, compare fare A + (1 − A) × C with fare B + (1 − B) × C. Show each ticket price separately. If a cancellation and a late gate arrival have different costs, the shared-cost model may be unsuitable.
3. When option A costs more and has a larger fraction, the break-even cost is the premium divided by A − B. Use unrounded fractions. Equal shares favor the lower fare at every cost. When the cheaper flight also has the larger share, there is no positive crossover. For equal fares, both tie at C = 0.
4. Give the counts, dates, assumptions and at least two plausible cost scenarios if supplied. Explain how the conclusion depends on the sample and cost. Do not assume differences are caused by schedule alone. Keep [booking link retrieval](https://ignav.com/docs/booking-links) separate and only proceed at the traveler's request.

## Example

For $245 and $229 fares with 408 of 514 and 452 of 676 scheduled flights meeting their cutoffs, the premium is $16. The break-even miss cost is about $127.86. At $100 the later option is lower. At $150 the earlier option is lower. [Reproduce the arithmetic](https://docs.page/gusgordon/us-airport-arrivals/fare-choice).

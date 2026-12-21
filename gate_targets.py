"""Compare coverage of measured arrivals and scheduled flights on one route."""

import json
from pathlib import Path
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field
from typing_extensions import TypedDict

SITE = "https://gusgordon.github.io/us-airport-arrivals/"
SCOPE = (
    "U.S. domestic reporting carriers, July–September 2026. Each row uses the "
    "scheduled arrival clock at the destination, from the start hour up to but "
    "excluding the end hour. Negative minutes mean early. Canceled and diverted "
    "flights can never meet the target. Show counts alone below 30 measured "
    "flights. Historical cutoffs cannot predict a journey or a connection."
)
FILES = {p.parent.name: p for p in Path(__file__).parent.glob("docs/???/counts.json")}
Airport = Annotated[
    str, Field(pattern="^[A-Za-z]{3}$", description="Airport code such as JFK")
]
Percent = Annotated[int, Field(strict=True, ge=1, le=100)]
server = MCPServer(
    "us-airport-arrivals",
    title="Arrival Windows",
    version="1.0.0",
    instructions=SCOPE,
    website_url=SITE,
    log_level="WARNING",
)


class Window(TypedDict):
    local_hours: str
    scheduled: int
    canceled: int
    diverted: int
    measured: int
    measured_needed: int
    scheduled_needed: int
    measured_cutoff_minutes: int | None
    scheduled_cutoff_minutes: int | None
    status: str


class Comparison(TypedDict):
    route: str
    target_percent: int
    windows: list[Window]
    scope: str
    data: str
    methods: str


def summarize(row, percent: int) -> Window:
    canceled = row["canceled"]
    diverted = row["diverted"]
    measured = sum(n for _, n in row["minutes"])
    scheduled = measured + canceled + diverted
    m = (measured * percent + 99) // 100
    s = (scheduled * percent + 99) // 100
    status = "available"
    if measured < 30:
        status = "small_sample"
    elif s > measured:
        status = "scheduled_target_unreachable"

    def cutoff(needed):
        if measured < 30:
            return None
        for delay, n in row["minutes"]:
            needed -= n
            if needed <= 0:
                return delay
        return None

    start = 6 * row["window"]
    return Window(
        local_hours=f"{start:02}-{start + 6:02}",
        scheduled=scheduled,
        canceled=canceled,
        diverted=diverted,
        measured=measured,
        measured_needed=m,
        scheduled_needed=s,
        measured_cutoff_minutes=cutoff(m),
        scheduled_cutoff_minutes=cutoff(s),
        status=status,
    )


def compare(origin: str, destination: str, target_percent: int) -> Comparison:
    src, dst = origin.upper(), destination.upper()
    if dst not in FILES:
        raise ToolError("Destination outside the 260-airport study.")
    counts = json.loads(FILES[dst].read_text(encoding="utf-8"))
    windows = [
        summarize(row, target_percent)
        for row in counts["groups"]
        if row["origin"] == src
    ]
    if not windows:
        raise ToolError("No scheduled flights in this direction in the study.")
    return Comparison(
        route=f"{src}-{dst}",
        target_percent=target_percent,
        windows=windows,
        scope=SCOPE,
        data=f"{SITE}{dst}/counts.json",
        methods=SITE + "methods/",
    )


@server.tool(
    annotations=ToolAnnotations(
        read_only_hint=True,
        destructive_hint=False,
        idempotent_hint=True,
        open_world_hint=False,
    )
)
def gate_delay_cutoffs(
    origin: Airport, destination: Airport, target_percent: Percent = 90
) -> Comparison:
    """Find the earliest signed delay in minutes covering a target share of flights.
    Use the two airports of one direct segment. Compare measured arrivals with all
    scheduled flights in each recorded six-hour window. Missing windows had no
    scheduled flights. A null scheduled cutoff can mean even every measured
    arrival falls short of the required count. Check status before comparing.
    """
    return compare(origin, destination, target_percent)


if __name__ == "__main__":
    server.run(transport="stdio")

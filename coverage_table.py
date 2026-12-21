"""Write the 90% coverage table in the release to standard output."""

import csv
import json
import sys

from gate_targets import FILES, Window, summarize


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["origin", "destination", *Window.__annotations__])
    for destination, path in sorted(FILES.items()):
        for group in json.loads(path.read_text(encoding="utf8"))["groups"]:
            window = summarize(group, 90)
            writer.writerow([group["origin"], destination, *window.values()])


if __name__ == "__main__":
    main()

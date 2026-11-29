#!/usr/bin/env python3

import os
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


README_PATH = Path("README.md")
UPCOMING_HEADING = re.compile(r"^## 📅 Upcoming Sessions(?: and Events)?$")
DATE_PATTERN = re.compile(r"(?<!\d)(\d{2}/\d{2}/\d{4})(?!\d)")
TIME_ZONE = ZoneInfo("Europe/Rome")


def remove_today_entries(readme: str, today: str) -> tuple[str, list[str]]:
    lines = readme.splitlines(keepends=True)
    section_start = next(
        (index for index, line in enumerate(lines) if UPCOMING_HEADING.match(line.strip())),
        None,
    )
    if section_start is None:
        raise ValueError(f"Could not find the upcoming sessions section in {README_PATH}")

    section_end = next(
        (
            index
            for index in range(section_start + 1, len(lines))
            if lines[index].startswith("## ")
        ),
        len(lines),
    )

    expired_entries = []
    updated_section = []
    index = section_start
    while index < section_end:
        line = lines[index]
        date_match = DATE_PATTERN.search(line)
        if line.lstrip().startswith("[") and date_match and date_match.group(1) == today:
            expired_entries.append(line.strip())
            index += 1
            if index < section_end and not lines[index].strip():
                index += 1
            continue

        updated_section.append(line)
        index += 1

    updated_lines = lines[:section_start] + updated_section + lines[section_end:]
    return "".join(updated_lines), expired_entries


def write_github_outputs(count: int, issue_title: str) -> None:
    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with open(output_path, "a", encoding="utf-8") as output:
            output.write(f"count={count}\n")
            output.write(f"issue_title={issue_title}\n")


def main() -> None:
    now = datetime.now(TIME_ZONE)
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" and now.hour != 19:
        print(f"Skipping scheduled run at {now:%H:%M} Europe/Rome; expected 19:00.")
        write_github_outputs(0, "")
        return

    with README_PATH.open("r", encoding="utf-8", newline="") as readme_file:
        readme = readme_file.read()
    today = now.strftime("%d/%m/%Y")
    updated_readme, expired_entries = remove_today_entries(readme, today)
    if not expired_entries:
        print(f"No upcoming entries dated {today}.")
        write_github_outputs(0, "")
        return

    with README_PATH.open("w", encoding="utf-8", newline="") as readme_file:
        readme_file.write(updated_readme)

    issue_title = f"Upcoming session follow-up: {now:%Y-%m-%d}"
    issue_body = (
        f"The following upcoming entry or entries dated **{today}** were removed "
        "from the Upcoming Sessions section in `README.md`:\n\n"
        + "\n".join(f"- {entry}" for entry in expired_entries)
        + "\n\nPlease create a technical session page with the slides, preview image, "
        "abstract, and any other relevant materials, where applicable."
    )
    runner_temp = Path(os.environ["RUNNER_TEMP"])
    (runner_temp / "expired-upcoming-sessions-issue.md").write_text(
        issue_body + "\n",
        encoding="utf-8",
    )

    print(f"Removed {len(expired_entries)} upcoming entry or entries dated {today}.")
    write_github_outputs(len(expired_entries), issue_title)


if __name__ == "__main__":
    main()

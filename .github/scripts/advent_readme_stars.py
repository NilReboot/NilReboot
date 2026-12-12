#!/usr/bin/env python3
"""Write an Advent of Code progress table into README.md.

Replaces the third-party k2bd/advent-readme-stars action. Standard library
only, so there is nothing to install and no dependency to trust.

Settings come from environment variables:
  AOC_SESSION         (required) session cookie value from adventofcode.com
  AOC_USER_ID         (required) your Advent of Code user ID
  AOC_LEADERBOARD_ID  private leaderboard to read (default: AOC_USER_ID)
  AOC_YEAR            event year (default: this year in December, else last year)
  AOC_HEADER_PREFIX   markdown heading above the table (default: "##")
  AOC_STAR_SYMBOL     symbol for a solved part (default: "⭐")
  AOC_README          file to update (default: README.md)

The table is written between these two lines in the README:
  <!--- advent_readme_stars table --->
  <!--- end advent_readme_stars table --->
If only the first line exists, the end marker is added after it.

On any error the script exits non-zero and leaves the README untouched.
"""

import datetime
import json
import os
import sys
import urllib.error
import urllib.request

START_MARKER = "<!--- advent_readme_stars table --->"
END_MARKER = "<!--- end advent_readme_stars table --->"
AOC_URL = "https://adventofcode.com"
# Advent of Code asks automated tools to identify themselves.
USER_AGENT = "github.com/NilReboot/NilReboot advent_readme_stars.py"


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    sys.exit(1)


def default_year(today):
    return today.year if today.month == 12 else today.year - 1


def fetch_leaderboard(year, leaderboard_id, session):
    url = f"{AOC_URL}/{year}/leaderboard/private/view/{leaderboard_id}.json"
    request = urllib.request.Request(
        url,
        headers={"Cookie": f"session={session}", "User-Agent": USER_AGENT},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        fail(f"Advent of Code returned HTTP {err.code} for {url}")
    except urllib.error.URLError as err:
        fail(f"could not reach Advent of Code: {err.reason}")
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        # An expired or wrong cookie gets an HTML page instead of JSON.
        fail("response was not JSON; the AOC_SESSION cookie has probably expired")


def stars_by_day(leaderboard, user_id):
    member = leaderboard.get("members", {}).get(str(user_id))
    if member is None:
        fail(f"user {user_id} is not a member of this leaderboard")
    progress = member.get("completion_day_level", {})
    return {int(day): set(parts) for day, parts in progress.items()}


def render_table(year, progress, header_prefix, star):
    lines = [f"{header_prefix} {year} Results", ""]
    if not progress:
        lines.append("No stars yet.")
        return lines
    lines.append("| Day | Part 1 | Part 2 |")
    lines.append("| :---: | :---: | :---: |")
    for day in range(1, max(progress) + 1):
        parts = progress.get(day, set())
        part1 = star if "1" in parts else " "
        part2 = star if "2" in parts else " "
        lines.append(f"| [Day {day}]({AOC_URL}/{year}/day/{day}) | {part1} | {part2} |")
    return lines


def replace_section(readme_text, table_lines):
    lines = readme_text.splitlines()
    starts = [i for i, line in enumerate(lines) if line.strip() == START_MARKER]
    if len(starts) != 1:
        fail(f"README must contain the line {START_MARKER!r} exactly once")
    start = starts[0]
    ends = [i for i, line in enumerate(lines) if line.strip() == END_MARKER]
    if len(ends) > 1 or (ends and ends[0] < start):
        fail(f"README has a misplaced or repeated {END_MARKER!r} line")
    end = ends[0] if ends else start + 1
    tail = lines[end + 1:] if ends else lines[start + 1:]
    new_lines = lines[: start + 1] + table_lines + [END_MARKER] + tail
    return "\n".join(new_lines) + "\n"


def main():
    session = os.environ.get("AOC_SESSION", "").strip()
    user_id = os.environ.get("AOC_USER_ID", "").strip()
    if not session:
        fail("AOC_SESSION is not set (add it as a repository secret)")
    if not user_id:
        fail("AOC_USER_ID is not set")
    leaderboard_id = os.environ.get("AOC_LEADERBOARD_ID", "").strip() or user_id
    year_text = os.environ.get("AOC_YEAR", "").strip()
    year = int(year_text) if year_text else default_year(datetime.date.today())
    header_prefix = os.environ.get("AOC_HEADER_PREFIX", "").strip() or "##"
    star = os.environ.get("AOC_STAR_SYMBOL", "").strip() or "⭐"
    readme_path = os.environ.get("AOC_README", "").strip() or "README.md"

    leaderboard = fetch_leaderboard(year, leaderboard_id, session)
    progress = stars_by_day(leaderboard, user_id)
    table = render_table(year, progress, header_prefix, star)

    with open(readme_path, encoding="utf-8") as f:
        old_text = f.read()
    new_text = replace_section(old_text, table)
    if new_text == old_text:
        print("README already up to date")
        return
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(new_text)
    total = sum(len(parts) for parts in progress.values())
    print(f"README updated: {total} stars for {year}")


if __name__ == "__main__":
    main()

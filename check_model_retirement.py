"""Fail when any model this Lambda uses shuts down within models.WARNING_DAYS days (see models.py).

Run by CI on every push and pull request, and daily on a schedule so a newly listed retirement is
reported even when nobody is changing the code. Exit code 1 means "move these models now".
"""
import sys
from datetime import datetime, timezone

import models


def main() -> int:
    today = datetime.now(timezone.utc).date()
    due = models.retiring_within(today)
    if not due:
        print(f"OK: no model in use shuts down within {models.WARNING_DAYS} days of {today}.")
        return 0

    print(f"Models that shut down within {models.WARNING_DAYS} days of {today}:")
    for user, model, shutdown in due:
        state = "ALREADY SHUT DOWN" if shutdown <= today else f"shuts down in {(shutdown - today).days} days"
        print(f"  {user}: {model} ({state}, {shutdown})")
    print("Move each one to a current model (see MIGRATION.md 'Model choice'), then this check passes.")
    return 1


if __name__ == "__main__":
    sys.exit(main())

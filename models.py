"""Every OpenAI model this Lambda calls, and when OpenAI has said each one stops working.

When OpenAI announces a retirement (they email the organization owner and list it on
https://platform.openai.com/docs/deprecations), add the model and its shutdown date to RETIREMENTS.
From 30 days before that date, `python check_model_retirement.py` fails -- in CI on every push and on
its daily schedule -- naming each character still on the model, until it is moved. After the date the
model is gone and every call to it fails, which is what took Blather and the Ambassador down when
gpt-4 retired.

Each character keeps choosing its own model in its own module (see characters/floyd.py for why that
choice is load-bearing); in_use() just collects them, so nothing here changes what runs.
"""
from datetime import date, timedelta
from typing import Dict, List, Tuple

# OpenAI's announced shutdown dates. gpt-4 is listed with the date this Lambda was found failing on
# it; the real shutdown was no later than that.
RETIREMENTS: Dict[str, date] = {
    "gpt-4": date(2026, 12, 17),
    "gpt-4o": date(2027, 1, 14),
    "gpt-4o-mini": date(2027, 1, 14),
    "gpt-4.1": date(2027, 1, 14),
    "gpt-4.1-mini": date(2027, 1, 14),
}

# How long before a shutdown the check starts failing.
WARNING_DAYS = 30


def in_use() -> Dict[str, str]:
    """The model each part of the Lambda calls, by name."""
    # Imported here so this module (and the check script) can be loaded without building clients.
    import rewrite_second_person
    from characters import ambassador, blather, floyd

    return {
        "floyd": floyd.MODEL,
        "rewrite": rewrite_second_person.MODEL,
        "blather": blather.MODEL,
        "ambassador": ambassador.MODEL,
    }


def retiring_within(today: date, days: int = WARNING_DAYS,
                    models: Dict[str, str] = None) -> List[Tuple[str, str, date]]:
    """(user, model, shutdown date) for each model in use that shuts down within `days` of `today`,
    or already has."""
    models = in_use() if models is None else models
    cutoff = today + timedelta(days=days)
    return sorted(
        (user, model, RETIREMENTS[model])
        for user, model in models.items()
        if model in RETIREMENTS and RETIREMENTS[model] <= cutoff
    )

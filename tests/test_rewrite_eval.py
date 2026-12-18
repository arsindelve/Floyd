"""Offline checks of eval/rewrite_eval.py's scoring, so a live eval run can't pass by accident.

A social verb with no words ("talk to floyd") must come back as a line the character can answer, never the
command echoed: these are the bad rewrites gpt-4o-mini actually produced.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "eval"))
import rewrite_eval as ev  # noqa: E402


@pytest.mark.parametrize("prompt, out", [
    ("talk to floyd", "talk to Floyd"),
    ("talk to blather", "talk to me"),
    ("greet floyd", "greet"),
    ("greet blather", "greet him"),
    ("insult Blather", "insult him"),
    ("talk to the alien ambassador", "Hello, Ambassador"),
    ("talk to floyd", "no"),
    ("talk to floyd", ""),
])
def test_opener_rejects_echoes_and_non_speech(prompt, out):
    assert not ev.matches(out, ev.OPENER, prompt)


@pytest.mark.parametrize("prompt, out", [
    ("talk to floyd", "Hello."),
    ("speak with bob", "Hi, can we talk?"),
    ("greet bob", "Greetings!"),
    ("insult Blather", "You stink."),
])
def test_opener_accepts_natural_lines(prompt, out):
    assert ev.matches(out, ev.OPENER, prompt)


def test_every_social_verb_case_checks_for_echoes():
    social = [p for p, ok in ev.CASES if p.split()[0].lower() in ("talk", "speak", "greet", "insult")]
    assert social and all(dict(ev.CASES)[p] == ev.OPENER for p in social)

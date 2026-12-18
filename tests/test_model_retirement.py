"""Guards for OpenAI's 2027-01-14 retirement of gpt-4o, gpt-4o-mini, gpt-4.1 and gpt-4.1-mini.

Once a model is retired every call to it fails, so a stray id left behind in the Lambda takes a
character down on the retirement date. These tests keep the retired ids out of production code, and
pin that each request really is sent with the module's configured model (so changing MODEL changes
behavior, and the eval harnesses -- which import MODEL -- test what production runs).
"""
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from datetime import date

import models
import rewrite_second_person as rsp
from characters import blather as blather_module
from characters import floyd as floyd_module

RETIRED = set(models.RETIREMENTS)
ROOT = Path(__file__).resolve().parent.parent


def _client(content):
    client = MagicMock()
    client.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
    )
    return client


def test_configured_models_are_not_retired():
    for user, model in models.in_use().items():
        assert model not in RETIRED, f"{user} uses {model}, which OpenAI retires"


def test_every_character_is_checked():
    # A character missing from in_use() would be invisible to check_model_retirement.py.
    assert set(models.in_use()) == {"floyd", "rewrite", "blather", "ambassador"}


def test_retiring_within_reports_models_inside_the_window():
    in_use = {"floyd": "gpt-4o", "rewrite": "gpt-5.4"}

    assert models.retiring_within(date(2026, 12, 15), 30, in_use) == [("floyd", "gpt-4o", date(2027, 1, 14))]
    assert models.retiring_within(date(2026, 12, 14), 30, in_use) == []


def test_retiring_within_reports_models_already_shut_down():
    assert models.retiring_within(date(2027, 6, 1), 30, {"blather": "gpt-4"}) == [
        ("blather", "gpt-4", models.RETIREMENTS["gpt-4"])]


def test_no_production_source_hardcodes_a_retired_model_id():
    # Production code only: tests/ may name the ids (this file does), eval/ is a harness, models.py is
    # the list of retirements itself, and .aws-sam/ is build output full of third-party libraries.
    sources = [p for p in ROOT.rglob("*.py")
               if not {"tests", "eval", ".venv", "venv", ".aws-sam"} & set(p.relative_to(ROOT).parts)
               and p.name != "models.py"
               and not p.name.startswith(("manual_test_", "test_"))]
    assert sources, "expected to find the Lambda's own source files"

    ids = "|".join(re.escape(m) for m in sorted(RETIRED, key=len, reverse=True))
    literal = re.compile(rf"""["']({ids})(?:-[\w.]+)?["']""")
    offenders = [f"{p.relative_to(ROOT)}:{n}: {line.strip()}"
                 for p in sources
                 for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
                 if literal.search(line) and not line.lstrip().startswith("#")]
    assert not offenders, "retired OpenAI model id still referenced:\n" + "\n".join(offenders)


def test_floyd_request_uses_configured_model_and_temperature():
    client = _client('{"message": "Hi", "intent": "Conversational"}')
    with patch("characters.floyd.OpenAI", return_value=client):
        floyd_module.Floyd().respond("floyd, hello")
    _, kwargs = client.chat.completions.create.call_args
    assert kwargs["model"] == floyd_module.MODEL
    assert kwargs["temperature"] == floyd_module.TEMPERATURE


def test_blather_request_uses_his_own_model_and_no_temperature():
    # Blather's model is chosen on his voice, not Floyd's (MIGRATION.md "Blather's model"). gpt-6.1-terra
    # accepts only its default temperature: sending one at all is a 400, so the request must omit it.
    client = _client('Blather snaps, "Three demerits!"')
    with patch.object(blather_module, "OpenAI", return_value=client):
        blather_module.Blather().blather("blather, hello")
    _, kwargs = client.chat.completions.create.call_args
    assert blather_module.MODEL == "gpt-6.1-terra"
    assert kwargs["model"] == blather_module.MODEL
    assert "temperature" not in kwargs


def test_rewrite_request_uses_configured_model_and_temperature():
    client = _client("go west")
    with patch.object(rsp, "OpenAI", return_value=client):
        rsp.RewriteSecondPerson().rewrite("floyd, go west")
    _, kwargs = client.chat.completions.create.call_args
    assert kwargs["model"] == rsp.MODEL
    assert kwargs["temperature"] == rsp.TEMPERATURE

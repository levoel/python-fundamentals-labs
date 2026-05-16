"""Тесты Pydantic-моделей."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from github_client.models import Issue


def test_issue_parses_minimal(make_issue_factory):
    raw = make_issue_factory(1)
    issue = Issue.model_validate(raw)
    assert issue.number == 1
    assert issue.state == "open"
    assert issue.user.login == "alice"


def test_issue_ignores_extra_fields(make_issue_factory):
    raw = make_issue_factory(2)
    raw["random_field"] = "anything"
    raw["score"] = 42.5
    issue = Issue.model_validate(raw)
    assert issue.number == 2


def test_issue_rejects_bad_state(make_issue_factory):
    raw = make_issue_factory(3)
    raw["state"] = "weird"
    with pytest.raises(ValidationError):
        Issue.model_validate(raw)

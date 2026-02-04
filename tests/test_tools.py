"""Unit tests for assistant tools. Mocks external APIs and filesystem where needed."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from tools.datetime_tool import get_datetime
from tools.finance import compound_interest


def test_compound_interest_basic() -> None:
    result = compound_interest.invoke({
        "principal": 1000.0,
        "rate_percent": 5.0,
        "time_years": 2.0,
        "compounds_per_year": 1,
    })
    assert "1102.50" in result or "1102.5" in result
    assert "102.50" in result or "102.5" in result
    assert "Principal" in result


def test_compound_interest_monthly() -> None:
    result = compound_interest.invoke({
        "principal": 1000.0,
        "rate_percent": 12.0,
        "time_years": 1.0,
        "compounds_per_year": 12,
    })
    assert "1126.83" in result
    assert "Compounds/year: 12" in result


def test_get_datetime_time() -> None:
    result = get_datetime.invoke({"what": "time"})
    assert ":" in result
    assert "AM" in result or "PM" in result


def test_get_datetime_date() -> None:
    result = get_datetime.invoke({"what": "date"})
    assert "-" in result or "," in result
    assert "202" in result  # year


def test_get_datetime_year() -> None:
    result = get_datetime.invoke({"what": "year"})
    assert result.strip().isdigit()
    assert 2020 <= int(result) <= 2030


def test_get_datetime_day() -> None:
    result = get_datetime.invoke({"what": "day"})
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    assert any(d in result for d in days)


def test_get_datetime_unknown_option() -> None:
    result = get_datetime.invoke({"what": "invalid"})
    assert "Unknown option" in result
    assert "date" in result or "day" in result
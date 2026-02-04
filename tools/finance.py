"""Compound interest calculator tool."""

from __future__ import annotations

import logging

from langchain_core.tools import tool

logger = logging.getLogger(__name__)


@tool
def compound_interest(
    principal: float,
    rate_percent: float,
    time_years: float,
    compounds_per_year: int = 1,
) -> str:
    """
    Calculate compound interest.

    Args:
        principal: Initial amount.
        rate_percent: Annual interest rate as a percentage (e.g. 5 for 5%).
        time_years: Duration in years.
        compounds_per_year: Times per year interest is compounded; default 1 (annual).

    Returns:
        Human-readable summary with final amount and interest earned.
    """
    r = rate_percent / 100.0
    amount = principal * (1 + r / compounds_per_year) ** (compounds_per_year * time_years)
    interest = amount - principal
    logger.info("compound_interest computed", extra={"principal": principal, "rate": rate_percent})
    return (
        f"Principal: {principal}, Rate: {rate_percent}%, Time: {time_years} years, "
        f"Compounds/year: {compounds_per_year} → Final amount: {amount:.2f}, Interest earned: {interest:.2f}"
    )

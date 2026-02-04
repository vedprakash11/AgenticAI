"""Compound interest calculator tool."""

from __future__ import annotations

import logging
import time

from langchain_core.tools import tool

from utils.metrics import record_tool_call

logger = logging.getLogger(__name__)


@tool
def compound_interest(
    principal: float,
    rate_percent: float,
    time_years: float,
    compounds_per_year: int = 1,
) -> str:
    """Calculate compound interest. Principal is the initial amount, rate_percent is the annual interest rate as a percentage (e.g. 5 for 5%), time_years is the duration in years, and compounds_per_year is how many times per year interest is compounded (default 1 for annual)."""
    start = time.perf_counter()
    logger.info("compound_interest invoked", extra={"principal": principal, "rate_percent": rate_percent, "time_years": time_years})
    r = rate_percent / 100.0
    amount = principal * (1 + r / compounds_per_year) ** (compounds_per_year * time_years)
    interest = amount - principal
    result = (
        f"Principal: {principal}, Rate: {rate_percent}%, Time: {time_years} years, "
        f"Compounds/year: {compounds_per_year} → Final amount: {amount:.2f}, Interest earned: {interest:.2f}"
    )
    record_tool_call("compound_interest", (time.perf_counter() - start) * 1000)
    return result

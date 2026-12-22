"""The daily loss limit must stop today's trading and release tomorrow's.

Chosen as a fraction of the day's opening balance rather than a cash figure:
on a small account a fixed dollar limit larger than the balance never triggers
at all, so the percentage form is the stricter of the two.

The subtle failure this guards against is the day never rolling over.
`start_of_day_balance` was captured once at initialize() and never again, so a
limit built naively on it is a once-ever limit: one bad day would halt the
engine permanently instead of resuming the next morning.
"""

from datetime import UTC, date, datetime, timedelta

import pytest
from agents.hand.execution import execute_order
from core.vault import RecursiveVault


def _vault(opening: int, current: int, pct: float = 0.50) -> RecursiveVault:
    v = RecursiveVault(test_mode=True)
    v.DAILY_LOSS_LIMIT_PCT = pct
    v.start_of_day_balance = opening
    v.current_balance = current
    v._sod_date = datetime.now(UTC).date()
    return v


def test_within_the_limit_trading_continues():
    v = _vault(opening=4000, current=2100)  # $19 lost against a $20 limit

    assert v.daily_loss_limit_breached() is False


def test_at_the_limit_trading_stops():
    v = _vault(opening=4000, current=2000)  # exactly 50% gone

    assert v.daily_loss_limit_breached() is True
    assert v.daily_loss_cents() == 2000
    assert v.daily_loss_limit_cents() == 2000


def test_a_profitable_day_never_counts_as_a_loss():
    v = _vault(opening=4000, current=6000)

    assert v.daily_loss_cents() == 0
    assert v.daily_loss_limit_breached() is False


def test_yesterdays_breach_does_not_block_today():
    """The trap: without a date rollover this halts the engine forever."""
    v = _vault(opening=4000, current=1000)  # 75% gone, limit breached
    assert v.daily_loss_limit_breached() is True

    v._sod_date = date.today() - timedelta(days=1)  # a new day begins

    assert v.daily_loss_limit_breached() is False, "yesterday's loss still blocks today"
    assert v.start_of_day_balance == 1000, "today should open at the surviving balance"


def test_the_new_day_opens_at_the_surviving_balance():
    """Tomorrow's limit is half of what is left, not half of what there was."""
    v = _vault(opening=4000, current=1000)
    v._sod_date = date.today() - timedelta(days=1)

    v.roll_day()

    assert v.daily_loss_limit_cents() == 500  # 50% of the remaining $10


def test_an_uninitialised_vault_does_not_refuse_everything():
    """0 >= 0 would otherwise make every trade a breach before initialize()."""
    v = _vault(opening=0, current=0)

    assert v.daily_loss_limit_breached() is False


def test_a_zero_limit_disables_the_check_rather_than_halting():
    v = _vault(opening=4000, current=0, pct=0.0)

    assert v.daily_loss_limit_breached() is False


@pytest.mark.asyncio
async def test_the_order_path_refuses_once_the_limit_is_reached():
    """The guard has to bind where money moves, not only in the vault."""
    v = _vault(opening=4000, current=2000)
    v.kill_switch_active = False
    v.HARD_FLOOR_CENTS = 0

    result = await execute_order(
        kalshi_client=object(), vault=v, ticker="TEST-MARKET", price=50, stake=100
    )

    assert result["success"] is False
    assert "Daily loss limit" in result["error"]


@pytest.mark.asyncio
async def test_an_order_is_allowed_while_inside_the_limit():
    """Guard must not be a permanent block: inside the limit, orders proceed."""
    v = _vault(opening=4000, current=3900)
    v.kill_switch_active = False
    v.HARD_FLOOR_CENTS = 0

    result = await execute_order(
        kalshi_client=None, vault=v, ticker="TEST-MARKET", price=50, stake=100
    )

    # Fails for the missing client, which proves it got past the limit check.
    assert "Daily loss limit" not in result["error"]
    assert "Kalshi client unavailable" in result["error"]

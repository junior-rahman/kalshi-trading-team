"""Capital rules: the balance, what is reserved, and when to stop.

Tracks the live balance and outstanding reservations, enforces a hard
floor below which no cycle runs, trips a kill switch at 85% of principal,
and locks the principal once the day's profit clears its threshold so the
engine trades only house money from then on.
"""

import asyncio
import os
from datetime import UTC, date, datetime

from core.constants import HARD_FLOOR_CENTS
from core.logger import get_logger
from core.shared_utils import (
    format_cents_to_dollars,
    get_env_float,
    validate_amount_not_exceeding,
    validate_positive_amount,
)

logger = get_logger("VAULT")


class RecursiveVault:
    """
    PROTOCOL: The Recursive Vault
    Hard-coded capital preservation lock.
    """

    def __init__(self, test_mode: bool = False, db_path: str | None = None):
        # Configuration from Env
        self.PRINCIPAL_CAPITAL_CENTS = int(os.getenv("VAULT_PRINCIPAL_CENTS", "30000"))
        self.DAILY_PROFIT_THRESHOLD_CENTS = int(os.getenv("VAULT_PROFIT_THRESHOLD_CENTS", "5000"))
        self.HARD_FLOOR_CENTS = HARD_FLOOR_CENTS
        self.KILL_SWITCH_THRESHOLD_PCT = 0.85
        # Stop trading for the rest of the day once this fraction of the day's
        # opening balance is gone. Expressed as a fraction rather than a cash
        # figure so it scales with the account: a fixed dollar limit larger
        # than the balance never triggers at all.
        self.DAILY_LOSS_LIMIT_PCT = get_env_float("VAULT_DAILY_LOSS_LIMIT_PCT", 0.50)
        # Explicit arg wins, then GHOST_VAULT_DB, then the production default.
        # Without this the path is unredirectable, so tests persist reservations
        # into the real database and leak them into each other.
        self.DB_PATH = db_path or os.getenv("GHOST_VAULT_DB", "engine/ghost_memory.db")
        self.test_mode = test_mode  # Skip persistence in test mode

        self.start_of_day_balance = 0
        self.current_balance = 0
        # The UTC date start_of_day_balance belongs to. Without it the opening
        # balance is captured once at initialize() and never again, so a
        # "daily" limit would be a once-ever limit that halts the engine
        # permanently after one bad day instead of resuming tomorrow.
        self._sod_date: date | None = None
        self.is_locked = False
        self.kill_switch_active = False
        self.initialized = False
        self._lock = asyncio.Lock()

        # Atomic balance tracking
        self._reserved_funds: int = 0  # Funds reserved for pending orders

        # Initialize DB Schema
        if not self.test_mode:
            self._ensure_db_schema()

    def roll_day(self, balance_cents: int | None = None) -> bool:
        """Start a new trading day if the UTC date has changed.

        Returns True when the opening balance was re-captured. Called before
        each daily-limit check so a halted day does not halt every day after it.
        """
        today = datetime.now(UTC).date()
        if self._sod_date == today:
            return False

        self._sod_date = today
        self.start_of_day_balance = (
            balance_cents if balance_cents is not None else self.current_balance
        )
        return True

    def daily_loss_cents(self) -> int:
        """How much of today's opening balance has been lost. Never negative."""
        return max(0, self.start_of_day_balance - self.current_balance)

    def daily_loss_limit_cents(self) -> int:
        """The most today may lose before trading stops."""
        return int(self.start_of_day_balance * self.DAILY_LOSS_LIMIT_PCT)

    def daily_loss_limit_breached(self) -> bool:
        """Whether today's losses have reached the limit.

        Rolls the day over first, so yesterday's breach does not block today.
        A limit of zero or a zero opening balance disables the check rather
        than halting everything, since 0 >= 0 would otherwise refuse every
        trade on an uninitialised vault.
        """
        self.roll_day()
        limit = self.daily_loss_limit_cents()
        if limit <= 0:
            return False
        return self.daily_loss_cents() >= limit

    def _ensure_db_schema(self):
        """Ensure the local SQLite schema is ready for persistence."""
        import sqlite3

        try:
            conn = sqlite3.connect(self.DB_PATH)
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS vault_reservations (
                    id INTEGER PRIMARY KEY DEFAULT 1,
                    total_reserved INTEGER NOT NULL DEFAULT 0
                )
            """)
            # Ensure at least one row exists
            cursor.execute(
                "INSERT OR IGNORE INTO vault_reservations (id, total_reserved) VALUES (1, 0)"
            )
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Local DB Error: {e}")
            raise RuntimeError(f"Failed to initialize vault database schema: {e}") from e

    async def initialize(self, current_balance_cents: int):
        """Set the opening balance; this is the start-of-day figure the profit lock measures from."""
        async with self._lock:
            self.start_of_day_balance = current_balance_cents
            self._sod_date = datetime.now(UTC).date()
            self.current_balance = current_balance_cents
            self.initialized = True

            # Load persisted reservations (skip in test mode)
            if not self.test_mode:
                try:
                    import sqlite3

                    conn = sqlite3.connect(self.DB_PATH)
                    cursor = conn.cursor()
                    cursor.execute("SELECT total_reserved FROM vault_reservations WHERE id = 1")
                    row = cursor.fetchone()
                    if row:
                        self._reserved_funds = row[0]
                        if self._reserved_funds > 0:
                            logger.warning(
                                f"Restored {format_cents_to_dollars(self._reserved_funds)} in reservations from local storage."
                            )
                    conn.close()
                except Exception as e:
                    logger.error(f"Failed to load reservations: {e}")
                    raise RuntimeError(f"Failed to initialize vault from database: {e}") from e

            # Initial kill switch check
            await self._check_kill_switch()
            logger.info(
                f"Initialized. SOD Balance: {format_cents_to_dollars(self.start_of_day_balance)}"
            )

    async def update_balance(self, new_balance_cents: int):
        """Record a fresh balance and re-evaluate the kill switch and the profit lock."""
        async with self._lock:
            self.current_balance = new_balance_cents
            await self._check_lock()
            await self._check_kill_switch()

    async def _check_kill_switch(self):
        threshold = self.PRINCIPAL_CAPITAL_CENTS * self.KILL_SWITCH_THRESHOLD_PCT
        if self.current_balance < threshold:
            if not self.kill_switch_active:
                logger.critical(
                    f"🚨 CRITICAL: Balance ({format_cents_to_dollars(self.current_balance)}) < 85% Principal Threshold ({format_cents_to_dollars(threshold)})."
                )
                logger.critical("KILL SWITCH ACTIVATED. HALTING ALL OPERATIONS.")
                self.kill_switch_active = True
        else:
            self.kill_switch_active = False

    async def _check_lock(self) -> bool:

        if not self.initialized:
            return False

        daily_profit = self.current_balance - self.start_of_day_balance

        if daily_profit >= self.DAILY_PROFIT_THRESHOLD_CENTS:
            if not self.is_locked:
                logger.info(
                    f"🔒 PROFIT THRESHOLD ({format_cents_to_dollars(daily_profit)}) REACHED."
                )
                logger.info(
                    f"PRINCIPAL PROTECTION ACTIVATED. FROZEN {format_cents_to_dollars(self.PRINCIPAL_CAPITAL_CENTS)}."
                )
                self.is_locked = True
            return True

        return False

    async def get_tradeable_capital(self) -> int:
        """
        Returns amount available to wager in CENTS.
        If Locked: Balance - Principal (House Money Only).
        If Unlocked: Balance (Risking Principal).
        """
        async with self._lock:
            if self.is_locked:
                tradeable = self.current_balance - self.PRINCIPAL_CAPITAL_CENTS
                return max(0, tradeable)

            return self.current_balance

    def get_available_balance(self) -> int:
        """Return balance minus reserved funds (what can actually be used)."""
        available = self.current_balance - self._reserved_funds
        return max(0, available)  # Never return negative

    def _save_reservations(self):
        """Persist current reservation total to local DB."""
        if self.test_mode:
            return  # Skip persistence in test mode

        import sqlite3

        try:
            conn = sqlite3.connect(self.DB_PATH)
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE vault_reservations SET total_reserved = ? WHERE id = 1",
                (self._reserved_funds,),
            )
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Persistence Error: {e}")
            raise RuntimeError(f"Failed to save reservations to database: {e}") from e

    def reserve_funds(self, amount: int) -> bool:
        """
        Reserve funds for a pending order.
        Returns True if reservation successful, False if insufficient funds.
        """
        # Validate amount using shared utility
        if not validate_positive_amount(amount):
            return False

        available = self.get_available_balance()
        if available < amount:
            return False

        self._reserved_funds += amount
        self._save_reservations()
        logger.warning(
            f"Reserved {format_cents_to_dollars(amount)}. Available: {format_cents_to_dollars(self.get_available_balance())}"
        )
        return True

    def confirm_reservation(self, amount: int):
        """
        Confirm a reservation as spent (deduct from actual balance).
        Called when order is successfully placed.
        """
        # Bounds checking using shared utility
        if not validate_positive_amount(amount):
            logger.error("Cannot confirm zero or negative amount")
            return

        if not validate_amount_not_exceeding(amount, self._reserved_funds):
            logger.error(
                f"Cannot confirm {format_cents_to_dollars(amount)}. Only {format_cents_to_dollars(self._reserved_funds)} reserved."
            )
            raise ValueError("Cannot confirm amount greater than reserved funds")

        if not validate_amount_not_exceeding(amount, self.current_balance):
            logger.error(
                f"Cannot confirm {format_cents_to_dollars(amount)}. Only {format_cents_to_dollars(self.current_balance)} in balance."
            )
            raise ValueError("Cannot confirm amount greater than current balance")

        self._reserved_funds -= amount
        self.current_balance -= amount
        self._save_reservations()
        logger.info(
            f"Order confirmed. Deducted {format_cents_to_dollars(amount)}. New balance: {format_cents_to_dollars(self.current_balance)}"
        )

    def release_reservation(self, amount: int):
        """
        Release reserved funds back to available pool.
        Called when order fails or is cancelled.
        """
        # Bounds checking using shared utility
        if not validate_positive_amount(amount):
            logger.error("Cannot release zero or negative amount")
            return

        if not validate_amount_not_exceeding(amount, self._reserved_funds):
            logger.error(
                f"Cannot release {format_cents_to_dollars(amount)}. Only {format_cents_to_dollars(self._reserved_funds)} reserved."
            )
            raise ValueError("Cannot release amount greater than reserved funds")

        self._reserved_funds -= amount
        self._save_reservations()
        logger.info(
            f"Released {format_cents_to_dollars(amount)} reservation. Available: {format_cents_to_dollars(self.get_available_balance())}"
        )

    def release_all_reservations(self):
        """Release ALL current reservations (Emergency Rollback)."""
        released = self._reserved_funds
        self._reserved_funds = 0
        self._save_reservations()
        logger.info(
            f"Emergency Rollback: Released ALL reservations ({format_cents_to_dollars(released)})"
        )

    def lock_principal(self):
        """Lock the principal amount to prevent trading with it."""
        self.is_locked = True
        logger.info(
            f"PRINCIPAL LOCKED. {format_cents_to_dollars(self.PRINCIPAL_CAPITAL_CENTS)} protected. Trading with house money only."
        )

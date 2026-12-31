"""
Order Execution Logic for Hand Agent
Handles trade validation, order placement, cancellation, modification, and notifications.
"""
import os
import re
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum

import aiohttp
from core.constants import HAND_MAX_STAKE_CENTS
from core.logger import get_logger

logger = get_logger("EXECUTION")


# ==============================================================================
# CONSTANTS
# ==============================================================================

# Kalshi API constraints
MAX_ORDER_ID_LENGTH = 64  # Maximum length for order_id field


# ==============================================================================
# ORDER LIFECYCLE MANAGEMENT (ENG-004)
# ==============================================================================

class OrderState(Enum):
    """Order lifecycle states."""
    NEW = "new"
    SUBMITTED = "submitted"
    PARTIAL = "partial"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    MODIFYING = "modifying"


@dataclass
class Order:
    """Represents an order with full lifecycle tracking."""
    order_id: str
    ticker: str
    side: str  # "yes" or "no"
    order_type: str  # "limit" or "market"
    price_cents: int
    quantity: int
    filled_quantity: int = 0
    state: OrderState = OrderState.NEW
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    modified_at: float | None = None
    cancelled_at: float | None = None
    filled_at: float | None = None
    rejection_reason: str | None = None

    @property
    def remaining_quantity(self) -> int:
        """Calculate remaining quantity to fill."""
        return self.quantity - self.filled_quantity

    @property
    def fill_rate(self) -> float:
        """Calculate fill percentage."""
        if self.quantity == 0:
            return 0.0
        return self.filled_quantity / self.quantity

    @property
    def is_active(self) -> bool:
        """Check if order is still active."""
        return self.state in (
            OrderState.NEW, OrderState.SUBMITTED, OrderState.PARTIAL, OrderState.MODIFYING
        )

    def to_dict(self) -> dict:
        """Convert order to dictionary for serialization."""
        return {
            "order_id": self.order_id,
            "ticker": self.ticker,
            "side": self.side,
            "order_type": self.order_type,
            "price_cents": self.price_cents,
            "quantity": self.quantity,
            "filled_quantity": self.filled_quantity,
            "remaining_quantity": self.remaining_quantity,
            "state": self.state.value,
            "fill_rate": self.fill_rate,
            "is_active": self.is_active,
            "created_at": (
                datetime.fromtimestamp(self.created_at, tz=UTC).isoformat() if self.created_at else None
            ),
            "updated_at": (
                datetime.fromtimestamp(self.updated_at, tz=UTC).isoformat() if self.updated_at else None
            ),
            "filled_at": (
                datetime.fromtimestamp(self.filled_at, tz=UTC).isoformat() if self.filled_at else None
            ),
            "cancelled_at": (
                datetime.fromtimestamp(self.cancelled_at, tz=UTC).isoformat() if self.cancelled_at else None
            ),
            "rejection_reason": self.rejection_reason,
        }


class OrderManager:
    """Manages all orders and their lifecycle."""

    def __init__(self):
        self._orders: dict[str, Order] = {}
        self._ticker_orders: dict[str, list[str]] = {}  # ticker -> list of order_ids

    def add_order(self, order: Order):
        """Add a new order to tracking."""
        self._orders[order.order_id] = order
        if order.ticker not in self._ticker_orders:
            self._ticker_orders[order.ticker] = []
        self._ticker_orders[order.ticker].append(order.order_id)
        logger.info(
            "Order %s added for %s (%s %s@%s)",
            order.order_id, order.ticker, order.side, order.quantity, order.price_cents
        )

    def get_order(self, order_id: str) -> Order | None:
        """Get order by ID."""
        return self._orders.get(order_id)

    def get_orders_by_ticker(self, ticker: str) -> list[Order]:
        """Get all orders for a ticker."""
        order_ids = self._ticker_orders.get(ticker, [])
        return [self._orders[oid] for oid in order_ids if oid in self._orders]

    def get_active_orders(self) -> list[Order]:
        """Get all active orders."""
        return [o for o in self._orders.values() if o.is_active]

    def update_order_state(self, order_id: str, new_state: OrderState, **kwargs):
        """Update order state and related fields."""
        order = self._orders.get(order_id)
        if not order:
            logger.warning("Cannot update state for unknown order: %s", order_id)
            return None

        old_state = order.state
        order.state = new_state
        order.updated_at = time.time()

        # Update state-specific timestamps
        if new_state == OrderState.FILLED:
            order.filled_at = time.time()
            order.filled_quantity = kwargs.get("filled_quantity", order.quantity)
        elif new_state == OrderState.CANCELLED:
            order.cancelled_at = time.time()
        elif new_state == OrderState.PARTIAL:
            order.filled_quantity = kwargs.get("filled_quantity", order.filled_quantity)
        elif new_state == OrderState.REJECTED:
            order.rejection_reason = kwargs.get("rejection_reason", "Unknown")

        logger.info("Order %s state: %s -> %s", order_id, old_state.value, new_state.value)
        return order

    def cancel_order(self, order_id: str) -> Order | None:
        """Mark order as cancelled."""
        order = self._orders.get(order_id)
        if not order:
            return None

        if not order.is_active:
            logger.warning(
                "Cannot cancel order %s: not active (state: %s)", order_id, order.state.value
            )
            return None

        return self.update_order_state(order_id, OrderState.CANCELLED)

    def modify_order(self, order_id: str, new_price: int | None = None,
                     new_quantity: int | None = None) -> Order | None:
        """Modify order price and/or quantity."""
        order = self._orders.get(order_id)
        if not order:
            return None

        if not order.is_active:
            logger.warning(
                "Cannot modify order %s: not active (state: %s)", order_id, order.state.value
            )
            return None

        # Store old values
        old_price = order.price_cents
        old_quantity = order.quantity

        # Update values
        if new_price is not None:
            order.price_cents = new_price
        if new_quantity is not None:
            # Cannot reduce below filled quantity
            if new_quantity < order.filled_quantity:
                logger.error("Cannot modify order quantity below filled amount")
                return None
            order.quantity = new_quantity

        order.modified_at = time.time()
        order.state = OrderState.MODIFYING
        order.updated_at = time.time()

        logger.info(
            "Order %s modified: price %s->%s, qty %s->%s",
            order_id, old_price, order.price_cents, old_quantity, order.quantity
        )
        return order

    def cancel_all_orders(self, ticker: str | None = None) -> list[str]:
        """Cancel all active orders, optionally filtered by ticker."""
        cancelled = []

        if ticker:
            orders = self.get_orders_by_ticker(ticker)
        else:
            orders = list(self._orders.values())

        for order in orders:
            if order.is_active:
                if self.cancel_order(order.order_id):
                    cancelled.append(order.order_id)

        logger.info("Bulk cancelled %s orders", len(cancelled))
        return cancelled

    def get_order_summary(self) -> dict:
        """Get summary of all orders."""
        active = self.get_active_orders()
        return {
            "total_orders": len(self._orders),
            "active_orders": len(active),
            "filled_orders": len([
                o for o in self._orders.values() if o.state == OrderState.FILLED
            ]),
            "cancelled_orders": len([
                o for o in self._orders.values() if o.state == OrderState.CANCELLED
            ]),
            "rejected_orders": len([
                o for o in self._orders.values() if o.state == OrderState.REJECTED
            ]),
            "active_order_ids": [o.order_id for o in active],
        }


# Global order manager instance
order_manager = OrderManager()


# ==============================================================================
# ORIGINAL EXECUTION FUNCTIONS
# ==============================================================================

async def snipe_check(
    kalshi_client, ticker: str, log_callback, max_stake_cents: int = HAND_MAX_STAKE_CENTS
) -> dict:
    """Analyze order book for best entry with zero slippage"""
    if not kalshi_client:
        await log_callback(
            "Kalshi client unavailable. Cannot perform snipe check.", level="ERROR"
        )
        return {"valid": False, "reason": "Kalshi client unavailable"}

    try:
        orderbook = await kalshi_client.get_orderbook(ticker)

        # Check for empty orderbook
        asks = orderbook.get("asks", [])
        if not asks:
            return {
                "valid": False,
                "reason": "No ask liquidity available",
            }

        # Find best bid/ask spread
        best_bid = orderbook.get("bids", [{}])[0].get("price", 45)
        best_ask = asks[0].get("price", 55)
        spread = best_ask - best_bid

        if spread > 5:  # noqa: PLR2004  # More than 5¢ spread = potential slippage
            return {
                "valid": False,
                "reason": f"Spread too wide: {spread}¢",
                "entry_price": best_ask,
            }

        # Liquidity Depth Validation
        target_stake = max_stake_cents
        available_volume_cents = 0

        # Aggregate volume within the actual spread
        for ask in orderbook.get("asks", []):
            price = ask.get("price", 100)
            count = ask.get("count", 0)

            if price <= best_ask:
                available_volume_cents += (price * count)
            else:
                break

        if available_volume_cents < (target_stake * 2):
            return {
                "valid": False,
                "reason": "insufficient liquidity depth",
                "entry_price": best_ask,
            }

        return {"valid": True, "entry_price": best_ask, "slippage": 0, "spread": spread}
    except (ValueError, TypeError, KeyError, RuntimeError) as e:
        return {"valid": False, "reason": str(e)[:50]}


def calculate_kelly_stake(
    confidence: float, ev: float, vault, max_stake_cents: int = HAND_MAX_STAKE_CENTS
) -> int:
    """Kelly Criterion with conservative factor"""
    if ev <= 0:
        return 0

    # Simplified Kelly with 25% fraction (quarter Kelly for safety)
    kelly_fraction = max(0, (confidence - 0.5) * 0.5) * 0.25

    # Calculate stake in cents
    available = min(vault.current_balance, max_stake_cents)
    stake = int(available * kelly_fraction)

    # Cap at max stake
    return min(stake, max_stake_cents)


async def execute_order(  # noqa: PLR0913
    kalshi_client,
    vault,
    ticker: str,
    price: int,
    stake: int,
    max_stake_cents: int = HAND_MAX_STAKE_CENTS,
    log_callback=None
) -> dict:
    """Place limit order on Kalshi v2 with comprehensive pre-trade validation."""

    # === PRE-TRADE VALIDATION ===

    # 1. Check kill switch
    if vault.kill_switch_active:
        return {"success": False, "error": "Kill switch active - trading halted"}

    # 1b. Check trading suspension (ENG-003)
    if not vault.is_trading_allowed():
        return {"success": False, "error": "Trading suspended due to loss limit breach"}

    # 2. Validate ticker format
    if not ticker or not isinstance(ticker, str) or len(ticker) < 3:  # noqa: PLR2004
        return {"success": False, "error": f"Invalid ticker format: {ticker}"}

    # 3. Validate price range (Kalshi: 1-99 cents)
    if not isinstance(price, int) or price < 1 or price > 99:  # noqa: PLR2004
        return {"success": False, "error": f"Price must be 1-99 cents, got: {price}"}

    # 4. Validate stake
    if not isinstance(stake, int) or stake <= 0:
        return {"success": False, "error": f"Stake must be positive integer, got: {stake}"}

    if stake > max_stake_cents:
        return {
            "success": False,
            "error": f"Stake ${stake/100:.2f} exceeds max ${max_stake_cents/100:.2f}"
        }

    # 5. Check available balance
    available_balance = await vault.get_available_balance()
    if available_balance < stake:
        return {
            "success": False,
            "error": (
                f"Insufficient funds: available=${available_balance/100:.2f}, "
                f"required=${stake/100:.2f}"
            )
        }

    # 6. Check hard floor
    if vault.current_balance < vault.HARD_FLOOR_CENTS:
        return {"success": False, "error": "Hard floor breach - emergency lockdown active"}

    # 7. Check position limits (ENG-002)
    limit_check = await vault.check_position_limits(ticker, stake // price, price)
    if not limit_check[0]:
        return {"success": False, "error": f"Position limit: {limit_check[1]}"}

    # === LIVE TRADING ===
    if not kalshi_client:
        return {"success": False, "error": "Kalshi client unavailable - cannot execute trade"}

    # Calculate contract count
    contract_count = stake // price
    if contract_count <= 0:
        return {"success": False, "error": f"Stake ${stake/100:.2f} too small for price {price}¢"}

    # Reserve funds atomically before placing order
    if not await vault.reserve_funds(stake):
        return {"success": False, "error": "Failed to reserve funds"}

    # Create order tracking
    order = Order(
        order_id=f"pending_{int(time.time() * 1000)}",
        ticker=ticker,
        side="yes",
        order_type="limit",
        price_cents=price,
        quantity=contract_count
    )

    try:
        result = await kalshi_client.place_order(
            ticker=ticker,
            side="yes",
            type="limit",
            price=price,
            count=contract_count,
        )

        # Update order with actual ID
        order.order_id = result.get("order_id", order.order_id)
        order.state = OrderState.SUBMITTED
        order_manager.add_order(order)

        # Record order state in vault (ENG-004)
        vault.record_order_state(
            order.order_id, ticker, "yes", contract_count, price, "submitted"
        )

        # Record slippage tracking (ENG-005)
        expected_price = price
        actual_price = result.get("filled_price", price)
        vault.record_slippage(
            ticker=ticker,
            expected_price_cents=expected_price,
            actual_price_cents=actual_price,
            ordered_quantity=contract_count,
            filled_quantity=result.get("filled_count", 0),
        )

        # Update position tracking (ENG-002)
        await vault.add_position(ticker, "yes", contract_count, price)

        # Order placed successfully - confirm the reservation
        vault.confirm_reservation(stake)

        return {"success": True, "order_id": order.order_id}

    except (ValueError, TypeError, RuntimeError) as e:
        # Order failed - release the reserved funds
        await vault.release_reservation(stake)
        order.state = OrderState.REJECTED
        order.rejection_reason = str(e)[:100]
        return {"success": False, "error": str(e)[:100]}


# ==============================================================================
# ORDER CANCELLATION & MODIFICATION (ENG-004)
# ==============================================================================

def validate_order_id(order_id: str) -> bool:
    """Validate order_id format to prevent injection attacks."""
    if not order_id:
        return False
    # Allow alphanumeric, hyphens, and underscores only
    # Max length 64 characters
    if len(order_id) > MAX_ORDER_ID_LENGTH:
        return False
    return bool(re.match(r"^[a-zA-Z0-9_-]+$", order_id))


async def cancel_order(
    kalshi_client,
    vault,
    order_id: str,
    _log_callback=None
) -> dict:
    """
    Cancel an active order.

    Args:
        kalshi_client: Kalshi API client
        vault: RecursiveVault instance
        order_id: ID of order to cancel
        log_callback: Optional logging callback

    Returns:
        dict with success status and message
    """
    # Validate order_id format
    if not validate_order_id(order_id):
        logger.warning("Invalid order_id format: %s", order_id)
        return {"success": False, "error": "Invalid order_id format"}

    order = order_manager.get_order(order_id)
    if not order:
        return {"success": False, "error": "Order not found"}

    if not order.is_active:
        return {"success": False, "error": f"Order not active (state: {order.state.value})"}

    try:
        # Call Kalshi API to cancel
        if kalshi_client:
            await kalshi_client.cancel_order(order_id)

        # Update order state
        order_manager.cancel_order(order_id)

        # Release reserved funds
        stake_to_release = order.price_cents * order.remaining_quantity
        await vault.release_reservation(stake_to_release)

        # Record in vault
        vault.record_order_state(
            order_id, order.ticker, order.side,
            order.quantity, order.price_cents, "cancelled"
        )

        if _log_callback:
            await _log_callback(f"Order {order_id} cancelled successfully")

        logger.info(
            "Order %s cancelled, released $%.2f", order_id, stake_to_release/100
        )
        return {"success": True, "order_id": order_id, "released_cents": stake_to_release}

    except (ValueError, TypeError, RuntimeError):
        logger.exception("Failed to cancel order %s", order_id)
        return {"success": False, "error": "Order cancellation failed"}


async def modify_order(
    kalshi_client,
    vault,
    order_id: str,
    new_price: int | None = None,
    new_quantity: int | None = None,
    _log_callback=None
) -> dict:
    """
    Modify an active order's price and/or quantity.

    Args:
        kalshi_client: Kalshi API client
        vault: RecursiveVault instance
        order_id: ID of order to modify
        new_price: New price in cents (optional)
        new_quantity: New quantity (optional)
        log_callback: Optional logging callback

    Returns:
        dict with success status and message
    """
    # Validate order_id format
    if not validate_order_id(order_id):
        logger.warning("Invalid order_id format: %s", order_id)
        return {"success": False, "error": "Invalid order_id format"}

    order = order_manager.get_order(order_id)
    if not order:
        return {"success": False, "error": "Order not found"}

    if not order.is_active:
        return {"success": False, "error": f"Order not active (state: {order.state.value})"}

    # Validate new price
    if new_price is not None:
        if not isinstance(new_price, int) or new_price < 1 or new_price > 99:  # noqa: PLR2004
            return {"success": False, "error": f"Price must be 1-99 cents, got: {new_price}"}

    # Validate new quantity
    if new_quantity is not None:
        if new_quantity < order.filled_quantity:
            return {"success": False, "error": "Cannot reduce quantity below filled amount"}

        # Check position limits for new quantity
        additional = new_quantity - order.quantity
        if additional > 0:
            limit_check = await vault.check_position_limits(
                order.ticker, additional, order.price_cents
            )
            if not limit_check[0]:
                return {"success": False, "error": f"Position limit: {limit_check[1]}"}

    try:
        # Calculate fund adjustment
        old_stake = order.price_cents * order.remaining_quantity

        # Update order in manager
        updated_order = order_manager.modify_order(order_id, new_price, new_quantity)
        if not updated_order:
            return {"success": False, "error": "Failed to modify order"}

        new_stake = updated_order.price_cents * updated_order.remaining_quantity
        stake_diff = new_stake - old_stake

        # Adjust funds
        if stake_diff > 0:
            # Need more funds
            if not await vault.reserve_funds(stake_diff):
                # Rollback - this is simplified, in production would need proper rollback
                return {"success": False, "error": "Insufficient funds for modification"}
        elif stake_diff < 0:
            # Release excess funds
            await vault.release_reservation(abs(stake_diff))

        # Call Kalshi API to modify
        if kalshi_client and hasattr(kalshi_client, "modify_order"):
            await kalshi_client.modify_order(
                order_id=order_id,
                new_price=new_price,
                new_quantity=new_quantity
            )

        if _log_callback:
            await _log_callback(f"Order {order_id} modified successfully")

        logger.info("Order %s modified: price=%s, qty=%s", order_id, new_price, new_quantity)
        return {
            "success": True,
            "order_id": order_id,
            "new_price": updated_order.price_cents,
            "new_quantity": updated_order.quantity,
            "fund_adjustment": stake_diff
        }

    except (ValueError, TypeError, RuntimeError):
        logger.exception("Failed to modify order %s", order_id)
        return {"success": False, "error": "Order modification failed"}


async def cancel_all_orders(
    kalshi_client,
    vault,
    ticker: str | None = None,
    _log_callback=None
) -> dict:
    """
    Cancel all active orders, optionally filtered by ticker.

    Args:
        kalshi_client: Kalshi API client
        vault: RecursiveVault instance
        ticker: Optional ticker to filter by
        log_callback: Optional logging callback

    Returns:
        dict with success status and list of cancelled orders
    """
    cancelled_ids = []
    errors = []

    # Get active orders
    if ticker:
        orders = order_manager.get_orders_by_ticker(ticker)
    else:
        orders = order_manager.get_active_orders()

    active_orders = [o for o in orders if o.is_active]

    for order in active_orders:
        try:
            result = await cancel_order(
                kalshi_client, vault, order.order_id, _log_callback
            )
            if result["success"]:
                cancelled_ids.append(order.order_id)
            else:
                errors.append({
                    "order_id": order.order_id, "error": result.get("error")
                })
        except (ValueError, TypeError, RuntimeError) as e:
            errors.append({"order_id": order.order_id, "error": str(e)[:100]})

    logger.info("Bulk cancel: %s orders cancelled, %s errors", len(cancelled_ids), len(errors))
    return {
        "success": len(errors) == 0 or len(cancelled_ids) > 0,
        "cancelled_count": len(cancelled_ids),
        "cancelled_ids": cancelled_ids,
        "errors": errors
    }


async def get_order_status(order_id: str) -> dict:
    """Get detailed status of an order."""
    # Validate order_id format
    if not validate_order_id(order_id):
        logger.warning("Invalid order_id format: %s", order_id)
        return {"success": False, "error": "Invalid order_id format"}

    order = order_manager.get_order(order_id)
    if not order:
        return {"success": False, "error": "Order not found"}

    return {
        "success": True,
        "order": order.to_dict()
    }


def get_all_orders(*, active_only: bool = False) -> dict:
    """Get all orders, optionally filtered to active only."""
    if active_only:
        orders = order_manager.get_active_orders()
    else:
        orders = list(order_manager._orders.values())

    return {
        "success": True,
        "orders": [o.to_dict() for o in orders],
        "summary": order_manager.get_order_summary()
    }


# ==============================================================================
# NOTIFICATION
# ==============================================================================

async def send_notification(ticker: str, stake: int, result: dict, _log_callback=None):
    """Send push notification via ntfy.sh"""
    ntfy_topic = os.environ.get("NTFY_TOPIC", "kalshi-alerts")
    if not ntfy_topic:
        return

    try:
        timeout = aiohttp.ClientTimeout(total=5.0)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            message = (
                f"Trade Executed: {ticker}\n"
                f"Stake: ${stake/100:.2f}\n"
                f"Order: {result.get('order_id', 'N/A')}"
            )
            await session.post(
                f"https://ntfy.sh/{ntfy_topic}",
                data=message.encode(),
                headers={
                    "Title": "Kalshi Trade Alert",
                    "Priority": "high",
                    "Tags": "money_with_wings",
                },
            )
            if _log_callback:
                await _log_callback("Push notification sent.")
    except (ValueError, TypeError, RuntimeError, OSError) as e:
        if _log_callback:
            await _log_callback(f"Notification failed: {str(e)[:30]}", level="ERROR")

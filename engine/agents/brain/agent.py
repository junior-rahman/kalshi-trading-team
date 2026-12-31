"""
MEGA-AGENT 3: THE BRAIN
Role: High-Level Decision Maker

Core BrainAgent class with debate, simulation, and monitoring capabilities.
"""
import asyncio
import json
import os
import re
import uuid
from datetime import UTC, datetime
from typing import Any

from agents.base import BaseAgent
from core.ai_utils import get_default_models, initialize_gemini_client
from core.bus import EventBus
from core.constants import (
    BRAIN_CONFIDENCE_THRESHOLD,
    BRAIN_MAX_VARIANCE,
    BRAIN_SIMULATION_ITERATIONS,
    BRAIN_STALE_OPPORTUNITY_SECONDS,
)
from core.db import log_to_db
from core.error_codes import ErrorSeverity
from core.synapse import ExecutionSignal, MarketData, Opportunity, Synapse

from .simulation import run_simulation


class BrainAgent(BaseAgent):
    """The Decision Maker - Intelligence & Mathematical Verification"""

    CONFIDENCE_THRESHOLD = BRAIN_CONFIDENCE_THRESHOLD
    SIMULATION_ITERATIONS = BRAIN_SIMULATION_ITERATIONS
    MAX_VARIANCE = BRAIN_MAX_VARIANCE

    # Gemini model names to try (in order of preference)
    DEFAULT_MODELS = get_default_models()

    def __init__(self, agent_id: int, bus: EventBus, synapse: Synapse = None, error_manager=None):
        super().__init__("BRAIN", agent_id, bus, error_manager)
        self.synapse = synapse
        self.execution_queue: list[dict] = []
        self.trading_instructions = ""

        # Flow control flags
        self.stop_requested = False
        self._dumped_count = 0
        self._last_restock_time = 0

        # Initialize Gemini
        self.gemini_model = None
        self._model_downgrade_warning = None  # Store for logging in async context
        self.client, self.ai_client, default_model, self._gemini_available = (
            initialize_gemini_client(
                log_callback=self.log,
                bus=self.bus
            )
        )

        # Try user-specified model first, then default list
        user_model = os.environ.get("GEMINI_MODEL")
        if user_model:
            # Defensive fix: 2.5 is deprecated/missing, downgrade to 2.0
            if "gemini-2.5" in user_model:
                self._model_downgrade_warning = (
                    f"Downgrading requested model {user_model} to gemini-2.0-flash-exp"
                )
                self.gemini_model = "gemini-2.0-flash-exp"
            else:
                self.gemini_model = user_model
        else:
            self.gemini_model = default_model or self.DEFAULT_MODELS[0]


    async def setup(self):
        ai_status = (
            "AI: OpenRouter (Gemini skipped)" if self.ai_client else "AI: UNAVAILABLE (No API key)"
        )
        await self.log(f"Brain online. Intelligence & Decision engine ready. {ai_status}")

        # Log any model downgrade warnings
        if self._model_downgrade_warning:
            await self.log(f"WARN: {self._model_downgrade_warning}", level="WARN")

        # Subscribe to control events and opportunity events (event-driven)
        await self.bus.subscribe("INSTRUCTIONS_UPDATE", self.update_instructions)
        await self.bus.subscribe("SYSTEM_CONTROL", self.on_system_control)
        await self.bus.subscribe("OPPORTUNITY_DETECTED", self.process_single_opportunity)
        await self.bus.subscribe("OPPORTUNITIES_READY", self.on_opportunities_ready)

    async def teardown(self):
        """Cleanup for Brain agent."""
        await self.log("Brain shutting down. Intelligence engine offline.")

    async def on_opportunities_ready(self, message):
        """
        Handle OPPORTUNITIES_READY signal from Senses.
        Process ONE opportunity at a time to prevent self-triggering.
        """
        count = message.payload.get("count", 0)
        source = message.payload.get("source", "UNKNOWN")
        await self.log(f"Received OPPORTUNITIES_READY: {count} opportunities from {source}")

        # Process exactly ONE opportunity from the synapse queue
        # This prevents self-triggering since we don't re-publish OPPORTUNITIES_READY
        if self.synapse and await self.synapse.opportunities.size() > 0:
            opp_data = await self.synapse.opportunities.pop()
            if opp_data:
                # The queue serializes objects to dict, so we normalize the input
                normalized_opp = self._normalize_opportunity_input(opp_data)
                await self.process_single_opportunity(normalized_opp)

    async def on_system_control(self, message):
        """Handle stop signals immediately"""
        action = message.payload.get("action")
        if action == "STOP_AUTOPILOT":
            self.stop_requested = True
            await self.log("Brain received STOP signal. Halting processing.")

    async def update_instructions(self, message):
        """Receive evolved instructions from Soul"""
        self.trading_instructions = message.payload.get("instructions", "")
        await self.log("Trading instructions updated from Soul.")

    def _normalize_opportunity_input(self, opp) -> dict:
        """
        Normalize opportunity input to a consistent dict format.
        Handles both direct Opportunity objects and serialized dicts from queue.
        """
        # If it's already a dict with expected fields, return as-is
        if isinstance(opp, dict):
            # Convert timestamp from ISO string to datetime if needed
            if "timestamp" in opp and isinstance(opp["timestamp"], str):
                from datetime import datetime
                try:
                    opp["timestamp"] = datetime.fromisoformat(opp["timestamp"])
                except (ValueError, TypeError):
                    # Keep as-is if parsing fails
                    pass
            return opp

        # If it's an object with __dict__, convert to dict
        if hasattr(opp, "__dict__"):
            result = {}
            for key, value in opp.__dict__.items():
                # Handle nested objects (like market_data)
                if hasattr(value, "__dict__"):
                    result[key] = {k: v for k, v in value.__dict__.items()}
                else:
                    result[key] = value
            return result

        # Fallback: wrap in a dict
        return {"opportunity": opp}

    async def run_intelligence(self, opp_queue: asyncio.Queue, _exec_queue: asyncio.Queue):
        """Process opportunities from shared queue (Engine-driven)"""
        if not opp_queue.empty():
            opportunity = await opp_queue.get()
            normalized_opp = self._normalize_opportunity_input(opportunity)
            await self.process_single_opportunity(normalized_opp)

    async def process_single_opportunity(self, opportunity: dict):
        """Core analysis logic"""
        ticker = opportunity.get("ticker", "UNKNOWN")
        await self.log(f"Analyzing: {ticker}")

        # STALE OPPORTUNITY DETECTION: Reject opportunities older than 60 seconds
        from datetime import datetime

        opportunity_timestamp = opportunity.get("timestamp")
        if opportunity_timestamp is None:
            await self.log(
                f"[STALE] Opportunity expired: {ticker} | "
                f"No timestamp provided - rejected for safety",
                level="WARN"
            )
            return "STALE"

        # Calculate age of opportunity
        if isinstance(opportunity_timestamp, datetime):
            age_seconds = (datetime.now(UTC) - opportunity_timestamp).total_seconds()
        else:
            await self.log(
                f"[STALE] Opportunity expired: {ticker} | "
                f"Invalid timestamp format - rejected for safety",
                level="WARN"
            )
            return "STALE"

        # Use > (not >=) to avoid race conditions in boundary tests
        # Opportunities at exactly 60 seconds are still acceptable
        if age_seconds > BRAIN_STALE_OPPORTUNITY_SECONDS:
            await self.log(
                f"[STALE] Opportunity expired: {ticker} | "
                f"Data is {age_seconds:.0f}s old "
                f"(max {BRAIN_STALE_OPPORTUNITY_SECONDS}s)",
                level="WARN"
            )
            return "STALE"

        # 1. AI Debate (Optimist vs Critic) & Probability Estimation
        debate_result = await self.run_debate(opportunity)
        estimated_prob = debate_result.get("estimated_probability", 0.5)
        confidence = debate_result.get("confidence", 0)

        # FIX: Variance Veto Logic Bypass (Anti-Audit)
        if confidence == 0 or estimated_prob is None:
            reason = "Zero AI confidence" if confidence == 0 else "No probability estimate"
            await self.log(
                f"[VETO] VETOED: {ticker} | {reason} - skipping simulation",
                level="WARN"
            )
            return "VETOED"

        # 2. Monte Carlo Simulation
        sim_result = self.run_simulation(opportunity, override_prob=estimated_prob)

        # 3. Decision
        variance = sim_result.get("variance", 1)
        ev = sim_result.get("ev", 0)

        # Only log and publish if we have valid data
        if variance == 999.0:  # noqa: PLR2004
            await self.log(
                f"[SKIP] SKIPPED: {ticker} | No valid probability data available",
                level="DEBUG"
            )
            return "SKIPPED"

        prob_str = f"{estimated_prob:.2f}" if estimated_prob is not None else "N/A"
        await self.log(f"AI Prob: {prob_str} | Conf: {confidence*100:.1f}% | EV: {ev:.3f}")

        # Publish simulation result for UI
        await self.bus.publish(
            "SIM_RESULT",
            {
                "ticker": ticker,
                "win_rate": float(sim_result.get("win_rate", 0.5)),
                "ev_score": float(ev),
                "variance": float(variance),
                "iterations": int(self.SIMULATION_ITERATIONS),
                "veto": bool(
                    confidence < self.CONFIDENCE_THRESHOLD or variance > self.MAX_VARIANCE
                ),
            },
            self.name,
        )

        if confidence >= self.CONFIDENCE_THRESHOLD and variance <= self.MAX_VARIANCE and ev > 0:
            await self.log(f"[OK] APPROVED: {ticker} | Pushing to execution.")
            # Queue for execution
            execution_target = {
                "ticker": ticker,
                "confidence": confidence,
                "ev": ev,
                "debate_reasoning": debate_result.get("reasoning", ""),
                "suggested_size": 10,  # Default size
                "kalshi_price": opportunity.get("kalshi_price", 0.5),
                "market_data": opportunity.get("market_data", {}),
                "id": opportunity.get("id", ""),
            }
            await self.queue_for_execution(execution_target)
            return "APPROVED"

        if confidence < self.CONFIDENCE_THRESHOLD:
            reason = "Low confidence"
        elif variance > self.MAX_VARIANCE:
            reason = "High variance"
        else:
            reason = "Negative EV"
        await self.log(f"[X] VETOED: {ticker} | Reason: {reason}")
        return "VETOED"

    async def run_debate(self, opportunity: dict) -> dict:
        """Simple AI probability estimation - no debate overhead"""
        if not self.ai_client:
            await self.log_error(
                code="INTELLIGENCE_AI_UNAVAILABLE",
                severity=ErrorSeverity.HIGH,
                context={"opportunity": opportunity.get("ticker", "UNKNOWN")}
            )
            return {
                "confidence": 0.0,
                "reasoning": "AI service unavailable - trade rejected for safety",
                "estimated_probability": None
            }

        ticker = opportunity.get("ticker", "UNKNOWN")
        market_data = opportunity.get("market_data", {})
        title = market_data.get("title", ticker)
        kalshi_price = opportunity.get("kalshi_price", 0.5)

        prompt = f"""Estimate the TRUE probability (0.00 to 1.00) of this event occurring.

MARKET: {ticker}
TITLE: {title}
Current Kalshi Price: {kalshi_price*100:.1f}%

{f"Trading Instructions: {self.trading_instructions[:300]}" if self.trading_instructions else ""}

Respond in JSON format:
{{"estimated_probability": 0.75, "confidence": 85, "reasoning": "..."}}
"""

        try:
            await self.log(
                "[BRAIN] Using OpenRouter API for probability estimation...",
                level="INFO"
            )
            text = await self.ai_client._call_openrouter(prompt)
            if not text:
                msg = "OpenRouter unavailable"
                raise ValueError(msg) from None

            json_match = re.search(r"\{.*\}", text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                return {
                    "confidence": result.get("confidence", 50) / 100,
                    "reasoning": result.get("reasoning", ""),
                    "estimated_probability": result.get("estimated_probability", 0.5)
                }

            await self.log(f"No JSON found in AI response for {ticker}", level="ERROR")
            return {
                "confidence": 0.0,
                "reasoning": "Invalid AI response format",
                "estimated_probability": None
            }

        except (ValueError, TypeError, KeyError) as e:
            await self.log(
                f"AI probability estimation failed for {ticker}: {str(e)[:50]}",
                level="ERROR"
            )
            await asyncio.sleep(0.5)
            return {
                "confidence": 0.0,
                "reasoning": "AI error - trade rejected",
                "estimated_probability": None
            }

    def run_simulation(self, opportunity: dict, override_prob: float = None) -> dict:
        """Monte Carlo simulation - delegates to simulation module"""
        return run_simulation(
            opportunity=opportunity,
            override_prob=override_prob,
            simulation_iterations=self.SIMULATION_ITERATIONS
        )

    async def queue_for_execution(self, target: dict):
        """Push approved target to execution queue and Synapse"""
        execution_package = {
            "signal_id": str(uuid.uuid4()),
            "ticker": target.get("ticker", ""),
            "confidence": target.get("confidence", 0),
            "monte_carlo_ev": target.get("ev", 0),
            "reasoning": target.get("debate_reasoning", ""),
            "suggested_size": target.get("suggested_size", 0),
            "status": "READY_TO_STRIKE",
        }

        # 1. Synapse Integration
        if self.synapse:
            try:
                # Reconstruct Opportunity for the Signal
                m_data_raw = target.get("market_data", {})
                m_data = MarketData(
                    ticker=target.get("ticker", ""),
                    title=m_data_raw.get("title", ""),
                    subtitle=m_data_raw.get("subtitle", ""),
                    yes_price=int(target.get("kalshi_price", 0.5) * 100),
                    no_price=m_data_raw.get("no_price", 0),
                    volume=int(m_data_raw.get("volume", 0)),
                    expiration=m_data_raw.get("expiration_time", ""),
                    raw_response=m_data_raw
                )

                opp = Opportunity(
                    id=target.get("id", str(uuid.uuid4())),
                    ticker=target.get("ticker", ""),
                    market_data=m_data
                )

                signal_model = ExecutionSignal(
                    id=execution_package["signal_id"],
                    target_opportunity=opp,
                    confidence=execution_package["confidence"],
                    monte_carlo_ev=execution_package["monte_carlo_ev"],
                    reasoning=execution_package["reasoning"],
                    suggested_count=execution_package["suggested_size"] or 10,
                    status="PENDING"
                )

                await self.synapse.executions.push(signal_model)
                await self.log(f"Synapse Push (EXECUTION): {target['ticker']}")
            except (ValueError, TypeError, AttributeError) as e:
                await self.log(f"Synapse Execution Push Failed: {e}", level="ERROR")

        # 2. Legacy Flow (Keep for Hand compatibility)
        self.execution_queue.append(target)
        await log_to_db("execution_queue", execution_package)
        await self.bus.publish(
            "EXECUTION_READY",
            {
                "ticker": target.get("ticker", ""),
                "signal_id": execution_package["signal_id"],
                "confidence": execution_package["confidence"],
                "ev": execution_package["monte_carlo_ev"],
            },
            self.name,
        )

    def pop_execution_target(self) -> dict | None:
        """Get next target for Hand to execute"""
        return self.execution_queue.pop(0) if self.execution_queue else None

    async def teardown(self):
        """Cleanup and shutdown Brain agent"""
        await self.log("Brain shutting down. Intelligence & Decision engine offline.")

    async def on_tick(self, payload: dict[str, Any]):
        pass  # Brain is event-driven

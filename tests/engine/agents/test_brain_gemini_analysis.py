import pytest
import os
from engine.agents.brain import BrainAgent
from engine.core.synapse import Opportunity, MarketData

@pytest.mark.asyncio
async def test_brain_real_gemini_analysis(bus, synapse):
    """Verify BrainAgent performs a real AI analysis and produces a signal."""
    brain = BrainAgent(3, bus, synapse=synapse)
    brain.CONFIDENCE_THRESHOLD = 0.5  # Lower for test

    # CRITICAL FIX: Check if API key is configured, skip if not
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        pytest.skip("Gemini API key not configured - set GEMINI_API_KEY env var")

    # 1. Manually push an opportunity to Synapse
    md = MarketData(
        ticker="TEST-BRAIN-AI",
        title="Will Gemini pass this test?",
        subtitle="AI validation",
        yes_price=50,
        no_price=50,
        volume=100,
        expiration="2026-12-31"
    )
    opp = Opportunity(ticker="TEST-BRAIN-AI", market_data=md)
    await synapse.opportunities.push(opp)

    # 2. Run Brain's consumption logic once
    # The test directly pushes an opportunity to synapse, so we need to call the process method
    # with the opportunity data directly
    from datetime import datetime, UTC
    opportunity_data = {
        "id": opp.id,
        "ticker": opp.ticker,
        "timestamp": datetime.now(UTC),  # Fresh timestamp to avoid stale rejection
        "market_data": {
            "ticker": md.ticker,
            "title": md.title,
            "subtitle": md.subtitle,
            "yes_price": md.yes_price,
            "no_price": md.no_price,
            "volume": md.volume,
            "expiration_time": md.expiration,
        },
        "kalshi_price": md.yes_price / 100,
    }
    await brain.process_single_opportunity(opportunity_data)

    # 3. Verify execution queue
    size = synapse.executions.size()
    if size == 0:
        # Add diagnostic output for debugging
        print(f"\n[BRAIN] No execution queued. AI likely vetoed the trade.")
        print(f"[BRAIN] Check if GEMINI_API_KEY is set and valid")
        pytest.fail("Execution queue empty - AI likely returned low confidence")

    assert size == 1
    sig = await synapse.executions.pop()
    assert sig.target_opportunity.ticker == "TEST-BRAIN-AI"
    assert sig.confidence > 0
    print(f"\n[BRAIN] Analysis successful. Side: {sig.side}")

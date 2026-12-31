"""
Tests for engine/agents/brain.py — Monte Carlo simulation, confidence thresholds.
"""

import pytest
import sys
import os
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "engine"))

from agents.brain import BrainAgent


@pytest.fixture
def brain_agent():
    bus = MagicMock()
    with patch.dict(os.environ, {}, clear=True):
        agent = BrainAgent(agent_id=3, bus=bus)
    return agent


# ---------- Monte Carlo Simulation ----------

def test_simulation_high_prob(brain_agent):
    """High Probability (80%), Low Payoff -> Should be positive EV."""
    opportunity = {"kalshi_price": 0.4, "vegas_prob": 0.8}
    result = brain_agent.run_simulation(opportunity)

    # EV ≈ (0.8 * 0.6) - (0.2 * 0.4) = 0.48 - 0.08 = 0.40
    assert result["ev"] > 0.35
    assert result["win_rate"] > 0.75


def test_simulation_low_prob_high_payoff(brain_agent):
    """Low Probability (20%), High Payoff -> Moderate positive EV."""
    opportunity = {"kalshi_price": 0.1, "vegas_prob": 0.2}
    result = brain_agent.run_simulation(opportunity)

    # EV = (0.2 * 0.9) - (0.8 * 0.1) = 0.18 - 0.08 = 0.10
    assert result["ev"] > 0.05


def test_simulation_negative_ev(brain_agent):
    """50/50 coin flip with negative EV (overpaying)."""
    opportunity = {"kalshi_price": 0.6, "vegas_prob": 0.5}
    result = brain_agent.run_simulation(opportunity)

    # EV = (0.5 * 0.4) - (0.5 * 0.6) = 0.2 - 0.3 = -0.1
    assert result["ev"] < -0.05


def test_simulation_returns_variance(brain_agent):
    """Simulation always returns a variance metric."""
    opportunity = {"kalshi_price": 0.5, "vegas_prob": 0.5}
    result = brain_agent.run_simulation(opportunity)

    assert "variance" in result
    assert result["variance"] >= 0


def test_simulation_override_prob(brain_agent):
    """override_prob overrides vegas_prob from the opportunity dict."""
    opportunity = {"kalshi_price": 0.3, "vegas_prob": 0.5}
    result = brain_agent.run_simulation(opportunity, override_prob=0.9)

    # With 90% win rate and 30¢ cost, EV = 0.9*0.7 - 0.1*0.3 = 0.63-0.03 = 0.60
    assert result["ev"] > 0.55
    assert result["win_rate"] > 0.85


def test_simulation_default_prob(brain_agent):
    """Missing vegas_prob defaults to 0.5."""
    opportunity = {"kalshi_price": 0.5}
    result = brain_agent.run_simulation(opportunity)

    # Fair coin: EV ≈ 0
    assert result["win_rate"] > 0.45
    assert result["win_rate"] < 0.55


# ---------- Thresholds and Constants ----------

def test_confidence_threshold():
    """BrainAgent has a confidence threshold of 0.85."""
    bus = MagicMock()
    with patch.dict(os.environ, {}, clear=True):
        agent = BrainAgent(agent_id=3, bus=bus)
    assert agent.CONFIDENCE_THRESHOLD == 0.85


def test_simulation_iterations():
    """BrainAgent runs 10,000 Monte Carlo iterations."""
    bus = MagicMock()
    with patch.dict(os.environ, {}, clear=True):
        agent = BrainAgent(agent_id=3, bus=bus)
    assert agent.SIMULATION_ITERATIONS == 10000

"""
Instruction Evolution Logic for Soul Agent
Self-optimization through AI-generated trading instructions.
"""


async def generate_with_fallback(_client, ai_client, prompt: str, log_callback) -> str | None:
    """Use OpenRouter directly - Gemini skipped (always fails)."""
    await log_callback("Using OpenRouter for evolution...", level="INFO")
    result = await ai_client._call_openrouter(prompt) if ai_client else None
    if not result:
        await log_callback("OpenRouter unavailable - check API key", level="ERROR")
    return result


async def evolve_instructions(
    client,
    ai_client,
    _trading_instructions: str,
    strengths_list: list,
    mistakes_log: list,
    log_callback
) -> str:
    """
    Use Gemini to rewrite trading instructions based on history.

    Args:
        client: Gemini client instance
        ai_client: Fallback AI client
        trading_instructions: Current trading instructions
        strengths_list: List of successful trades
        mistakes_log: List of failed trades
        log_callback: Async function for logging

    Returns:
        Updated trading instructions or None if failed
    """
    if not client:
        await log_callback("Gemini unavailable. Using default instructions.")
        return None

    prompt = f"""You are an AI trading strategist. Based on the following recent performance:

WINS: {strengths_list[-5:] if strengths_list else 'None yet'}
LOSSES: {mistakes_log[-5:] if mistakes_log else 'None yet'}

Write a concise set of 5 trading rules to maximize wins and avoid losses. Be specific."""

    try:
        response_text = await generate_with_fallback(client, ai_client, prompt, log_callback)
        if response_text:
            await log_callback("Trading instructions evolved via Gemini.")
            return response_text
        await log_callback("Evolution failed: All models failed.", level="ERROR")
        return None
    except (OSError, RuntimeError) as e:
        await log_callback(f"Evolution failed: {str(e)[:50]}", level="ERROR")
        return None

"""
Authentication Module
"""
from aiohttp import web
from datetime import datetime

async def auth_handler(request):
    """
    Handle authentication check from Frontend (useAuth.ts).
    
    Expected Input:
    - keyId (optional)
    - privateKey (optional)
    - isPaperTrading (boolean)
    
    Returns:
    - isAuthenticated (boolean)
    - user (object)
    - mode (string)
    """
    try:
        data = await request.json()
    except Exception:
        data = {}

    is_paper = data.get("isPaperTrading", True)
    
    # In 2-Tier Architecture (Localhost), we trust the client connection.
    # We return the structure expected by useAuth.ts
    
    return web.json_response({
        "isAuthenticated": True,
        "user": {
            "id": "user_demo" if is_paper else "user_prod",
            "email": "demo@kalshi.com",
            "name": "Kalshi Trader",
            "tier": "GOD_MODE"
        },
        "mode": "PAPER" if is_paper else "LIVE",
        "timestamp": datetime.now().isoformat()
    })

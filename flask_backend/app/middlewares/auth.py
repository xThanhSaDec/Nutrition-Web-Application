from __future__ import annotations

import os
from functools import wraps
from typing import Callable
from flask import request, jsonify, g

from dotenv import load_dotenv
load_dotenv()

# Use local services package directly
from app.services.supabase_service import get_supabase_service  # type: ignore

REQUIRE_JWT = os.getenv("REQUIRE_JWT", "true").lower() == "true"


def require_auth(fn: Callable):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        # Allow disabled mode (for local dev)
        if not REQUIRE_JWT:
            return fn(*args, **kwargs)
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return jsonify({"success": False, "error": "Missing Bearer token"}), 401
        token = auth.split(" ", 1)[1].strip()
        try:
            sb = get_supabase_service()
            # Validate token using admin api
            res = sb.client.auth.get_user(token)
            user = getattr(res, "user", None)
            if not user or not user.id:
                return jsonify({"success": False, "error": "Invalid token"}), 401
            g.user_id = user.id
        except Exception:
            return jsonify({"success": False, "error": "Unauthorized"}), 401
        return fn(*args, **kwargs)
    return wrapper

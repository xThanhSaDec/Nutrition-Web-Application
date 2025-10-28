from __future__ import annotations
from flask import Blueprint, request, jsonify, g
from .utils import require_fields
from ..middlewares.auth import require_auth
from ..controllers.user_controller import upsert_profile_controller
from app.services.supabase_service import get_supabase_service  # type: ignore

bp = Blueprint('user', __name__, url_prefix='/api/user')


@bp.post('/profile')
@require_auth
def upsert_profile():
    data = request.get_json(force=True)
    require_fields(data, ['age','weight_kg','height_cm','gender'])
    # user_id từ JWT (g.user_id)
    payload = {**data, 'user_id': g.user_id}
    res = upsert_profile_controller(payload)
    return jsonify(res)


@bp.get('/profile')
@require_auth
def get_profile():
    sb = get_supabase_service()
    prof = sb.get_profile(g.user_id)
    if not prof:
        return jsonify({"success": False, "error": "Profile not found"}), 404
    return jsonify({"success": True, "profile": prof})

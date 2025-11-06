from __future__ import annotations
from flask import Blueprint, request, jsonify, g
from ..middlewares.auth import require_auth
from .utils import require_fields
from ..controllers.meals_controller import (
    log_meal_controller,
    meals_today_controller,
)
from app.services.supabase_service import get_supabase_service  # type: ignore
from datetime import date, datetime, timedelta

bp = Blueprint('meals', __name__, url_prefix='/api')


@bp.post('/meals/log')
@require_auth
def log_meal():
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file"}), 400
        try:
            servings = float(request.form.get('servings', 1))
        except Exception:
            return jsonify({"success": False, "error": "Invalid servings"}), 400
        meal_type = request.form.get('meal_type', 'unspecified')
        f = request.files['file']
        res = log_meal_controller(g.user_id, meal_type, servings, f.filename, f.read())
        status = 200 if res.get('success') else 500
        return jsonify(res), status
    except Exception as e:
        return jsonify({"success": False, "error": f"Unexpected server error: {str(e)}"}), 500


@bp.get('/meals/today')
@require_auth
def meals_today():
    return jsonify(meals_today_controller(g.user_id))


@bp.get('/meals/history')
@require_auth
def meals_history():
    s = request.args.get('start')
    e = request.args.get('end')
    today = date.today()
    start_d = datetime.fromisoformat(s).date() if s else (today - timedelta(days=7))
    end_d = datetime.fromisoformat(e).date() if e else today
    start_iso = datetime.combine(start_d, datetime.min.time()).isoformat()
    end_iso = datetime.combine(end_d, datetime.max.time()).isoformat()
    sb = get_supabase_service()
    res = (sb.client.table('food_logs').select('*')
           .eq('user_id', g.user_id)
           .gte('created_at', start_iso)
           .lte('created_at', end_iso)
           .order('created_at', desc=False).execute())
    logs = res.data or []
    daily = {}
    for r in logs:
        day = r['created_at'][:10]
        daily.setdefault(day, {"calories":0.0,"protein":0.0,"fat":0.0,"carbs":0.0,"fiber":0.0})
        for k in ["calories","protein","fat","carbs","fiber"]:
            daily[day][k] += float(r.get(k,0) or 0)
    return jsonify({"success": True, "range": {"start": start_d.isoformat(), "end": end_d.isoformat()}, "logs": logs, "daily_totals": daily})


@bp.get('/streak')
@require_auth
def streak():
    sb = get_supabase_service()
    start = (date.today() - timedelta(days=60)).isoformat()
    res = (sb.client.table('daily_summaries').select('day, complete')
           .eq('user_id', g.user_id).gte('day', start).order('day', desc=True).execute())
    st = 0
    for row in (res.data or []):
        if row.get('complete'): st += 1
        else: break
    return jsonify({"success": True, "streak": st})

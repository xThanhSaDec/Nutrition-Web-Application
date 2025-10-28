from __future__ import annotations
from flask import Blueprint, request, jsonify
from app.services.inference_service import get_inference_service  # type: ignore
from app.services.nutrition_service import get_nutrition_service  # type: ignore

bp = Blueprint('predict', __name__, url_prefix='/api')

@bp.post('/predict')
def predict():
    if 'file' not in request.files:
        return jsonify({"success": False, "error": "No file"}), 400
    content = request.files['file'].read()
    infer = get_inference_service()
    nutri = get_nutrition_service()
    pred = infer.predict(content)
    if not pred.get('success'):
        return jsonify({"success": False, "error": pred.get('error', 'predict failed')}), 500
    nres = nutri.get_nutrition(pred.get('class_name',''))
    nutrition = nres.get('nutrition') if nres.get('success') else {"calories":0,"protein":0,"fat":0,"carbs":0,"fiber":0}
    pred['nutrition'] = nutrition
    return jsonify(pred)

"""
Florina Safety Web Application Server (app.py)

Proactive Plant Toxicity Auditor, Multi-Stem Bouquet Scanner,
Grad-CAM Visual Explainability & Standardized Plant Safety Tag Generator.
"""

import base64
import io
import json
import os
import time
from pathlib import Path
from flask import Flask, jsonify, render_template, request, send_from_directory
from PIL import Image

from model_engine import FlorinaClassifierEngine, audit_bouquet

ROOT_DIR = Path(__file__).resolve().parent

app = Flask(
    __name__,
    template_folder=str(ROOT_DIR / "templates"),
    static_folder=str(ROOT_DIR / "static"),
)
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.jinja_env.auto_reload = True
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # 25 MB for multi-stem bouquet uploads

MODEL_PATH = ROOT_DIR / "models" / "mobilenetv3_flowers102_320_v4.keras"
DB_PATH = ROOT_DIR / "data" / "flowers_102_verified.json"
BENCHMARK_PATH = ROOT_DIR / "models" / "safety_benchmark_report.json"

# Load classifier engine & verified 102 safety database once at startup
engine = FlorinaClassifierEngine(model_path=MODEL_PATH, db_path=DB_PATH)
_model_mtime = MODEL_PATH.stat().st_mtime
_db_mtime = DB_PATH.stat().st_mtime


def get_engine() -> FlorinaClassifierEngine:
    global engine, _model_mtime, _db_mtime
    current_model_mtime = MODEL_PATH.stat().st_mtime
    current_db_mtime = DB_PATH.stat().st_mtime
    if current_model_mtime != _model_mtime or current_db_mtime != _db_mtime:
        engine = FlorinaClassifierEngine(model_path=MODEL_PATH, db_path=DB_PATH)
        _model_mtime = current_model_mtime
        _db_mtime = current_db_mtime
    return engine


with open(ROOT_DIR / "models" / "training_history_v3_320.json", "r", encoding="utf-8") as f:
    training_history = json.load(f)

SAMPLE_IMAGES_META = [
    {"filename": "20_giant_white_arum_lily.jpg", "label": "Calla / Arum Lily (TOXIC)"},
    {"filename": "43_sword_lily.jpg", "label": "Sword Lily / Gladiola (TOXIC)"},
    {"filename": "77_passion_flower.jpg", "label": "Passion Flower (TOXIC Foliage)"},
    {"filename": "46_wallflower.jpg", "label": "Wallflower (IRRITANT)"},
    {"filename": "41_barberton_daisy.jpg", "label": "Barberton Daisy (SAFE)"},
    {"filename": "52_wild_pansy.jpg", "label": "Wild Pansy (SAFE)"},
    {"filename": "95_bougainvillea.jpg", "label": "Bougainvillea (SAFE)"},
    {"filename": "64_silverbush.jpg", "label": "Silverbush (IRRITANT)"},
]


def _parse_household(raw) -> dict:
    default = {"cats": True, "dogs": True, "children": True, "pollinators": False}
    if not raw:
        return default
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except Exception:
            return default
    if isinstance(raw, dict):
        for k in default:
            if k in raw:
                default[k] = bool(raw[k])
    return default


def _decode_base64_image(data_url: str) -> Image.Image:
    if "," in data_url:
        data_url = data_url.split(",", 1)[1]
    raw = base64.b64decode(data_url)
    return Image.open(io.BytesIO(raw))


@app.route("/")
def index():
    benchmark = None
    if BENCHMARK_PATH.exists():
        try:
            benchmark = json.loads(BENCHMARK_PATH.read_text(encoding="utf-8"))
        except Exception:
            benchmark = None
    active_engine = get_engine()
    return render_template(
        "index.html",
        sample_images=SAMPLE_IMAGES_META,
        backend_name=active_engine.backend_name,
        training_history=training_history,
        benchmark=benchmark,
        total_flowers=len(active_engine.flowers_db),
    )


@app.route("/api/flowers", methods=["GET"])
def get_flowers():
    active_engine = get_engine()
    return jsonify(
        {
            "total": len(active_engine.flowers_db),
            "flowers": active_engine.flowers_db,
            "training_history": training_history,
        }
    )


@app.route("/api/benchmark", methods=["GET"])
def get_benchmark():
    if not BENCHMARK_PATH.exists():
        return jsonify({"available": False}), 404
    return jsonify(json.loads(BENCHMARK_PATH.read_text(encoding="utf-8")))


@app.route("/api/classify", methods=["POST"])
def classify_flower():
    t0 = time.time()
    img = None
    source_label = ""
    household = _parse_household(None)
    include_gradcam = True

    if request.is_json:
        payload = request.get_json(silent=True) or {}
        household = _parse_household(payload.get("household"))
        include_gradcam = bool(payload.get("include_gradcam", True))

        if "sample_filename" in payload:
            sample_name = Path(payload["sample_filename"]).name
            sample_path = ROOT_DIR / "data" / "sample_images" / sample_name
            if not sample_path.exists():
                return jsonify({"error": f"Sample image not found: {sample_name}"}), 404
            img = Image.open(sample_path)
            source_label = sample_name
        elif "image_base64" in payload:
            try:
                img = _decode_base64_image(payload["image_base64"])
                source_label = payload.get("label", "cropped_bloom.png")
            except Exception as exc:
                return jsonify({"error": f"Invalid cropped image data: {exc}"}), 400
        else:
            return jsonify({"error": "Provide sample_filename or image_base64."}), 400

    elif "file" in request.files:
        uploaded = request.files["file"]
        if not uploaded or not uploaded.filename:
            return jsonify({"error": "No image file selected."}), 400
        household = _parse_household(request.form.get("household"))
        include_gradcam = request.form.get("include_gradcam", "true").lower() != "false"
        raw_bytes = uploaded.read()
        try:
            img = Image.open(io.BytesIO(raw_bytes))
            source_label = uploaded.filename
        except Exception as exc:
            return jsonify({"error": f"Invalid image file: {exc}"}), 400
    else:
        return jsonify({"error": "Please upload an image or pick a sample flower."}), 400

    active_engine = get_engine()
    result = active_engine.predict_with_safety(
        img, household=household, top_k=5, include_gradcam=include_gradcam
    )
    elapsed_ms = round((time.time() - t0) * 1000, 1)

    return jsonify(
        {
            "source": source_label,
            "inference_ms": elapsed_ms,
            "backend": active_engine.backend_name,
            "top_prediction": result["top_prediction"],
            "predictions": result["predictions"],
            "triage": result["triage"],
            "gradcam_data_url": result["gradcam_data_url"],
            "focus_score": result["focus_score"],
        }
    )


@app.route("/api/audit-bouquet", methods=["POST"])
def audit_bouquet_endpoint():
    """
    Audits multiple cropped blooms or individual stem photos against the user's
    household risk profile and returns one clear bouquet-level safety verdict.
    """
    payload = request.get_json(silent=True) or {}
    stems_in = payload.get("stems") or []
    if not stems_in or not isinstance(stems_in, list):
        return jsonify({"error": "Provide at least one stem image to audit."}), 400
    if len(stems_in) > 10:
        return jsonify({"error": "Maximum 10 stems per bouquet audit."}), 400

    household = _parse_household(payload.get("household"))
    include_gradcam = bool(payload.get("include_gradcam", True))
    active_engine = get_engine()

    t0 = time.time()
    stem_results = []
    for idx, item in enumerate(stems_in, start=1):
        try:
            img = _decode_base64_image(item["image_base64"])
        except Exception as exc:
            return jsonify({"error": f"Invalid image for stem #{idx}: {exc}"}), 400
        res = active_engine.predict_with_safety(
            img, household=household, top_k=5, include_gradcam=include_gradcam
        )
        res["stem_label"] = item.get("label") or f"Bloom #{idx}"
        stem_results.append(res)

    summary = audit_bouquet(stem_results, household=household)
    return jsonify(
        {
            "inference_ms": round((time.time() - t0) * 1000, 1),
            "summary": summary,
            "stems": stem_results,
        }
    )


@app.route("/assets/<path:filename>")
def serve_assets(filename: str):
    return send_from_directory(ROOT_DIR / "assets", filename)


@app.route("/sample_images/<path:filename>")
def serve_sample_images(filename: str):
    return send_from_directory(ROOT_DIR / "data" / "sample_images", filename)


@app.route("/model_assets/<path:filename>")
def serve_model_assets(filename: str):
    return send_from_directory(ROOT_DIR / "models", filename)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print("\n" + "=" * 64)
    print("  FLORINA SAFETY - Proactive Plant Toxicity & Bouquet Auditor")
    print(f"  Model Engine : {engine.backend_name}")
    print(f"  Database     : {len(engine.flowers_db)} Verified Species (100% Safety Coverage)")
    print(f"  Local URL    : http://127.0.0.1:{port}")
    print("=" * 64 + "\n")
    app.run(host="0.0.0.0", port=port, debug=False)

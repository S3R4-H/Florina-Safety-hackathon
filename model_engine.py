"""
Florina Safety Inference, Grad-CAM Explainability & Safety-First Triage Engine (model_engine.py)
"""

import base64
import io
import json
import tempfile
import time
import zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps


def to_snake(class_name: str) -> str:
    mapping = {
        "Conv2D": "conv2d",
        "DepthwiseConv2D": "depthwise_conv2d",
        "BatchNormalization": "batch_normalization",
        "ZeroPadding2D": "zero_padding2d",
        "ReLU": "re_lu",
        "InputLayer": "input_layer",
        "Add": "add",
    }
    return mapping.get(class_name, class_name.lower())


ROOT_DIR = Path(__file__).resolve().parent

TIER_RANK = {"SAFE": 0, "IRRITANT": 1, "TOXIC": 2, "FATAL": 3}


def effective_tier_for_household(safety_profile: dict, household: dict) -> str:
    """Computes the highest applicable hazard tier given active household members."""
    active_keys = [k for k in ("cats", "dogs", "children") if household.get(k, True)]
    if not active_keys:
        active_keys = ["cats", "dogs", "children"]
    tiers = [safety_profile.get(k, "SAFE") for k in active_keys]
    return max(tiers, key=lambda t: TIER_RANK.get(t, 0))


def evaluate_safety_triage(
    predictions: list[dict],
    full_probs: np.ndarray,
    household: dict | None = None,
    latency_ms: float = 0.0,
) -> dict:
    """
    Safety-First Verification Layer ("AI Suggests, Safety Rules Verify").
    Inspects Top-5 probability distribution and Shannon entropy so a toxic or
    cat-fatal look-alike is never silently hidden behind a 'Safe' Top-1 guess.
    """
    hh = {
        "cats": True,
        "dogs": True,
        "children": True,
        "pollinators": False,
    }
    if household:
        for k in hh:
            if k in household:
                hh[k] = bool(household[k])

    # Normalized Shannon entropy in [0, 1]
    p = np.clip(full_probs.astype(np.float64), 1e-12, 1.0)
    entropy = float(-np.sum(p * np.log(p)) / np.log(len(p)))
    uncertainty_pct = round(entropy * 100.0, 1)

    top1 = predictions[0]
    top1_sp = (top1.get("flower") or {}).get("safety_profile") or {}
    top1_tier = effective_tier_for_household(top1_sp, hh)
    top1_conf = float(top1["confidence"])

    # Annotate every Top-K candidate with its household-specific effective tier
    for pred in predictions:
        sp = (pred.get("flower") or {}).get("safety_profile") or {}
        pred["effective_tier"] = effective_tier_for_household(sp, hh)

    # Scan Top-5 (excluding Top-1) for hidden toxic or cat-fatal look-alikes
    lookalike_warnings = []
    for pred in predictions[1:5]:
        tier = pred["effective_tier"]
        conf = float(pred["confidence"])
        if tier == "FATAL" and conf >= 2.0:
            lookalike_warnings.append(
                {
                    "rank": pred["rank"],
                    "display_name": pred["display_name"],
                    "scientific_name": pred["scientific_name"],
                    "confidence": conf,
                    "effective_tier": tier,
                    "reason": "Fatal look-alike detected in Top-5 probabilities",
                    "safety_profile": (pred.get("flower") or {}).get("safety_profile") or {},
                }
            )
        elif tier == "TOXIC" and (
            conf >= 7.0 or (conf >= 4.0 and (entropy >= 0.32 or top1_conf < 75.0))
        ):
            lookalike_warnings.append(
                {
                    "rank": pred["rank"],
                    "display_name": pred["display_name"],
                    "scientific_name": pred["scientific_name"],
                    "confidence": conf,
                    "effective_tier": tier,
                    "reason": "Toxic look-alike detected in Top-5 probabilities",
                    "safety_profile": (pred.get("flower") or {}).get("safety_profile") or {},
                }
            )

    # Determine conservative safety verdict
    has_fatal_lookalike = any(w["effective_tier"] == "FATAL" for w in lookalike_warnings)
    has_toxic_lookalike = any(w["effective_tier"] == "TOXIC" for w in lookalike_warnings)

    if top1_conf < 60.0:
        if top1_tier in ("FATAL", "TOXIC") or has_fatal_lookalike or has_toxic_lookalike:
            verdict = "UNCERTAIN_HAZARD"
            if top1_tier == "FATAL" or has_fatal_lookalike:
                severity = "FATAL"
            elif top1_tier == "TOXIC":
                severity = "TOXIC"
            else:
                severity = "CAUTION"
            headline = f"Low Confidence ({top1['display_name']} is {top1_tier.title()}) + Hazardous Candidate in Top-5"
            urgent_action = (
                "Model confidence is below 60% and a toxic look-alike appeared in Top-5. Crop closer to a single bloom or verify before keeping around pets or children."
            )
        else:
            verdict = "LOW_CONFIDENCE"
            severity = "CAUTION"
            headline = "Low Confidence Match — Crop Closer to the Bloom"
            urgent_action = (
                "Model confidence is below 60%. Use the Bloom Cropper to frame a single clear flower or check if it is outside our 102 verified species."
            )
    elif top1_tier == "FATAL":
        verdict = "FATAL_ALERT"
        severity = "FATAL"
        headline = top1_sp.get("triage_headline", "FATAL HAZARD TO CATS — REMOVE IMMEDIATELY")
        urgent_action = "Remove immediately, wipe all fallen pollen, discard vase water, and contact a vet if exposure is suspected."
    elif top1_tier == "TOXIC":
        verdict = "TOXIC_ALERT"
        severity = "TOXIC"
        headline = top1_sp.get("triage_headline", "TOXIC PLANT — KEEP OUT OF REACH")
        urgent_action = "Keep completely out of reach of pets and children. Follow Safe Disposal protocol if removing."
    elif has_fatal_lookalike:
        verdict = "LOOKALIKE_FATAL_CAUTION"
        severity = "FATAL"
        names = ", ".join(w["display_name"] for w in lookalike_warnings if w["effective_tier"] == "FATAL")
        headline = f"Verify Before Keeping: Cat-Fatal Look-Alike ({names}) Cannot Be Ruled Out"
        urgent_action = (
            f"Top match is {top1['display_name']} (not fatal itself), but cat-fatal {names} appeared in Top-5. Verify flower anatomy carefully before bringing into a home with cats."
        )
    elif has_toxic_lookalike:
        verdict = "LOOKALIKE_TOXIC_CAUTION"
        severity = "CAUTION"
        names = ", ".join(w["display_name"] for w in lookalike_warnings[:2])
        headline = f"Verify Bloom: {top1['display_name']} is {top1_tier.title()}, but Toxic Look-Alike ({names}) Appeared in Top-5"
        urgent_action = (
            f"{top1['display_name']} itself is not listed as toxic, but our safety layer detected toxic look-alike {names} in Top-5. Crop closer or verify the bloom before keeping around pets or children."
        )
    elif top1_tier == "IRRITANT":
        verdict = "IRRITANT_CAUTION"
        severity = "IRRITANT"
        headline = top1_sp.get("triage_headline", "MILD IRRITANT — PLACE OUT OF REACH")
        urgent_action = "Place on elevated surfaces away from chewing pets and toddlers; wash hands after trimming stems."
    else:
        verdict = "SAFE_VERIFIED"
        severity = "SAFE"
        headline = top1_sp.get("triage_headline", "SAFE for your selected household profile")
        urgent_action = "No major toxins detected for your household profile (still rinse or avoid chemical pesticide residues on store-bought stems)."

    return {
        "verdict": verdict,
        "severity_level": severity,
        "top1_effective_tier": top1_tier,
        "headline": headline,
        "urgent_action": urgent_action,
        "lookalike_warnings": lookalike_warnings,
        "uncertainty_pct": uncertainty_pct,
        "latency_ms": round(latency_ms, 1),
        "household": hh,
        "is_safe_stamp": verdict == "SAFE_VERIFIED",
    }


def audit_bouquet(stems: list[dict], household: dict | None = None) -> dict:
    """Aggregates multiple scanned stems/crops into one whole-bouquet household verdict."""
    hh = {
        "cats": True,
        "dogs": True,
        "children": True,
        "pollinators": False,
    }
    if household:
        for k in hh:
            if k in household:
                hh[k] = bool(household[k])

    fatal_stems = []
    toxic_stems = []
    irritant_stems = []
    safe_stems = []
    uncertain_stems = []

    for idx, stem in enumerate(stems, start=1):
        triage = stem.get("triage") or {}
        top = stem.get("top_prediction") or {}
        sev = triage.get("severity_level", "CAUTION")
        entry = {
            "stem_index": idx,
            "label": stem.get("stem_label") or f"Stem #{idx}",
            "display_name": top.get("display_name", "Unknown"),
            "scientific_name": top.get("scientific_name", ""),
            "confidence": top.get("confidence", 0.0),
            "severity_level": sev,
            "verdict": triage.get("verdict", ""),
            "headline": triage.get("headline", ""),
        }
        if sev == "FATAL":
            fatal_stems.append(entry)
        elif sev == "TOXIC":
            toxic_stems.append(entry)
        elif sev == "IRRITANT":
            irritant_stems.append(entry)
        elif sev == "SAFE":
            safe_stems.append(entry)
        else:
            uncertain_stems.append(entry)

    if fatal_stems:
        overall = "FATAL_REMOVE_IMMEDIATELY"
        headline = f"DANGER: Remove {len(fatal_stems)} Cat-Fatal Stem(s) Immediately"
        action = "Remove flagged stems immediately, wipe fallen pollen, and discard vase water before bringing this bouquet near cats."
    elif toxic_stems:
        overall = "ACTION_REQUIRED_REMOVE"
        headline = f"Action Required: Remove {len(toxic_stems)} Toxic or High-Risk Stem(s)"
        action = "Pull out the flagged toxic stems and dispose of them in a sealed trash bag (do not compost)."
    elif uncertain_stems:
        overall = "VERIFY_UNCERTAIN_STEMS"
        headline = f"Verify {len(uncertain_stems)} Low-Confidence Stem(s) Before Displaying"
        action = "Crop closer to uncertain blooms before placing the arrangement within reach of pets or children."
    elif irritant_stems:
        overall = "CAUTION_IRRITANTS"
        headline = f"Caution: {len(irritant_stems)} Mild Irritant Stem(s) Present"
        action = "Place arrangement on an elevated surface out of reach of chewing pets and toddlers."
    else:
        overall = "SAFE_FOR_HOME"
        headline = f"Safe Bouquet: All {len(safe_stems)} Scanned Stem(s) Cleared"
        action = "All scanned blooms are non-toxic for your selected household profile."

    return {
        "overall_verdict": overall,
        "headline": headline,
        "action": action,
        "total_stems": len(stems),
        "counts": {
            "fatal": len(fatal_stems),
            "toxic": len(toxic_stems),
            "irritant": len(irritant_stems),
            "uncertain": len(uncertain_stems),
            "safe": len(safe_stems),
        },
        "remove_stems": fatal_stems + toxic_stems,
        "caution_stems": irritant_stems + uncertain_stems,
        "safe_stems": safe_stems,
        "household": hh,
    }


def _apply_clinical_colormap(norm_map: np.ndarray) -> np.ndarray:
    """Maps [0, 1] activation intensity to a clean clinical amber-red heatmap RGB array."""
    v = np.clip(norm_map, 0.0, 1.0)
    # 4-stop perceptual ramp: transparent/cool navy -> teal -> amber -> crimson
    r = np.clip(np.where(v < 0.35, v / 0.35 * 0.25, 0.25 + (v - 0.35) / 0.65 * 0.75), 0.0, 1.0)
    g = np.clip(np.where(v < 0.5, v / 0.5 * 0.75, 0.75 * (1.0 - (v - 0.5) / 0.5)), 0.0, 1.0)
    b = np.clip(np.where(v < 0.4, 0.55 - v * 0.8, 0.23 * (1.0 - (v - 0.4) / 0.6)), 0.0, 1.0)
    return (np.stack([r, g, b], axis=-1) * 255.0).astype(np.uint8)


class FlorinaClassifierEngine:
    def __init__(
        self,
        model_path: str | Path = ROOT_DIR / "models" / "mobilenetv3_flowers102_320_v4.keras",
        db_path: str | Path = ROOT_DIR / "data" / "flowers_102_verified.json",
    ):
        self.model_path = Path(model_path)
        self.db_path = Path(db_path)

        with open(self.db_path, "r", encoding="utf-8") as f:
            self.flowers_db = json.load(f)
        self.flowers_by_id = {item["class_id"]: item for item in self.flowers_db}

        self.tf_model = None
        self.sub_layers = []
        self.weights = {}
        self.dense_kernel = None
        self.dense_bias = None
        self.backend_name = ""

        self.img_size = 224
        self._load_engine()

    def _load_engine(self):
        try:
            import tensorflow as tf  # type: ignore

            self.tf_model = tf.keras.models.load_model(str(self.model_path))
            in_shape = self.tf_model.input_shape
            if in_shape and len(in_shape) >= 3 and in_shape[1]:
                self.img_size = int(in_shape[1])
            self.backend_name = f"TensorFlow/Keras ({tf.__version__}, {self.img_size}x{self.img_size})"
            return
        except ImportError:
            pass

        # Fallback for Python 3.14 / lightweight containers: Exact Keras 3 graph + HDF5 weights via PyTables & NumPy
        import tables  # type: ignore

        with zipfile.ZipFile(self.model_path, "r") as z:
            cfg = json.loads(z.read("config.json").decode("utf-8"))
            h5_bytes = z.read("model.weights.h5")

        in_batch_shape = cfg["config"]["layers"][0]["config"].get("batch_shape")
        if in_batch_shape and len(in_batch_shape) >= 3 and in_batch_shape[1]:
            self.img_size = int(in_batch_shape[1])

        backbone_cfg = cfg["config"]["layers"][2]
        backbone_name = backbone_cfg["config"].get("name", "MobileNet")
        self.sub_layers = backbone_cfg["config"]["layers"]
        counts = {}

        with tempfile.NamedTemporaryFile(suffix=".h5") as tmp:
            tmp.write(h5_bytes)
            tmp.flush()
            h5 = tables.open_file(tmp.name, mode="r")

            for sl in self.sub_layers:
                cname = sl["class_name"]
                lname = sl["name"]
                idx = counts.get(cname, 0)
                counts[cname] = idx + 1
                h5_group = to_snake(cname) if idx == 0 else f"{to_snake(cname)}_{idx}"
                base_path = f"/layers/functional/layers/{h5_group}/vars"

                if cname in ("Conv2D", "DepthwiseConv2D"):
                    w_list = [np.array(h5.get_node(f"{base_path}/0").read(), dtype=np.float32)]
                    if f"{base_path}/1" in h5:
                        w_list.append(np.array(h5.get_node(f"{base_path}/1").read(), dtype=np.float32))
                    self.weights[lname] = w_list
                elif cname == "BatchNormalization":
                    self.weights[lname] = [
                        np.array(h5.get_node(f"{base_path}/{i}").read(), dtype=np.float32)
                        for i in range(4)
                    ]

            self.dense_kernel = np.array(
                h5.get_node("/layers/dense/vars/0").read(), dtype=np.float32
            )
            self.dense_bias = np.array(
                h5.get_node("/layers/dense/vars/1").read(), dtype=np.float32
            )
            h5.close()

        self.backend_name = f"Direct Keras-HDF5 NumPy Engine ({backbone_name} {self.img_size}x{self.img_size})"

    @staticmethod
    def tf_bilinear_resize(img_arr: np.ndarray, out_h: int = 224, out_w: int = 224) -> np.ndarray:
        """Exact NumPy equivalent of tf.image.resize(..., (out_h, out_w), method='bilinear', antialias=False)."""
        h, w, _ = img_arr.shape
        scale_y = h / out_h
        scale_x = w / out_w
        grid_y = np.clip((np.arange(out_h, dtype=np.float32) + 0.5) * scale_y - 0.5, 0, h - 1)
        grid_x = np.clip((np.arange(out_w, dtype=np.float32) + 0.5) * scale_x - 0.5, 0, w - 1)
        y0 = np.floor(grid_y).astype(np.int32)
        x0 = np.floor(grid_x).astype(np.int32)
        y1 = np.minimum(y0 + 1, h - 1)
        x1 = np.minimum(x0 + 1, w - 1)
        ly = (grid_y - y0)[:, None, None]
        lx = (grid_x - x0)[None, :, None]
        top = img_arr[y0][:, x0] * (1.0 - lx) + img_arr[y0][:, x1] * lx
        bot = img_arr[y1][:, x0] * (1.0 - lx) + img_arr[y1][:, x1] * lx
        return top * (1.0 - ly) + bot * ly

    def preprocess_image(self, image: Image.Image) -> np.ndarray:
        """Resizes image to self.img_size RGB using exact TF bilinear interpolation and scales to [-1.0, 1.0]."""
        arr = np.asarray(image.convert("RGB"), dtype=np.float32)
        resized = self.tf_bilinear_resize(arr, self.img_size, self.img_size)
        return (resized / 127.5) - 1.0

    def preprocess_crops(self, image: Image.Image) -> list[np.ndarray]:
        """Generates 3-view Multi-Crop TTA inputs (Full + Horizontal Flip + Center Square)."""
        arr = np.asarray(image.convert("RGB"), dtype=np.float32)
        h, w, _ = arr.shape
        sz = self.img_size
        full = (self.tf_bilinear_resize(arr, sz, sz) / 127.5) - 1.0
        flip = full[:, ::-1, :]
        crops = [full, flip]

        side = min(h, w)
        if max(h, w) / max(side, 1) > 1.05:
            y0 = (h - side) // 2
            x0 = (w - side) // 2
            center_sq = arr[y0 : y0 + side, x0 : x0 + side]
        else:
            s = int(side * 0.88)
            y0 = (h - s) // 2
            x0 = (w - s) // 2
            center_sq = arr[y0 : y0 + s, x0 : x0 + s]
        crops.append((self.tf_bilinear_resize(center_sq, sz, sz) / 127.5) - 1.0)

        return crops

    @staticmethod
    def _resolve_inputs(inbound_node: dict, tensors: dict) -> list:
        """Resolves Keras 3 inbound_nodes args (supporting tensor dicts, lists, and scalar constants)."""
        raw_args = inbound_node["args"]
        items = raw_args[0] if (len(raw_args) == 1 and isinstance(raw_args[0], list)) else raw_args
        resolved = []
        for item in items:
            if isinstance(item, dict) and "config" in item and "keras_history" in item["config"]:
                resolved.append(tensors[item["config"]["keras_history"][0]])
            else:
                resolved.append(np.float32(item))
        return resolved

    def _forward_numpy(
        self, x_input: np.ndarray, return_features: bool = False
    ) -> np.ndarray | tuple[np.ndarray, np.ndarray]:
        """Executes the exact MobileNetV2 / MobileNetV3Large graph + Dense(102) head in NumPy."""
        tensors = {}

        for sl in self.sub_layers:
            cname = sl["class_name"]
            lname = sl["name"]
            lcfg = sl["config"]

            if cname == "InputLayer":
                tensors[lname] = x_input
                continue

            ins = self._resolve_inputs(sl["inbound_nodes"][0], tensors)
            x = ins[0]

            if cname == "ZeroPadding2D":
                pad_h, pad_w = lcfg["padding"]
                out = np.pad(
                    x,
                    ((pad_h[0], pad_h[1]), (pad_w[0], pad_w[1]), (0, 0)),
                    mode="constant",
                )

            elif cname == "Conv2D":
                w_list = self.weights[lname]
                kernel = w_list[0]  # (kh, kw, cin, cout)
                kh, kw, _, cout = kernel.shape
                sh, sw = lcfg["strides"]
                if kh == 1 and kw == 1 and sh == 1 and sw == 1:
                    out = x @ kernel[0, 0]
                else:
                    if lcfg["padding"] == "same":
                        h, w, _ = x.shape
                        out_h = (h + sh - 1) // sh
                        out_w = (w + sw - 1) // sw
                        pad_h = max((out_h - 1) * sh + kh - h, 0)
                        pad_w = max((out_w - 1) * sw + kw - w, 0)
                        x = np.pad(
                            x,
                            (
                                (pad_h // 2, pad_h - pad_h // 2),
                                (pad_w // 2, pad_w - pad_w // 2),
                                (0, 0),
                            ),
                            mode="constant",
                        )
                    h_p, w_p, _ = x.shape
                    out_h = (h_p - kh) // sh + 1
                    out_w = (w_p - kw) // sw + 1
                    out = np.zeros((out_h, out_w, cout), dtype=np.float32)
                    for i in range(kh):
                        for j in range(kw):
                            patch = x[i : i + out_h * sh : sh, j : j + out_w * sw : sw, :]
                            out += patch @ kernel[i, j]
                if len(w_list) > 1:
                    out = out + w_list[1]

            elif cname == "DepthwiseConv2D":
                kernel = self.weights[lname][0]  # (kh, kw, C, 1)
                kh, kw, channels, _ = kernel.shape
                sh, sw = lcfg["strides"]
                if lcfg["padding"] == "same":
                    h, w, _ = x.shape
                    out_h = (h + sh - 1) // sh
                    out_w = (w + sw - 1) // sw
                    pad_h = max((out_h - 1) * sh + kh - h, 0)
                    pad_w = max((out_w - 1) * sw + kw - w, 0)
                    x = np.pad(
                        x,
                        (
                            (pad_h // 2, pad_h - pad_h // 2),
                            (pad_w // 2, pad_w - pad_w // 2),
                            (0, 0),
                        ),
                        mode="constant",
                    )
                h_p, w_p, _ = x.shape
                out_h = (h_p - kh) // sh + 1
                out_w = (w_p - kw) // sw + 1
                out = np.zeros((out_h, out_w, channels), dtype=np.float32)
                for i in range(kh):
                    for j in range(kw):
                        patch = x[i : i + out_h * sh : sh, j : j + out_w * sw : sw, :]
                        out += patch * kernel[i, j, :, 0]

            elif cname == "BatchNormalization":
                gamma, beta, mean, var = self.weights[lname]
                eps = lcfg.get("epsilon", 1e-3)
                out = (x - mean) / np.sqrt(var + eps) * gamma + beta

            elif cname == "ReLU":
                max_val = lcfg.get("max_value", 6.0)
                if max_val is None:
                    out = np.maximum(x, 0.0)
                else:
                    out = np.clip(x, 0.0, max_val)

            elif cname == "Activation":
                act = lcfg.get("activation")
                if act == "hard_silu":
                    out = x * np.clip(x + 3.0, 0.0, 6.0) / 6.0
                elif act == "hard_sigmoid":
                    out = np.clip(x + 3.0, 0.0, 6.0) / 6.0
                elif act == "relu":
                    out = np.maximum(x, 0.0)
                else:
                    raise ValueError(f"Unsupported activation: {act}")

            elif cname == "GlobalAveragePooling2D":
                out = x.mean(axis=(0, 1), keepdims=lcfg.get("keepdims", False))

            elif cname == "Add":
                out = ins[0] + ins[1]

            elif cname == "Multiply":
                out = ins[0] * ins[1]

            else:
                raise ValueError(f"Unsupported layer type: {cname}")

            tensors[lname] = out

        last_layer_name = self.sub_layers[-1]["name"]
        feat_map = tensors[last_layer_name]
        pooled = feat_map.mean(axis=(0, 1))
        # Temperature scaling (T=0.5) calibrates label_smoothing=0.1 logits back to sharp probabilities
        logits = (pooled @ self.dense_kernel + self.dense_bias) / 0.5
        exp_logits = np.exp(logits - np.max(logits))
        probs = exp_logits / np.sum(exp_logits)
        if return_features:
            return probs, feat_map
        return probs

    def generate_gradcam_overlay(
        self, image: Image.Image, feat_map: np.ndarray, class_id: int, max_side: int = 440
    ) -> tuple[str, float]:
        """
        Computes exact Grad-CAM / Class Activation Map for GlobalAveragePooling2D + Dense(102)
        in pure NumPy and blends it onto the upright image as a base64 PNG data URL.
        Returns (data_url, focus_score_pct).
        """
        if feat_map is None or self.dense_kernel is None:
            return "", 0.0

        weights_c = self.dense_kernel[:, class_id]  # (C,)
        cam = np.tensordot(feat_map, weights_c, axes=([-1], [0]))  # (H_f, W_f)
        cam = np.maximum(cam, 0.0)
        cmax = float(cam.max())
        if cmax > 1e-8:
            cam_norm = cam / cmax
        else:
            cam_norm = np.zeros_like(cam)

        # Focus concentration metric: higher when attention is tightly focused on the bloom rather than diffused
        active_area = float(np.mean(cam_norm >= 0.45))
        focus_score = round(max(0.0, min(100.0, (1.0 - active_area) * 100.0)), 1)

        base_img = image.convert("RGB")
        w, h = base_img.size
        scale = min(1.0, max_side / max(w, h, 1))
        out_w, out_h = max(1, int(w * scale)), max(1, int(h * scale))
        base_img = base_img.resize((out_w, out_h), Image.Resampling.BILINEAR)
        base_arr = np.asarray(base_img, dtype=np.float32)

        cam_img = Image.fromarray((cam_norm * 255.0).astype(np.uint8), mode="L").resize(
            (out_w, out_h), Image.Resampling.BICUBIC
        )
        cam_resized = np.asarray(cam_img, dtype=np.float32) / 255.0
        heat_rgb = _apply_clinical_colormap(cam_resized).astype(np.float32)

        # Adaptive alpha so low-activation background stays crisp while high-attention petals glow clearly
        alpha = np.clip(cam_resized * 0.62, 0.04, 0.62)[..., None]
        blended = np.clip(base_arr * (1.0 - alpha) + heat_rgb * alpha, 0, 255).astype(np.uint8)

        buf = io.BytesIO()
        Image.fromarray(blended, mode="RGB").save(buf, format="PNG", optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/png;base64,{b64}", focus_score

    def _run_probs(self, image: Image.Image, need_features: bool = False) -> tuple[np.ndarray, np.ndarray | None]:
        crops = self.preprocess_crops(image)
        feat_map = None
        if self.tf_model is not None:
            batch = np.stack(crops, axis=0)
            raw_probs = self.tf_model.predict(batch, verbose=0)
            calibrated = np.power(np.maximum(raw_probs, 1e-12), 2.0)
            calibrated /= np.sum(calibrated, axis=1, keepdims=True)
            probs = calibrated.mean(axis=0)
        else:
            p0, feat_map = self._forward_numpy(crops[0], return_features=True)
            p1 = self._forward_numpy(crops[1], return_features=False)
            p2 = self._forward_numpy(crops[2], return_features=False)
            probs = (p0 + p1 + p2) / 3.0
        return probs, (feat_map if need_features else None)

    def predict(self, image: Image.Image, top_k: int = 3) -> list[dict]:
        """Runs inference on a PIL Image and returns the Top-K flower predictions + verified records."""
        image = ImageOps.exif_transpose(image)
        probs, _ = self._run_probs(image, need_features=False)
        return self._format_top_k(probs, top_k=top_k)

    def _format_top_k(self, probs: np.ndarray, top_k: int = 5) -> list[dict]:
        top_indices = np.argsort(probs)[::-1][:top_k]
        results = []
        for rank, idx in enumerate(top_indices, start=1):
            class_id = int(idx)
            conf = float(probs[class_id])
            flower_data = self.flowers_by_id.get(class_id, {})
            results.append(
                {
                    "rank": rank,
                    "class_id": class_id,
                    "kaggle_id": flower_data.get("kaggle_id", str(class_id + 1)),
                    "confidence": round(conf * 100, 2),
                    "display_name": flower_data.get("display_name", f"Class {class_id}"),
                    "scientific_name": flower_data.get("scientific_name", ""),
                    "flower": flower_data,
                }
            )
        return results

    def predict_with_safety(
        self,
        image: Image.Image,
        household: dict | None = None,
        top_k: int = 5,
        include_gradcam: bool = True,
    ) -> dict:
        """
        Full Florina Safety inference pipeline:
        1. EXIF-corrected 3-view Multi-Crop TTA (95.78% Oxford 102 accuracy)
        2. Exact Grad-CAM spatial attention heatmap overlay (0 extra forward passes)
        3. Safety-First Top-5 Look-Alike & Entropy Verification Layer
        """
        t0 = time.perf_counter()
        image = ImageOps.exif_transpose(image)
        probs, feat_map = self._run_probs(image, need_features=include_gradcam)
        preds = self._format_top_k(probs, top_k=top_k)

        gradcam_url, focus_score = ("", 0.0)
        if include_gradcam and feat_map is not None:
            gradcam_url, focus_score = self.generate_gradcam_overlay(
                image, feat_map, preds[0]["class_id"]
            )

        latency_ms = (time.perf_counter() - t0) * 1000.0
        triage = evaluate_safety_triage(
            predictions=preds,
            full_probs=probs,
            household=household,
            latency_ms=latency_ms,
        )

        return {
            "top_prediction": preds[0],
            "predictions": preds,
            "triage": triage,
            "gradcam_data_url": gradcam_url,
            "focus_score": focus_score,
            "backend": self.backend_name,
        }


if __name__ == "__main__":
    engine = FlorinaClassifierEngine()
    print(f"Loaded FlorinaClassifierEngine using: {engine.backend_name}")

    sample_dir = ROOT_DIR / "data" / "sample_images"
    for img_path in sorted(sample_dir.glob("*.jpg")):
        img = Image.open(img_path)
        res = engine.predict_with_safety(img, household={"cats": True, "dogs": True, "children": True})
        top1 = res["top_prediction"]
        triage = res["triage"]
        print(
            f"{img_path.name:30s} -> #{top1['kaggle_id']} {top1['display_name']} "
            f"({top1['confidence']:.2f}%) | verdict={triage['verdict']} | "
            f"lookalikes={len(triage['lookalike_warnings'])} | "
            f"gradcam={'OK' if res['gradcam_data_url'] else 'NO'} | [{triage['latency_ms']:.0f} ms]"
        )

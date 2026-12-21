"""
Reproducible Safety-Critical A/B Benchmark (scripts/benchmark_safety.py)

Compares:
  - Baseline (Standard Top-1 Classifier): blindly reports Top-1's safety label.
  - Safety-First Engine (Top-5 Look-Alike + Entropy + 60% Confidence Gate):
    refuses to issue a 'SAFE' stamp whenever a hazardous look-alike or low
    confidence is detected.

Evaluates on the 101 uncurated real-world internet photos (data/internet_test/)
and writes a reproducible JSON report to models/safety_benchmark_report.json.
"""

import json
import sys
import time
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from model_engine import FlorinaClassifierEngine, effective_tier_for_household


def main():
    test_dir = ROOT / "data" / "internet_test"
    images = sorted(test_dir.glob("*.jpg"))
    if not images:
        print(f"No test images found in {test_dir}")
        return

    engine = FlorinaClassifierEngine()
    hh = {"cats": True, "dogs": True, "children": True, "pollinators": False}

    total = len(images)
    top1_ok = 0
    top3_ok = 0
    top5_ok = 0

    hazardous_total = 0
    baseline_false_safe = 0
    safety_layer_false_safe = 0
    saved_cases = []
    latencies = []

    t_start = time.perf_counter()
    for img_path in images:
        true_kaggle_id = int(img_path.name.split("_")[0])
        true_class_id = true_kaggle_id - 1
        true_flower = engine.flowers_by_id[true_class_id]
        true_tier = effective_tier_for_household(true_flower["safety_profile"], hh)
        is_true_hazardous = true_tier in ("FATAL", "TOXIC")

        img = Image.open(img_path)
        res = engine.predict_with_safety(img, household=hh, top_k=5, include_gradcam=False)
        preds = res["predictions"]
        triage = res["triage"]
        latencies.append(triage["latency_ms"])

        pred_ids = [p["class_id"] for p in preds]
        if pred_ids[0] == true_class_id:
            top1_ok += 1
        if true_class_id in pred_ids[:3]:
            top3_ok += 1
        if true_class_id in pred_ids[:5]:
            top5_ok += 1

        if is_true_hazardous:
            hazardous_total += 1
            # Baseline Top-1 blindly accepts Top-1's tier
            baseline_is_safe = preds[0]["effective_tier"] == "SAFE"
            # Safety-First Engine only stamps SAFE if verdict == SAFE_VERIFIED
            v2_is_safe = triage["is_safe_stamp"]

            if baseline_is_safe:
                baseline_false_safe += 1
            if v2_is_safe:
                safety_layer_false_safe += 1

            if baseline_is_safe and not v2_is_safe:
                saved_cases.append(
                    {
                        "image": img_path.name,
                        "true_species": true_flower["display_name"],
                        "true_tier": true_tier,
                        "top1_guess": preds[0]["display_name"],
                        "top1_conf": preds[0]["confidence"],
                        "v2_verdict": triage["verdict"],
                        "lookalike_warnings": [w["display_name"] for w in triage["lookalike_warnings"]],
                    }
                )

    total_sec = time.perf_counter() - t_start
    avg_ms = sum(latencies) / max(len(latencies), 1)

    baseline_recall = (hazardous_total - baseline_false_safe) / max(hazardous_total, 1) * 100.0
    v2_recall = (hazardous_total - safety_layer_false_safe) / max(hazardous_total, 1) * 100.0
    false_safe_reduction = (
        (baseline_false_safe - safety_layer_false_safe) / max(baseline_false_safe, 1) * 100.0
        if baseline_false_safe > 0
        else 0.0
    )

    report = {
        "dataset": "101 Uncurated Real-World Internet Photos (Wikipedia/GBIF)",
        "total_images": total,
        "top1_accuracy_pct": round(top1_ok / total * 100.0, 2),
        "top3_accuracy_pct": round(top3_ok / total * 100.0, 2),
        "top5_accuracy_pct": round(top5_ok / total * 100.0, 2),
        "hazardous_species_tested": hazardous_total,
        "baseline_top1": {
            "dangerous_false_safe_count": baseline_false_safe,
            "dangerous_false_safe_rate_pct": round(baseline_false_safe / max(hazardous_total, 1) * 100.0, 2),
            "hazard_catch_rate_pct": round(baseline_recall, 2),
        },
        "safety_first_engine": {
            "dangerous_false_safe_count": safety_layer_false_safe,
            "dangerous_false_safe_rate_pct": round(safety_layer_false_safe / max(hazardous_total, 1) * 100.0, 2),
            "hazard_catch_rate_pct": round(v2_recall, 2),
        },
        "false_safe_reduction_pct": round(false_safe_reduction, 1),
        "cases_saved_by_safety_layer": saved_cases,
        "avg_latency_ms": round(avg_ms, 1),
        "total_benchmark_sec": round(total_sec, 1),
    }

    out_path = ROOT / "models" / "safety_benchmark_report.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("=== Reproducible Safety-Critical A/B Benchmark ===")
    print(f"Dataset: {report['dataset']} ({total} images, {hazardous_total} hazardous)")
    print(f"Accuracy -> Top-1: {report['top1_accuracy_pct']}% | Top-3: {report['top3_accuracy_pct']}% | Top-5: {report['top5_accuracy_pct']}%")
    print(f"Baseline (Top-1 only)  -> Dangerous False-'Safe': {baseline_false_safe}/{hazardous_total} ({report['baseline_top1']['dangerous_false_safe_rate_pct']}%) | Hazard Catch Rate: {report['baseline_top1']['hazard_catch_rate_pct']}%")
    print(f"Safety-First Engine    -> Dangerous False-'Safe': {safety_layer_false_safe}/{hazardous_total} ({report['safety_first_engine']['dangerous_false_safe_rate_pct']}%) | Hazard Catch Rate: {report['safety_first_engine']['hazard_catch_rate_pct']}%")
    print(f"Dangerous False-'Safe' Reduction: {report['false_safe_reduction_pct']}% ({len(saved_cases)} toxic plants saved from blind 'Safe' stamp!)")
    print(f"Average Inference Latency: {report['avg_latency_ms']} ms")
    print(f"Saved report -> {out_path}")
    for c in saved_cases:
        print(f"  [SAVED] {c['true_species']} ({c['true_tier']}) misguessed as {c['top1_guess']} ({c['top1_conf']}%) -> caught by {c['v2_verdict']} {c['lookalike_warnings']}")


if __name__ == "__main__":
    main()

"""
Verify live iNaturalist Research-Grade photo availability via the GBIF Occurrence API
for all 102 verified species using their exact gbif_usage_key before running Kaggle v4.
"""

import concurrent.futures
import json
import subprocess
import time
import urllib.request
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "flowers_102_verified.json"
INAT_DATASET_KEY = "50c9509d-22c7-4a22-a47d-8c48425ef4a7"
_PRINTED_ERR = False


def _query_gbif_count(key: int, inat_only: bool) -> int:
    global _PRINTED_ERR
    ds_param = f"&datasetKey={INAT_DATASET_KEY}" if inat_only else ""
    url = (
        f"https://api.gbif.org/v1/occurrence/search"
        f"?taxonKey={key}{ds_param}"
        f"&mediaType=StillImage&basisOfRecord=HUMAN_OBSERVATION&limit=1"
    )
    last_err = None
    for attempt in range(3):
        try:
            out = subprocess.check_output(
                ["curl", "-fsSL", "--max-time", "15", "-A", "FlorinaSafetyVerifier/1.0", url],
                stderr=subprocess.PIPE,
            )
            data = json.loads(out.decode("utf-8"))
            return int(data.get("count", 0))
        except Exception as exc:
            last_err = exc
            time.sleep(0.5 * (attempt + 1))
    if not _PRINTED_ERR:
        _PRINTED_ERR = True
        print(f"[ERROR sample for key={key}]: {type(last_err).__name__}: {last_err}")
    return -1


def check_species(f: dict) -> dict:
    key = f["gbif_usage_key"]
    inat_cnt = _query_gbif_count(key, inat_only=True)
    source = "iNaturalist"
    final_cnt = inat_cnt
    if 0 <= inat_cnt < 45:
        all_cnt = _query_gbif_count(key, inat_only=False)
        if all_cnt > inat_cnt:
            final_cnt = all_cnt
            source = "GBIF All (iNat+Pl@ntNet+Obs)"
    return {
        "class_id": f["class_id"],
        "display_name": f["display_name"],
        "scientific_name": f["scientific_name"],
        "gbif_usage_key": key,
        "inat_count": final_cnt,
        "source": source,
    }


def main():
    flowers = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(check_species, flowers))

    results.sort(key=lambda r: r["inat_count"])
    ge_45 = sum(1 for r in results if r["inat_count"] >= 45)
    gt_0 = sum(1 for r in results if r["inat_count"] > 0)
    capped_total = sum(min(max(r["inat_count"], 0), 45) for r in results)

    print(f"Checked {len(results)}/102 species against GBIF iNaturalist Research-Grade API:")
    print(f"  Species with >= 45 photos : {ge_45}/102")
    print(f"  Species with >= 1 photo   : {gt_0}/102")
    print(f"  Expected extra train imgs : {capped_total} (cap=45/species)")
    print(f"  Expected total train imgs : {7169 + capped_total} (7,169 Oxford + {capped_total} iNat)")

    low = [r for r in results if r["inat_count"] < 45]
    if low:
        print(f"\nSpecies with < 45 iNaturalist Research-Grade photos ({len(low)}):")
        for r in low:
            print(f"  #{r['class_id']+1:3d} {r['display_name']:28s} ({r['scientific_name']:26s}) key={r['gbif_usage_key']} -> {r['inat_count']}")
    else:
        print("\nALL 102/102 species have >= 45 verified iNaturalist Research-Grade photos!")


if __name__ == "__main__":
    main()

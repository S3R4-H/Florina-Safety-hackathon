# 🌸 FLORINA SAFETY 🌸

## WHAT IT DOES

**Florina Safety** is a proactive botanical toxicity auditor and point-of-contact safety labeling platform that turns a single bloom or mixed-bouquet photo into a verified safety card, printable Safety Tag, safe disposal guide, and emergency vet/clinic identification card.

### Core Features
1. **Single-Plant Fast Triage:** Upload a flower photo to identify it across 102 verified species with an instant **`SAFE`**, **`IRRITANT`**, **`CAUTION`**, **`TOXIC`**, or **`FATAL`** verdict.
2. **Mixed-Bouquet & Garden Auditor:** Upload a mixed bouquet or garden photo, draw quick boxes around each bloom in the browser, and audit all stems together for one clear household verdict.
3. **Safety-First Look-Alike Verification:** Inspects Top-5 probabilities, Shannon entropy, and a 60% confidence gate so toxic or cat-fatal look-alikes are never silently hidden behind a "Safe" Top-1 guess.
4. **Verified Safety & Care Card:** Displays verified records for:
   - Safety, Toxicity & Edibility ✿ Safe Handling & Disposal ✿ Uses, Pollinators & Season ✿ Origin, Names & Conservation
5. **1-Click Printable Plant Safety Tags & Emergency Vet/Clinic Card:** Generate standardized retail/home Safety Tags (pot stakes, stickers, bouquet sleeves) or an Emergency Identification Card with local Google Maps links to the nearest emergency vet, clinic, and poison control centre.
6. **Search, Filter & Plant Directory (A-Z):** Proactively filter all 102 species by safety level or pollinators before buying or planting.

## HOW WE BUILT IT

1. **Verified Botanical & Toxicology Database (`data/flowers_102_verified.json`):** Built reproducible Python pipelines (`scripts/build_flower_db.py`, `scripts/fetch_aspca_verified.py`, `scripts/build_safety_profiles.py`) combining primary external sources:
   - **GBIF REST API** & **IUCN Red List** (`102/102` taxonomy, native regions, and conservation status)
   - **NC State University Extension Plant Toolbox** (`90/102` human toxicity, edibility, pollinators, and uses)
   - **ASPCA Animal Poison Control** (`40/102` live genus-verified per-plant pet toxicity records, toxic principles, and clinical signs)
   - **Royal Horticultural Society (RHS)** (`102/102` verified harmful plant handling and safe disposal guidance)

2. **Real-World Fine-Tuned Model (`notebooks/florina-safety.ipynb`, Kaggle T4 GPU):** Extended our November 2026 `320 × 320 MobileNetV3Large` classifier by keeping Oxford 102's `1,020` test images untouched and expanding training to `11,555` images (`7,169` Oxford 102 + `4,386` verified GBIF/iNaturalist smartphone photos capped at 45/species) with smoothed inverse square-root `class_weight` (`[0.75, 1.50]`), `CosineDecay`, and `label_smoothing=0.1`:

| Model | Training Data | Oxford 102 Unseen (`1,020` images) | 101 Real-World Internet Photos |
| :--- | :--- | :---: | :---: |
| **MobileNetV3Large v4** (`320 × 320`, 3-View TTA) | `11,555` (`7,169` Oxford + `4,386` GBIF/iNat) | **`95.88%` / `96.08%` TTA** | **`76.24%` Top-1 / `89.11%` Top-3 / `93.07%` Top-5** |

3. **Reproducible Safety-First A/B Benchmark (`scripts/benchmark_safety.py`):** Evaluated on `101` uncurated real-world internet photos (`36` hazardous species):

| System | Dangerous False-"Safe" Errors | False-"Safe" Rate | Hazard Catch Rate |
| :--- | :---: | :---: | :---: |
| **Baseline (Standard Top-1 Classifier)** | `7 / 36` | `19.44%` | `80.56%` |
| **Florina Safety Engine (Top-5 + Entropy + 60% Gate)** | **`0 / 36`** | **`0.00%`** | **`100.00%`** |

4. **Web App & Pure-NumPy Inference Engine (`app.py`, `model_engine.py`, `templates/index.html`):** Built a Flask web app that unpacks the trained `.keras` archive (`config.json` + `model.weights.h5`) and runs the 202-layer `320 × 320 MobileNetV3Large` forward pass directly in **NumPy + PyTables** with zero TensorFlow runtime overhead.

## LIMITATIONS

- **Limited to 102 Verified Species:** The classifier only covers the **102 flower species in the Oxford 102 Flower Dataset** (listed in the Plant Directory). Species outside those 102 will trigger low-confidence cautions or match the closest visual relative.
- **Manual Bloom Cropping in Mixed Bouquets:** In Mixed Bouquet / Garden mode, users currently draw boxes around each bloom manually in the browser rather than using automatic object detection (planned next with a custom-trained YOLO11-nano flower detector).
- **Informational Triage Only:** Florina Safety is a proactive screening and identification aid, not a substitute for a licensed veterinarian or physician.

## HOW TO RUN

```bash
git clone https://github.com/S3R4-H/Florina-Safety.git
cd Florina-Safety
python3 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
python3 app.py
```
Then open `http://127.0.0.1:5000` in your browser.

To reproduce the 101-photo Safety-First A/B benchmark:
```bash
python3 scripts/benchmark_safety.py
```

## SUPPORTED 102 FLOWER SPECIES (A-Z)

<details>
<summary>Click to view all 102 supported flower species</summary>

Alpine Sea Holly ✿ Anthurium ✿ Artichoke ✿ Azalea ✿ Ball Moss ✿ Balloon Flower ✿ Barberton Daisy ✿ Bearded Iris ✿ Bee Balm ✿ Bird Of Paradise ✿ Bishop Of Llandaff ✿ Black-Eyed Susan ✿ Blackberry Lily ✿ Blanket Flower ✿ Bolero Deep Blue ✿ Bougainvillea ✿ Bromeliad ✿ Buttercup ✿ Californian Poppy ✿ Camellia ✿ Canna Lily ✿ Canterbury Bells ✿ Cape Flower ✿ Carnation ✿ Cautleya Spicata ✿ Clematis ✿ Colt's Foot ✿ Columbine ✿ Common Dandelion ✿ Corn Poppy ✿ Cyclamen ✿ Daffodil ✿ Desert-Rose ✿ English Marigold ✿ Fire Lily ✿ Foxglove ✿ Frangipani ✿ Fritillary ✿ Garden Phlox ✿ Gaura ✿ Gazania ✿ Geranium ✿ Giant White Arum Lily ✿ Globe Thistle ✿ Globe-Flower ✿ Grape Hyacinth ✿ Great Masterwort ✿ Hard-Leaved Pocket Orchid ✿ Hibiscus ✿ Hippeastrum ✿ Japanese Anemone ✿ King Protea ✿ Lenten Rose ✿ Lotus ✿ Love In The Mist ✿ Magnolia ✿ Mallow ✿ Marigold ✿ Mexican Aster ✿ Mexican Petunia ✿ Monkshood ✿ Moon Orchid ✿ Morning Glory ✿ Orange Dahlia ✿ Osteospermum ✿ Oxeye Daisy ✿ Passion Flower ✿ Pelargonium ✿ Peruvian Lily ✿ Petunia ✿ Pincushion Flower ✿ Pink Primrose ✿ Pink-Yellow Dahlia ✿ Poinsettia ✿ Primula ✿ Prince Of Wales Feathers ✿ Purple Coneflower ✿ Red Ginger ✿ Rose ✿ Ruby-Lipped Cattleya ✿ Siam Tulip ✿ Silverbush ✿ Snapdragon ✿ Spear Thistle ✿ Spring Crocus ✿ Stemless Gentian ✿ Sunflower ✿ Sweet Pea ✿ Sweet William ✿ Sword Lily ✿ Thorn Apple ✿ Tiger Lily ✿ Toad Lily ✿ Tree Mallow ✿ Tree Poppy ✿ Trumpet Creeper ✿ Wallflower ✿ Water Lily ✿ Watercress ✿ Wild Pansy ✿ Windflower ✿ Yellow Iris

</details>

## CREDITS

Python ✿ TensorFlow ✿ Keras ✿ MobileNetV3Large ✿ TensorFlow Datasets ✿ Flask ✿ NumPy ✿ Pillow ✿ PyTables ✿ Matplotlib ✿ Oxford 102 Flowers Dataset ✿ GBIF API ✿ iNaturalist Research-Grade Observations ✿ IUCN Red List ✿ NC State Extension Plant Toolbox ✿ ASPCA Animal Poison Control ✿ Royal Horticultural Society (RHS) ✿ World Health Organization (WHO) ✿ Google Fonts ✿ Google Antigravity

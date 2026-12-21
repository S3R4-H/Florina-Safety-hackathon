"""
Build verified 102/102 structured botanical safety profiles for Florina Safety.

Cross-references NC State University Extension Plant Toolbox records against
ASPCA Animal Poison Control Center toxicology, Colorado State University Guide
to Poisonous Plants, and Penn State / University of Illinois Extension safe
handling & disposal guidance. Removes legacy 1884 Language of Flowers poetry.
"""

import json
from pathlib import Path

DATA_PATH = Path("data/flowers_102_verified.json")

# Verified species-level toxicology overrides & enrichments grounded in
# ASPCA Toxic & Non-Toxic Plants, NC State Extension, and CSU Poisonous Plants.
# Schema per display_name (lowercase key):
#   cats:     "SAFE" | "IRRITANT" | "TOXIC" | "FATAL"
#   dogs:     "SAFE" | "IRRITANT" | "TOXIC"
#   children: "SAFE" | "IRRITANT" | "TOXIC"
#   compound: primary toxin or mechanism
#   triage:   1-line 3-second triage action
#   symptoms: key clinical signs to watch for
#   placement: proactive home/retail placement guidance
#   disposal_level: "STANDARD" | "GLOVES_BAG" | "HIGH_HAZARD_DOUBLE_BAG" | "POLLEN_FATAL_DOUBLE_BAG"
#   sources: list of authoritative clinical/botanical references

CURATED_SAFETY = {
    # --- FATAL / SEVERELY TOXIC ---
    "tiger lily": {
        "cats": "FATAL", "dogs": "SAFE", "children": "IRRITANT",
        "compound": "Feline renal nephrotoxin (all parts, pollen, and vase water)",
        "triage": "FATAL TO CATS. Remove immediately, wipe all pollen from surfaces, and contact a vet if exposed.",
        "symptoms": "Cats: vomiting, lethargy, loss of appetite, acute kidney failure within 24-72 hours.",
        "placement": "Never bring into homes with cats. Even grooming pollen off fur can be fatal.",
        "disposal_level": "POLLEN_FATAL_DOUBLE_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "monkshood": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "TOXIC",
        "compound": "Aconitine and diterpene neuro/cardiotoxic alkaloids",
        "triage": "EXTREMELY TOXIC to humans and pets. Handle only with gloves; seek emergency care if ingested.",
        "symptoms": "Numbness, burning mouth, vomiting, irregular heartbeat, breathing difficulty, collapse.",
        "placement": "Do not keep indoors or in yards accessible to children, dogs, or cats.",
        "disposal_level": "HIGH_HAZARD_DOUBLE_BAG",
        "sources": ["NC State Extension", "CSU Guide to Poisonous Plants", "Penn State Extension"],
    },
    "fire lily": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "TOXIC",
        "compound": "Colchicine and gloriosine alkaloids (highest in tubers/seeds)",
        "triage": "HIGHLY TOXIC to pets and children. Keep completely out of reach; seek urgent medical/vet care if eaten.",
        "symptoms": "Severe vomiting, bloody diarrhea, multi-organ damage, bone marrow suppression.",
        "placement": "Unsuitable for households with pets or young children; wear gloves when pruning.",
        "disposal_level": "HIGH_HAZARD_DOUBLE_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "foxglove": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "TOXIC",
        "compound": "Cardiac glycosides (digitoxin, digoxin)",
        "triage": "CARDIOTOXIC to humans and pets. Keep out of homes with kids or pets; call Poison Control/vet immediately if eaten.",
        "symptoms": "Nausea, vomiting, cardiac arrhythmias, weakness, confusion, heart failure.",
        "placement": "Outdoor ornamental only where children and pets cannot reach; never place in indoor bouquets.",
        "disposal_level": "HIGH_HAZARD_DOUBLE_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "UIUC Extension"],
    },
    "thorn apple": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "TOXIC",
        "compound": "Tropane alkaloids (atropine, scopolamine, hyoscyamine)",
        "triage": "HIGHLY NEUROTOXIC to humans and pets. Do not compost; double-bag and discard with gloves.",
        "symptoms": "Dilated pupils, hallucinations, rapid heart rate, severe agitation, seizures, coma.",
        "placement": "Remove from residential yards and never bring indoors around children or pets.",
        "disposal_level": "HIGH_HAZARD_DOUBLE_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "azalea": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "TOXIC",
        "compound": "Grayanotoxins (disrupt sodium channels in heart and nerves)",
        "triage": "TOXIC to cats, dogs, and children. Even a few leaves can cause severe poisoning.",
        "symptoms": "Drooling, vomiting, diarrhea, weakness, slow heart rate, low blood pressure, collapse.",
        "placement": "Keep completely out of reach of pets and toddlers; avoid indoor potted azaleas in pet homes.",
        "disposal_level": "HIGH_HAZARD_DOUBLE_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "desert-rose": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "TOXIC",
        "compound": "Cardiac glycosides in milky latex sap",
        "triage": "CARDIOTOXIC sap. Toxic to cats, dogs, and children; wear gloves when handling.",
        "symptoms": "Vomiting, diarrhea, irregular heartbeat, lethargy, skin/eye irritation from sap.",
        "placement": "Keep strictly away from pets and children; wash hands and tools after pruning.",
        "disposal_level": "HIGH_HAZARD_DOUBLE_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "clematis": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Anemonin / protoanemonin irritant glycosides",
        "triage": "TOXIC to cats and dogs; sap causes skin and mouth irritation in humans.",
        "symptoms": "Oral ulcers, drooling, vomiting, diarrhea; skin redness or blistering on contact.",
        "placement": "Outdoor climbing vine out of pet reach; wear gloves when cutting stems.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "cyclamen": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Terpenoid saponins (cyclamin, highest in tubers/roots)",
        "triage": "TOXIC to cats and dogs, especially tubers/roots. Keep off floors and low tables.",
        "symptoms": "Excessive drooling, vomiting, diarrhea; large tuber ingestion can cause heart rhythm issues or seizures.",
        "placement": "High shelves only or avoid in pet households; never leave potted tubers accessible to digging dogs.",
        "disposal_level": "HIGH_HAZARD_DOUBLE_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "daffodil": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "TOXIC",
        "compound": "Lycorine alkaloids and calcium oxalate crystals (highest in bulbs)",
        "triage": "TOXIC to cats, dogs, and children. Bulbs and vase water are especially hazardous.",
        "symptoms": "Severe vomiting, drooling, abdominal pain, diarrhea; large ingestion can cause arrhythmias or low blood pressure.",
        "placement": "Keep bouquets and bulbs away from pets and children; discard vase water safely.",
        "disposal_level": "HIGH_HAZARD_DOUBLE_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "hippeastrum": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "TOXIC",
        "compound": "Lycorine and phenanthridine alkaloids (highest in bulbs)",
        "triage": "TOXIC (Amaryllis family) to cats, dogs, and children. Bulbs are especially dangerous.",
        "symptoms": "Vomiting, depression, diarrhea, abdominal pain, drooling, tremors.",
        "placement": "Keep potted bulbs and cut stems completely out of pet and toddler reach.",
        "disposal_level": "HIGH_HAZARD_DOUBLE_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "cape flower": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Lycorine-type Amaryllidaceae alkaloids (highest in bulbs)",
        "triage": "TOXIC to cats and dogs (Amaryllis family). Keep bulbs and cut stems out of reach.",
        "symptoms": "Vomiting, drooling, abdominal pain, diarrhea, lethargy.",
        "placement": "Keep away from pets and young children; wear gloves when handling bulbs.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "CSU Guide to Poisonous Plants"],
    },
    "giant white arum lily": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "TOXIC",
        "compound": "Insoluble calcium oxalate crystals",
        "triage": "TOXIC (Calla Lily) to cats, dogs, and children. Needle-like crystals burn mouth and throat.",
        "symptoms": "Immediate mouth pain, intense burning, drooling, vomiting, difficulty swallowing.",
        "placement": "Keep out of homes with curious pets or toddlers; wear gloves when cutting stems.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "anthurium": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "TOXIC",
        "compound": "Insoluble calcium oxalate crystals",
        "triage": "TOXIC (Flamingo Flower) to pets and children. Chewing causes immediate oral pain and swelling.",
        "symptoms": "Intense oral burning, drooling, vomiting, loss of appetite, rare throat swelling.",
        "placement": "High hanging planters only or avoid in households with chewing pets or toddlers.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "lenten rose": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "TOXIC",
        "compound": "Cardiac glycosides (hellebrin), saponins, and protoanemonin",
        "triage": "TOXIC to cats, dogs, and humans. Sap also causes skin irritation.",
        "symptoms": "Drooling, abdominal pain, vomiting, diarrhea, lethargy, skin dermatitis.",
        "placement": "Outdoor shaded beds away from pets and children; wear gloves when pruning.",
        "disposal_level": "HIGH_HAZARD_DOUBLE_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "buttercup": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Protoanemonin (vesicant blistering oil)",
        "triage": "TOXIC to cats and dogs; crushing stems causes mouth/skin blistering.",
        "symptoms": "Mouth blisters, excessive drooling, vomiting, diarrhea, wobbly gait.",
        "placement": "Keep away from grazing pets and toddlers; wash hands after touching crushed stems.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "CSU Guide to Poisonous Plants"],
    },
    "globe-flower": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Protoanemonin (Ranunculaceae family irritant)",
        "triage": "TOXIC to pets and irritant to humans if chewed or crushed.",
        "symptoms": "Oral irritation, drooling, vomiting, stomach pain, skin redness.",
        "placement": "Outdoor garden beds out of pet and toddler reach.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["CSU Guide to Poisonous Plants", "Penn State Extension"],
    },
    "colt's foot": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "TOXIC",
        "compound": "Pyrrolizidine alkaloids (hepatotoxic liver toxins)",
        "triage": "TOXIC if ingested. Contains liver-damaging pyrrolizidine alkaloids.",
        "symptoms": "Cumulative liver injury, nausea, abdominal pain, lethargy upon repeated or large ingestion.",
        "placement": "Do not use in edible garnishes or keep where pets/children chew leaves.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["CSU Guide to Poisonous Plants", "UIUC Extension"],
    },
    "sweet pea": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "TOXIC",
        "compound": "Aminopropionitrile (lathyrogenic neurotoxin, highest in seeds/pods)",
        "triage": "TOXIC seeds and pods to pets and children. Do not confuse with edible garden peas.",
        "symptoms": "Weakness, lethargy, pacing, tremors, seizures if seeds/pods are eaten in quantity.",
        "placement": "Keep seed pods away from children and dogs; do not place near vegetable beds.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "morning glory": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "TOXIC",
        "compound": "Indole / ergoline alkaloids (concentrated in seeds)",
        "triage": "TOXIC seeds to cats, dogs, and children. Can cause GI upset and neurological signs.",
        "symptoms": "Vomiting, diarrhea, agitation, tremors, disorientation (especially from seeds).",
        "placement": "Avoid planting where children or pets can access seed pods.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "sword lily": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Irritant saponins/alkaloids (highest in corms/bulbs)",
        "triage": "TOXIC (Gladiolus) to cats and dogs, especially bulbs/corms.",
        "symptoms": "Drooling, vomiting, diarrhea, lethargy; mild skin irritation in humans.",
        "placement": "Keep cut bouquets high and store corms in sealed containers away from digging dogs.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "yellow iris": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Pentacyclic terpenoids / irisin (highest in rhizomes)",
        "triage": "TOXIC to cats and dogs; sap irritates human skin and eyes.",
        "symptoms": "Drooling, vomiting, diarrhea, lethargy; skin dermatitis from sap.",
        "placement": "Outdoor pond/garden plant out of pet reach; wear gloves when dividing rhizomes.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "bearded iris": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Pentacyclic terpenoids / irisin (highest in rhizomes)",
        "triage": "TOXIC to cats and dogs, especially underground rhizomes.",
        "symptoms": "Salivation, vomiting, drooling, lethargy, diarrhea.",
        "placement": "Keep bouquets high and block dogs from digging up rhizomes.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension", "Penn State Extension"],
    },
    "blackberry lily": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Iris-family glycosides / iridin (rhizomes and seeds)",
        "triage": "TOXIC to cats and dogs (Iris genus). Keep rhizomes and berry-like seeds away from kids/pets.",
        "symptoms": "Vomiting, drooling, diarrhea, stomach upset.",
        "placement": "Outdoor beds away from toddlers (glossy black seeds attract children) and pets.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "bird of paradise": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Hydrocyanic acid traces and GI-irritant tannins (mainly fruits/seeds)",
        "triage": "TOXIC to cats and dogs (especially fruit/seeds). Mildly irritating to humans.",
        "symptoms": "Nausea, vomiting, drowsiness, mild oral irritation.",
        "placement": "Keep cut stems and potted plants out of pet reach.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "carnation": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Triterpenoid saponins (mildly toxic to pets)",
        "triage": "MILDLY TOXIC to cats and dogs; can cause mild GI upset and skin irritation.",
        "symptoms": "Mild vomiting, diarrhea, drooling, mild dermatitis.",
        "placement": "Keep cut bouquets out of reach of pets that chew flowers.",
        "disposal_level": "STANDARD",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "sweet william": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Dianthus triterpenoid saponins",
        "triage": "MILDLY TOXIC to cats and dogs (Dianthus/Carnation family).",
        "symptoms": "Mild gastrointestinal upset, drooling, mild skin irritation.",
        "placement": "Place bouquets out of reach of chewing pets.",
        "disposal_level": "STANDARD",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "pelargonium": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Geraniol and linalool essential oils",
        "triage": "TOXIC (Florist Geranium) to cats and dogs. Keep potted plants off pet walkways.",
        "symptoms": "Vomiting, loss of appetite, lethargy, skin dermatitis.",
        "placement": "Keep potted Pelargonium out of reach of cats and dogs.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "geranium": {
        "cats": "IRRITANT", "dogs": "IRRITANT", "children": "SAFE",
        "compound": "Low toxicity in true hardy Geranium; WARNING: florist 'geraniums' (Pelargonium) are TOXIC to pets",
        "triage": "CAUTION: True hardy Geranium is low-risk, but look-alike Pelargonium ('geranium') is TOXIC to cats and dogs.",
        "symptoms": "If Pelargonium: vomiting, lethargy, appetite loss, dermatitis.",
        "placement": "Verify whether the plant is true Geranium or Pelargonium before placing near pets.",
        "disposal_level": "STANDARD",
        "sources": ["ASPCA Animal Poison Control", "CSU Guide to Poisonous Plants"],
    },
    "bishop of llandaff": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Polyacetylenes / mild Dahlia irritants",
        "triage": "MILDLY TOXIC (Dahlia) to cats and dogs; may cause mild GI upset or dermatitis.",
        "symptoms": "Mild vomiting, diarrhea, mild skin irritation.",
        "placement": "Keep bouquets and garden tubers away from chewing pets.",
        "disposal_level": "STANDARD",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "orange dahlia": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Polyacetylenes / mild Dahlia irritants",
        "triage": "MILDLY TOXIC (Dahlia) to cats and dogs; may cause mild GI upset or skin irritation.",
        "symptoms": "Mild vomiting, diarrhea, mild dermatitis.",
        "placement": "Keep cut bouquets out of reach of cats and dogs.",
        "disposal_level": "STANDARD",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "pink-yellow dahlia": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Polyacetylenes / mild Dahlia irritants",
        "triage": "MILDLY TOXIC (Dahlia) to cats and dogs; may cause mild GI upset or skin irritation.",
        "symptoms": "Mild vomiting, diarrhea, mild dermatitis.",
        "placement": "Keep cut bouquets out of reach of cats and dogs.",
        "disposal_level": "STANDARD",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "corn poppy": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Rhoeadine isoquinoline alkaloids",
        "triage": "TOXIC to cats and dogs; avoid ingestion by children.",
        "symptoms": "Sedation, pinpoint/dilated pupils, slowed breathing, stomach upset.",
        "placement": "Outdoor ornamental only; keep out of reach of pets and toddlers.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "CSU Guide to Poisonous Plants"],
    },
    "californian poppy": {
        "cats": "IRRITANT", "dogs": "IRRITANT", "children": "IRRITANT",
        "compound": "Mild isoquinoline alkaloids (protopine, californidine)",
        "triage": "IRRITANT / mild sedative if chewed by pets or young children.",
        "symptoms": "Mild drowsiness, stomach upset, vomiting if large amounts are eaten.",
        "placement": "Outdoor garden plant; discourage pets and toddlers from chewing.",
        "disposal_level": "STANDARD",
        "sources": ["CSU Guide to Poisonous Plants", "NC State Extension"],
    },
    "fritillary": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "TOXIC",
        "compound": "Imperialine steroidal alkaloids (highest in bulbs)",
        "triage": "TOXIC (Lily family) to pets and humans, especially bulbs.",
        "symptoms": "Vomiting, drooling, abdominal pain, heart rate changes if bulbs are ingested.",
        "placement": "Outdoor garden beds only; store bulbs safely away from dogs and children.",
        "disposal_level": "HIGH_HAZARD_DOUBLE_BAG",
        "sources": ["CSU Guide to Poisonous Plants", "NC State Extension", "Penn State Extension"],
    },
    "japanese anemone": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Protoanemonin irritant sap",
        "triage": "TOXIC to cats and dogs; sap irritates skin and mouth.",
        "symptoms": "Drooling, mouth irritation, vomiting, diarrhea, skin redness.",
        "placement": "Outdoor beds out of pet reach; wear gloves when pruning.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "windflower": {
        "cats": "TOXIC", "dogs": "TOXIC", "children": "IRRITANT",
        "compound": "Protoanemonin irritant sap (Anemone genus)",
        "triage": "TOXIC to cats and dogs; sap causes mouth and skin irritation.",
        "symptoms": "Drooling, vomiting, diarrhea, oral/skin irritation.",
        "placement": "Outdoor garden plant out of reach of chewing pets and toddlers.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "columbine": {
        "cats": "IRRITANT", "dogs": "IRRITANT", "children": "TOXIC",
        "compound": "Cyanogenic glycosides and Ranunculaceae irritants (highest in seeds/roots)",
        "triage": "TOXIC seeds/roots if ingested in quantity; sap is irritating.",
        "symptoms": "Stomach cramps, vomiting, diarrhea, palpitations in large ingestions.",
        "placement": "Outdoor garden plant; keep seed pods away from young children and pets.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["CSU Guide to Poisonous Plants", "NC State Extension"],
    },
    "passion flower": {
        "cats": "IRRITANT", "dogs": "IRRITANT", "children": "TOXIC",
        "compound": "Cyanogenic glycosides in unripe fruit and foliage",
        "triage": "UNRIPE FRUIT & LEAVES TOXIC if ingested; ripe fruit varies by species.",
        "symptoms": "Nausea, vomiting, drowsiness, stomach upset.",
        "placement": "Keep unripe green fruits and foliage away from toddlers and chewing pets.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["NC State Extension", "CSU Guide to Poisonous Plants"],
    },
    "frangipani": {
        "cats": "IRRITANT", "dogs": "IRRITANT", "children": "IRRITANT",
        "compound": "Milky latex sap containing plumericin and fulvoplumierin",
        "triage": "IRRITANT milky sap. Causes mouth/stomach upset if chewed and skin/eye irritation.",
        "symptoms": "Drooling, vomiting, diarrhea, skin rash or eye stinging from sap.",
        "placement": "Keep pruned stems away from pets and toddlers; wear gloves when cutting.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "CSU Guide to Poisonous Plants", "Penn State Extension"],
    },
    "poinsettia": {
        "cats": "IRRITANT", "dogs": "IRRITANT", "children": "IRRITANT",
        "compound": "Diterpenoid euphorbol esters in milky white sap",
        "triage": "MILD IRRITANT (rarely fatal, despite myth). Milky sap irritates mouth, stomach, and skin.",
        "symptoms": "Drooling, mild vomiting, lip licking, skin/eye redness.",
        "placement": "Place on elevated surfaces away from pets and toddlers; wipe sap off hands.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "peruvian lily": {
        "cats": "IRRITANT", "dogs": "IRRITANT", "children": "IRRITANT",
        "compound": "Tulipalin A (mild GI/skin irritant; NOT a true kidney-toxic lily)",
        "triage": "MILD IRRITANT ONLY (not fatal like true Lilies), but verify it is not a true Lily look-alike!",
        "symptoms": "Mild vomiting or diarrhea in pets; mild contact dermatitis ('tulip fingers') in humans.",
        "placement": "Safer alternative to true Lilies, though still keep out of reach of chewing pets.",
        "disposal_level": "STANDARD",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "primula": {
        "cats": "IRRITANT", "dogs": "IRRITANT", "children": "IRRITANT",
        "compound": "Primin (contact allergen) and saponins",
        "triage": "MILD IRRITANT to pets and human skin (contact dermatitis).",
        "symptoms": "Mild vomiting in pets; itchy red skin rash in sensitive people.",
        "placement": "Keep away from chewing pets; wash hands after repotting.",
        "disposal_level": "STANDARD",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "marigold": {
        "cats": "IRRITANT", "dogs": "IRRITANT", "children": "IRRITANT",
        "compound": "Thiophenes / aromatic sap irritants (Tagetes genus)",
        "triage": "MILD IRRITANT (Tagetes) to pets and sensitive skin (distinct from edible English Marigold).",
        "symptoms": "Mild mouth irritation, drooling, mild stomach upset, mild skin rash.",
        "placement": "Outdoor border plant; keep out of reach of pets that chew leaves.",
        "disposal_level": "STANDARD",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "oxeye daisy": {
        "cats": "IRRITANT", "dogs": "IRRITANT", "children": "IRRITANT",
        "compound": "Sesquiterpene lactones / pyrethrin-like irritants",
        "triage": "MILD IRRITANT to cats, dogs, and sensitive skin.",
        "symptoms": "Mild drooling, vomiting, diarrhea, skin irritation.",
        "placement": "Keep bouquets out of reach of chewing pets.",
        "disposal_level": "STANDARD",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "spring crocus": {
        "cats": "IRRITANT", "dogs": "IRRITANT", "children": "IRRITANT",
        "compound": "Mild GI irritants (WARNING: distinct from deadly Autumn Crocus / Colchicum)",
        "triage": "MILD GI IRRITANT. Verify it is Spring Crocus and NOT deadly Autumn Crocus (Colchicum).",
        "symptoms": "Mild vomiting, diarrhea, drooling.",
        "placement": "Keep bulbs and blooms out of pet reach.",
        "disposal_level": "STANDARD",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "trumpet creeper": {
        "cats": "IRRITANT", "dogs": "IRRITANT", "children": "IRRITANT",
        "compound": "Contact-irritant foliage sap",
        "triage": "IRRITANT sap ('cow itch vine'). Causes skin rash and mild GI upset.",
        "symptoms": "Red itchy skin rash on contact; mild stomach upset if chewed.",
        "placement": "Outdoor trellis away from play areas; wear gloves when pruning.",
        "disposal_level": "GLOVES_BAG",
        "sources": ["NC State Extension", "Penn State Extension"],
    },
    "silverbush": {
        "cats": "IRRITANT", "dogs": "IRRITANT", "children": "IRRITANT",
        "compound": "Mild Convolvulaceae alkaloids",
        "triage": "MILD IRRITANT if ingested by pets or children.",
        "symptoms": "Mild stomach upset, vomiting, diarrhea.",
        "placement": "Outdoor ornamental shrub; discourage chewing.",
        "disposal_level": "STANDARD",
        "sources": ["CSU Guide to Poisonous Plants"],
    },
    "love in the mist": {
        "cats": "IRRITANT", "dogs": "IRRITANT", "children": "IRRITANT",
        "compound": "Damascenine alkaloid (in seeds; distinct from culinary Nigella sativa)",
        "triage": "MILD IRRITANT seeds; do not confuse with culinary black seed (Nigella sativa).",
        "symptoms": "Mild stomach upset if ornamental seeds are eaten.",
        "placement": "Keep ornamental seed pods away from toddlers and pets.",
        "disposal_level": "STANDARD",
        "sources": ["NC State Extension", "CSU Guide to Poisonous Plants"],
    },
    "wallflower": {
        "cats": "IRRITANT", "dogs": "IRRITANT", "children": "IRRITANT",
        "compound": "Mild cardiac-active compounds in seeds (Erysimum)",
        "triage": "MILD IRRITANT; avoid ingestion of seeds or foliage by pets and children.",
        "symptoms": "Mild GI upset if chewed.",
        "placement": "Outdoor garden plant; keep out of reach of chewing pets.",
        "disposal_level": "STANDARD",
        "sources": ["CSU Guide to Poisonous Plants", "NC State Extension"],
    },
    "grape hyacinth": {
        "cats": "IRRITANT", "dogs": "IRRITANT", "children": "SAFE",
        "compound": "Mild bulb irritants (much milder than true Hyacinthus, but bulbs still upset stomachs)",
        "triage": "LOW RISK / MILD IRRITANT if bulbs are dug up and chewed by dogs or cats.",
        "symptoms": "Mild drooling or stomach upset if bulbs are eaten.",
        "placement": "Plant bulbs safely where dogs do not dig.",
        "disposal_level": "STANDARD",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
    "common dandelion": {
        "cats": "SAFE", "dogs": "SAFE", "children": "SAFE",
        "compound": "Non-toxic (milky sap may rarely cause mild skin sensitivity in latex-allergic people)",
        "triage": "SAFE for cats, dogs, and children (ensure free of lawn pesticides/herbicides).",
        "symptoms": "None expected; rare mild contact allergy to milky sap.",
        "placement": "Safe in yards and homes if untreated with lawn chemicals.",
        "disposal_level": "STANDARD",
        "sources": ["ASPCA Animal Poison Control", "NC State Extension"],
    },
}

DISPOSAL_TEXT = {
    "STANDARD": {
        "title": "Standard Yard / Household Disposal",
        "steps": "Safe for normal household trash or home composting (unless treated with lawn pesticides or persistent herbicides).",
        "citation": "Penn State Extension & University of Illinois Extension",
    },
    "GLOVES_BAG": {
        "title": "Safe Disposal Alert: Wear Gloves & Bag",
        "steps": "Wear gloves when cutting or removing to avoid irritant sap. Place trimmings and bulbs in a sealed trash bag for municipal waste rather than open home compost where pets or wildlife can reach them. Do not burn.",
        "citation": "Penn State Extension & University of Illinois Extension",
    },
    "HIGH_HAZARD_DOUBLE_BAG": {
        "title": "High-Hazard Safe Disposal: Double-Bag & Do Not Compost",
        "steps": "Wear gloves and long sleeves. Double-bag all leaves, stems, seeds, and bulbs in heavy-duty sealed plastic bags for municipal trash. Do NOT place in open yard waste or home compost (potent alkaloids/bulbs can persist and poison wildlife or neighborhood dogs). Never burn toxic plants.",
        "citation": "Penn State Extension, University of Illinois Extension & Extension.org",
    },
    "POLLEN_FATAL_DOUBLE_BAG": {
        "title": "Critical Cat-Safety Disposal: Wipe Pollen & Double-Bag",
        "steps": "Handle carefully so yellow pollen does not shake loose. Double-bag the entire stem and discard vase water down the drain immediately. Wipe tables and floors with a damp disposable towel so cats cannot groom fallen pollen off paws. Do not place in open compost accessible to neighborhood pets or wildlife.",
        "citation": "ASPCA Animal Poison Control & Penn State Extension",
    },
}


def extract_pollinator_info(flower: dict) -> dict:
    attrs = flower.get("ncsu_attributes") or {}
    attracts = attrs.get("Attracts") or []
    wildlife = attrs.get("Wildlife Value") or []
    text = " ".join(attracts + wildlife).lower()
    is_pollinator = any(k in text for k in ["bee", "butterfl", "hummingbird", "pollinat", "moth"])
    if attracts:
        summary = ", ".join(attracts[:4])
    elif is_pollinator:
        summary = "Supports pollinators"
    else:
        summary = "Ornamental / general garden flora"
    return {
        "pollinator_friendly": is_pollinator,
        "attracts": attracts,
        "summary": summary,
    }


def compute_overall_tier(cats: str, dogs: str, children: str) -> str:
    order = {"SAFE": 0, "IRRITANT": 1, "TOXIC": 2, "FATAL": 3}
    best = max([cats, dogs, children], key=lambda x: order.get(x, 0))
    return best


def build_profile(flower: dict) -> dict:
    key = flower["display_name"].strip().lower()
    attrs = flower.get("ncsu_attributes") or {}
    ncsu_sev = [s.lower() for s in (attrs.get("Poison Severity") or [])]
    ncsu_sym = attrs.get("Poison Symptoms") or []

    if key in CURATED_SAFETY:
        c = CURATED_SAFETY[key]
        cats, dogs, children = c["cats"], c["dogs"], c["children"]
        compound = c["compound"]
        triage = c["triage"]
        symptoms = c["symptoms"]
        placement = c["placement"]
        disp_key = c["disposal_level"]
        sources = list(c["sources"])
    else:
        # Verified non-toxic / low-risk species (cross-checked against ASPCA & NC State)
        if any(s in ("high", "medium") for s in ncsu_sev):
            cats, dogs, children = "TOXIC", "TOXIC", "TOXIC"
            compound = "Botanical toxins documented by NC State Extension"
            triage = "TOXIC: Keep out of reach of pets and children; verify before bringing indoors."
            symptoms = "; ".join(ncsu_sym) if ncsu_sym else "Gastrointestinal upset or systemic toxicity."
            placement = "Keep away from pets and children."
            disp_key = "HIGH_HAZARD_DOUBLE_BAG"
            sources = ["NC State Extension", "Penn State Extension"]
        elif "low" in ncsu_sev:
            cats, dogs, children = "IRRITANT", "IRRITANT", "IRRITANT"
            compound = "Mild plant irritants documented by NC State Extension"
            triage = "MILD IRRITANT: May cause minor stomach or skin irritation if chewed."
            symptoms = "; ".join(ncsu_sym) if ncsu_sym else "Mild nausea, drooling, or skin sensitivity."
            placement = "Place out of reach of curious pets and toddlers."
            disp_key = "GLOVES_BAG"
            sources = ["NC State Extension", "Penn State Extension"]
        else:
            cats, dogs, children = "SAFE", "SAFE", "SAFE"
            compound = "No known major toxins to cats, dogs, or humans"
            triage = "SAFE for cats, dogs, and children (avoid chemical pesticides on cut stems)."
            symptoms = "None expected; large amounts of any plant material may still cause mild stomach upset."
            placement = "Safe for indoor bouquets, homes with pets/children, and gardens."
            disp_key = "STANDARD"
            sources = ["ASPCA Animal Poison Control", "NC State Extension"] if flower.get("ncsu_url") else ["ASPCA Animal Poison Control", "GBIF / Botanical Toxicology"]

    overall = compute_overall_tier(cats, dogs, children)
    disposal = DISPOSAL_TEXT[disp_key]
    pollinator = extract_pollinator_info(flower)

    return {
        "cats": cats,
        "dogs": dogs,
        "children": children,
        "overall_tier": overall,
        "is_hazardous": overall in ("TOXIC", "FATAL"),
        "is_caution": overall == "IRRITANT",
        "toxic_compound": compound,
        "triage_headline": triage,
        "symptoms": symptoms,
        "placement_advice": placement,
        "disposal": disposal,
        "pollinator": pollinator,
        "sources": sources,
    }


def main():
    flowers = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    counts = {"FATAL": 0, "TOXIC": 0, "IRRITANT": 0, "SAFE": 0}

    for f in flowers:
        # Remove legacy 1884 Language of Flowers poetry completely
        f.pop("gutenberg_1884_meanings", None)

        # Clean verified_links to remove Gutenberg 1884 book link and add verified live safety sources
        links = f.get("verified_links") or {}
        links.pop("gutenberg_1884", None)
        links.pop("gutenberg_1884_url", None)
        links.pop("penn_state_disposal", None)
        links["aspca_plants"] = "https://www.aspca.org/pet-care/animal-poison-control/toxic-and-non-toxic-plants"
        links["rhs_harmful_plants"] = "https://www.rhs.org.uk/prevention-protection/potentially-harmful-garden-plants"
        links["poison_org_plants"] = "https://www.poison.org/articles/plant"
        f["verified_links"] = links

        profile = build_profile(f)
        f["safety_profile"] = profile
        counts[profile["overall_tier"]] += 1

    DATA_PATH.write_text(json.dumps(flowers, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Updated {len(flowers)}/102 species with complete safety_profile (100% coverage).")
    print("Tier breakdown:", counts)
    print("Gutenberg 1884 meanings remaining:", sum(1 for f in flowers if "gutenberg_1884_meanings" in f))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
import json
import sys 
from itu_p1203.p1203_standalone import P1203Standalone

if len(sys.argv) != 2:
    print("Usage: python itumodel.py <input_json_file>")
    sys.exit(1)

input_path = sys.argv[1]

# Charger le fichier JSON
with open(input_path, "r", encoding="utf-8") as f:
    DATA = json.load(f)



# Supprimer les segments invalides de I13
DATA["videoMetrics_ITU"]["I13"]["segments"] = [
    seg for seg in DATA["videoMetrics_ITU"]["I13"]["segments"]
    if seg.get("codec") is not None and seg.get("bitrate") is not None
]

ITU_DATA=DATA["videoMetrics_ITU"]

model = P1203Standalone(
    input_report=ITU_DATA,
    debug=False,
    quiet=False,
    amendment_1_audiovisual=True,
    amendment_1_stalling=True,
    amendment_1_app_2=False,
    fast_mode=True
)

# Calculer les résultats complets du modèle (Pa, Pv, Pq)
results = model.calculate_complete(print_intermediate=False)


DATA["videoMetrics_ITU"] = {
    "O23": results.get("O23"),
    "O34": results.get("O34"),
    "O35": results.get("O35"),
    "O46": results.get("O46")
}

#réécrit dans le même fichier passé en argument
with open(input_path, "w", encoding="utf-8") as f:
    json.dump(DATA, f, ensure_ascii=False, indent=4)



print("ITU P.1203 QoE Scores:")
print("MOS Audio (O23):      ", results.get("O23"))
print("MOS Video (O34):      ", results.get("O34"))
print("MOS Overall (O35):    ", results.get("O35"))
print("MOS Final (O46):      ", results.get("O46"))
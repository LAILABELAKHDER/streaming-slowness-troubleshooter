from pymongo import MongoClient
import json
import os

# Connexion MongoDB
client = MongoClient("mongodb://localhost:27017")
collection = client["video_db"]["video_metrics"]

# Dossier de sortie
output_dir = "video_metrics_export"
os.makedirs(output_dir, exist_ok=True)

# Export de chaque document dans un fichier JSON
for i, doc in enumerate(collection.find(), start=1):
    doc["_id"] = str(doc["_id"])  # rendre _id JSON-serializable
    filename = os.path.join(output_dir, f"doc_{i:04}.json")
    with open(filename, "w") as f:
        json.dump(doc, f, indent=2)

print("✅ Export terminé.")

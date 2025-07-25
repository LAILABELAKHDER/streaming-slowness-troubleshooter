#!/bin/bash

INPUT_FILE='/home/laila-belakhdar/wemon-video/scenarios_retry.txt'
NETWORK_SCRIPT='/home/laila-belakhdar/wemon-video/network2.py'
ITU_SCRIPT='/home/laila-belakhdar/wemon-video/itumodel.py'
DOWNLOAD_DIR='/home/laila-belakhdar/Downloads'
FLAG_FILE='/tmp/mininet_done.flag'
API_URL='http://localhost:8000/metrics/'


if [[ ! -f $INPUT_FILE ]]; then
    echo " ERROR: Scenario file not found at $INPUT_FILE"
    exit 1
fi

while true; do
    LINE=$(grep -n "TODO$" "$INPUT_FILE" | head -n 1)
    [[ -z "$LINE" ]] && echo "All scenarios processed." && exit 0

    LINE_NUMBER=$(echo "$LINE" | cut -d: -f1)
    LINE_CONTENT=$(echo "$LINE" | cut -d: -f2-)
    SCENARIO_ID=$(echo "$LINE_CONTENT" | awk '{print $1}')
    PARAMS=$(echo "$LINE_CONTENT" | sed 's/ TODO$//')

    echo "[INFO]  Running scenario $SCENARIO_ID with parameters: $PARAMS"

    sudo rm -f "$FLAG_FILE"

    # Lancer le script Python en tâche de fond
    sudo -E python3 "$NETWORK_SCRIPT" $PARAMS &
    MININET_PID=$!
    echo "[INFO] PID lancé : $MININET_PID"

    # Attendre que le flag soit généré
    echo "[INFO]  En attente du flag $FLAG_FILE..."
    while [[ ! -f "$FLAG_FILE" ]]; do
        sleep 1
    done
    echo "[INFO]  Flag détecté !"

    # Tuer proprement le processus Python
    sudo kill "$MININET_PID"
    wait "$MININET_PID"

    # Continuer avec l’étape ITU + API
    echo "[INFO] Collecte des 3 derniers fichiers JSON générés..."

    echo "[INFO] Recherche des fichiers JSON pour le scénario $SCENARIO_ID..."

JSON_FILES=()
for VIDEO_ID in 1 2 3; do
    FILE="$DOWNLOAD_DIR/videoMetrics_scenario_${SCENARIO_ID}_${VIDEO_ID}.json"
    if [[ -f "$FILE" ]]; then
        JSON_FILES+=("$FILE")
    else
        echo " Fichier manquant : $FILE"
    fi
done

if [[ ${#JSON_FILES[@]} -ne 3 ]]; then
    echo " ERREUR : 3 fichiers JSON requis, ${#JSON_FILES[@]} trouvés."
    echo "[INFO]  Scénario $SCENARIO_ID marqué comme timeout."
    sed -i "${LINE_NUMBER}s/TODO/timeout/" "$INPUT_FILE"
    echo "-----------------------------------------------"
    sudo mn -c
    continue
fi


    
    PYENV="/home/laila-belakhdar/wemon-video/mon_env/bin/python"
    echo "[INFO] 🧠 Application du modèle ITU à chaque fichier..."
    for i in {0..2}; do
        JSON="${JSON_FILES[$i]}"
        VIDEO_ID=$((i+1))

        "$PYENV" "$ITU_SCRIPT" "$JSON"
        echo "[INFO]  Envoi vers FastAPI (scenario: $SCENARIO_ID, video: $VIDEO_ID)"
        jq -n \
         --arg sid "$SCENARIO_ID" \
         --arg vid "$VIDEO_ID" \
         --slurpfile raw "$JSON" \
         --slurpfile itu "$JSON" \
         '{
           scenario_id: $sid,
           video_id: $vid,
           videoMetrics: $raw[0].videoMetrics,
           videoMetrics_ITU: $itu[0].videoMetrics_ITU
           }' | curl -X POST "$API_URL" \
             -H "accept: application/json" \
             -H "Content-Type: application/json" \
             -d @-

    done

    sed -i "${LINE_NUMBER}s/TODO/done/" "$INPUT_FILE"
    echo "[INFO]  Scénario $SCENARIO_ID terminé et marqué comme done"
    echo "-----------------------------------------------"

    # Nettoyage pour prochain Scenario
    sudo mn -c
done

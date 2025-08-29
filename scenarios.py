def generate_single_anomaly_scenarios():
    reference = {
        "server_cpu": 1,
        "fading": 1,
        "delay": "0ms",
        "loss": 0,
        "bw": 65,
        "client_cpu": 1,
        "medium_availability": 100
    }

    # Valeurs zoomées uniquement
    parameter_ranges = {
        "server_cpu": [],
        "fading": [],
        "delay": [f"{i}ms" for i in range(400, 801, 20)],
        "loss": list(range(21, 41)),
        "bw": [0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.70, 0.75, 0.8],
    }

    scenarios = []

    # Ajouter le scénario parfait
    scenarios.append(reference.copy())

    # Générer les scénarios zoomés
    for key, values in parameter_ranges.items():
        for val in values:
            scenario = reference.copy()
            scenario[key] = val
            scenarios.append(scenario)

    return scenarios


if __name__ == "__main__":
    scenarios = generate_single_anomaly_scenarios()

    start_id = 1056
    with open("scenarios_single_zoomed2.txt", "w") as f:
        for i, s in enumerate(scenarios, start=start_id):
            line = f"{i} {s['server_cpu']} {s['fading']} {s['delay']} {s['loss']} {s['bw']} {s['client_cpu']} {s['medium_availability']} TODO"
            f.write(line + "\n")

    print(f"[✔] {len(scenarios)} scénarios générés à partir de l'ID {start_id} dans 'scenarios_single_zoomed2.txt'")

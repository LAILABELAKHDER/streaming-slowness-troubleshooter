def generate_single_anomaly_scenarios():
    reference = {
        "server_cpu": 1,
        "fading": 1,
        "delay": "0ms",
        "loss": 0,
        "bw": 50,
        "client_cpu": 1,
        "medium_availability": 100
    }

    # ✅ Plages ZOOMÉES uniquement dans les zones où O46 chute
    parameter_ranges = {
        "server_cpu": [1, 0.75, 0.8, 0.85, 0.9, 0.95],
        "fading": [1, 2, 4],
        "delay": ["0ms", "11ms", "12ms", "13ms", "14ms", "15ms", "16ms", "17ms", "18ms", "19ms"],
        "loss": [0, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16, 17, 18, 19],
        "bw": [50, 0.6, 0.8, 1.2, 1.4, 1.6, 1.8, 2, 2.2, 2.4, 2.6, 2.8, 3.2, 3.5, 3.8, 4, 4.2, 4.5, 4.8],
        "client_cpu": [1, 0.75, 0.8, 0.85, 0.9, 0.95],
        "medium_availability": [100,70]
    }

    scenarios = []
    # ✅ Ajouter le scénario parfait en premier
    scenarios.append(reference.copy())

    for key, values in parameter_ranges.items():
        for val in values:
            if val != reference[key]:
                scenario = reference.copy()
                scenario[key] = val
                scenarios.append(scenario)

    return scenarios

if __name__ == "__main__":
    scenarios = generate_single_anomaly_scenarios()

    with open("scenarios_single_anomaly_zoomed.txt", "w") as f:
        for i, s in enumerate(scenarios, start=29):  # 👈 scenario_id démarre à 29
            line = f"{i} {s['server_cpu']} {s['fading']} {s['delay']} {s['loss']} {s['bw']} {s['client_cpu']} {s['medium_availability']} TODO"
            f.write(line + "\n")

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

    # Les plages possibles pour chaque paramètre
    parameter_ranges = {
        "server_cpu": [1, 0.7, 0.4, 0.1],
        "fading": [1, 2, 4],
        "delay": ["0ms", "10ms", "50ms", "100ms", "400ms"],
        "loss": [0, 0.1, 0.5, 1, 5, 10, 20],
        "bw":  [100, 50, 20, 10, 5, 3, 1, 0.5],
        "client_cpu": [1, 0.7, 0.4, 0.1],
        "medium_availability": [100, 70, 30, 15]
    }

    scenarios = []
    # Ajouter le scénario parfait en premier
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

    with open("scenarios_single_anomaly.txt", "w") as f:
        for i, s in enumerate(scenarios, start=1):
            line = f"{i} {s['server_cpu']} {s['fading']} {s['delay']} {s['loss']} {s['bw']} {s['client_cpu']} {s['medium_availability']} TODO"
            f.write(line + "\n")

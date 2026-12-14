"""Reproducible computational pilot. Only --capture writes, once."""
import argparse
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encode(data):
    return json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--capture", action="store_true")
    mode.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    protocol = ROOT / "protocol.json"
    spec = json.loads(protocol.read_bytes())
    inputs = {path.name: digest(path) for path in ROOT.glob("ME-*.json")}
    require(inputs == spec.get("inputs_sha256", {}), "exchange fixture mismatch")
    result = {
        "id": spec["id"], "version": spec["version"], "evidence": spec["evidence"],
        "protocol_sha256": digest(protocol), "code_sha256": digest(Path(__file__)),
        "inputs_sha256": inputs, **experiment(),
    }
    output = ROOT / "result.json"
    data = encode(result)
    if args.capture:
        with output.open("x", encoding="utf-8") as file:
            file.write(data)
    else:
        require(output.read_bytes() == data.encode(), "result mismatch")
    print(encode(result["summary"]), end="")


def simulate(design, case, dt):
    path, flow = design
    inlet, scale, contact, restriction, duty = case
    # Two equal channels in a fixed envelope. Series passes the full stream through both.
    branch = flow if path == "series" else flow / 2
    rate = 4180 * branch
    ua = contact * 140 * (branch / 0.04)**0.6
    transfer = rate * (1 - math.exp(-ua / rate))
    pressure = 12000 * restriction * (branch / 0.04)**2 * (2 if path == "series" else 1)
    watts = pressure * (flow / 1000) / 0.55
    temperature = [inlet, inlet]
    peak, spread = inlet, 0
    net = 0
    capacity = 13500

    def rates(temps, heat):
        q1 = transfer * (temps[0] - inlet)
        feed = inlet + (q1 / rate if path == "series" else 0)
        q2 = transfer * (temps[1] - feed)
        return (heat - q1) / capacity, (0.9*heat - q2) / capacity, q1 + q2

    for load in duty:
        source = scale * load
        for _ in range(240 // dt):
            x, y, _ = rates(temperature, source)
            mid = [temperature[0] + x * dt / 2, temperature[1] + y * dt / 2]
            x, y, extracted = rates(mid, source)
            temperature[0] += x * dt
            temperature[1] += y * dt
            net += (1.9 * source - extracted) * dt
            peak = max(peak, *temperature)
            spread = max(spread, abs(temperature[0] - temperature[1]))
    residual = abs(net - capacity * (sum(temperature) - 2*inlet))
    require(residual < 1e-5, "pack first law")
    return {"peak_C": peak, "spread_K": spread, "work_kJ": watts * 960 / 1000,
            "pass": peak <= 45 and spread <= 5, "residual_J": residual}


def experiment():
    duty = (550, 850, 350, 600)
    train = [(28, 1, 1, 1, duty), (31, 1.18, 0.81, 1.1, duty)]
    test = [(t, q, u, r, d) for t in (29, 32) for q in (1.08, 1.25)
            for u, r in ((0.75, 1.3), (0.92, 0.9))
            for d in ((300, 450, 700, 900), (800, 850, 400, 300))]
    grid = [(path, flow) for path in ("series", "parallel")
            for flow in (0.02, 0.03, 0.04, 0.06, 0.08, 0.12)]
    screen = [(design, [simulate(design, case, 1) for case in train]) for design in grid]
    cases, summary = [], {}
    max_gap = 0
    for name, count in (("nominal", 1), ("robust", 2)):
        candidates = [(rows[0]["work_kJ"], design) for design, rows in screen
                      if all(row["pass"] for row in rows[:count])]
        require(bool(candidates), "empty feasible set")
        _, selected = min(candidates)
        results = []
        for case in test:
            fine = simulate(selected, case, 1)
            coarse = simulate(selected, case, 2)
            max_gap = max(max_gap, *(abs(fine[key] - coarse[key]) for key in ("peak_C", "spread_K")))
            require(fine["pass"] == coarse["pass"], "classification unstable")
            cases.append({"arm": name, "case": case, **fine})
            results.append(fine)
        summary[name + "_path"], summary[name + "_kg_s"] = selected
        summary[name + "_failures"] = sum(not r["pass"] for r in results)
        summary[name + "_mean_work_kJ"] = round(sum(r["work_kJ"] for r in results) / len(test), 6)
        summary[name + "_peak_C"] = round(max(r["peak_C"] for r in results), 6)
    require(max_gap < 0.01, "time-step error")
    return {"summary": summary, "cases": cases,
            "checks": {"training": screen, "max_refinement_K": max_gap, "held_out_per_arm": len(test)}}



if __name__ == "__main__":
    main()

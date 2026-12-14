# ME-04 · Cooling geometry versus pump work

**Can a channel layout and fixed pump setting tolerate uncertain heat load?**

Training on a hot, low-contact case increased the selected parallel flow from **0.02 to 0.06 kg/s**. Held-out violations dropped from **16 to 5 of 16**. Mean pump work rose from **0.0288 to 0.7776 kJ** per 960 s event. The hotter test cases still reached 47.78 °C under the robust choice.

## What was measured

Two equal 13.5 kJ/K thermal masses generate heat at a ratio of 1 to 0.9. The inlet temperature is prescribed. Two parallel branches receive half the flow each. In series the second branch receives the first outlet. Each branch has conductance proportional to flow raised to 0.6, a contact multiplier and an effectiveness of 1 − exp(−UA / heat-capacity rate). Pump input uses assumed quadratic pressure loss, 1000 kg/m³ coolant density and 55% pump efficiency.

Both rules screen two layouts and six flows. The nominal rule sees one duty cycle. The robust rule requires the same hardware to also pass a high-heat corner. The 45 °C peak and 5 K spread limits are study choices. Independent combinations of duty, inlet, heating, restriction and contact define the 16 test cases. The case tuple gives inlet °C, heat multiplier, contact factor, hydraulic factor and four successive 240 s heat inputs in W.

The stored-energy balance closes within 10⁻⁵ J. Halving the midpoint step from 2 to 1 s changed the peak or spread by at most 0.000046 K, with all decisions unchanged. These equations omit electrochemical feedback, local hot spots and heat rejection upstream of the inlet. A variable pump policy should be compared at matched feasibility before inferring an energy saving.

## Scope and reproducibility

The [PyBaMM thermal-model documentation](https://docs.pybamm.org/en/v25.8.0/source/examples/notebooks/models/thermal-models.html) provides context for lumped thermal balance. No PyBaMM model or cell dataset was run.
All values are explicit study assumptions or synthetic outputs. Held-out conditions were excluded from selection. They were visible to the author.

[Study protocol](protocol.json) · [Calculation](run.py) · [First result and case records](result.json)

Run `python3.12 -B run.py --verify` in this directory. The standard-library runner recomputes the cases and checks exact JSON bytes, including source, protocol and input hashes. The original runtime was CPython 3.12.14. A different math library can change the last digits. Preserve any discrepancy for investigation. The capture option uses exclusive creation to protect the initial record.

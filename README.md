# WeepingCAN Simulator

Discrete-event, pure-Python simulation of the CAN bus error-confinement mechanism (TEC/REC, Error-Active / Error-Passive / Bus-Off), comparing the classic Bus-off attack (Cho & Shin) with the WeepingCAN stealthy attack, with a rule-based IDS checking the F1/F2 rules.

No `vcan0`, no `python-can`, no physical hardware: the state machine (+8 on error, -1 on success, thresholds 128/255) is modeled directly in software.

## Run everything

```bash
pip install -r requirements.txt
python run_experiments.py   # runs the 4 experiments, writes CSVs to results/
python plot_results.py      # reads the CSVs, writes the 4 PNG figures to results/
```

## Structure

```
weepingcan-simulator/
├── results/                # Generated CSVs and figures
├── src/
│   ├── can_core.py         # ECU state machine, EventLogger
│   ├── victim.py           # Victim ECU (periodic sender, ID 0x123)
│   ├── attacker_basic.py   # Classic Bus-off attack (Cho & Shin)
│   ├── attacker_weeping.py # WeepingCAN stealthy attack
│   └── ids.py              # Rule-based IDS (signatures F1 and F2)
├── plot_results.py         # results/*.csv -> results/fig*.png
├── run_experiments.py      # Orchestrates the 4 experiments -> results/*.csv
└── requirements.txt
```

## Experiments

1. **Baseline (`experiment1_baseline`)**: The victim transmits alone for 5s with no attacker. Its TEC stays at 0 and the IDS raises 0 alerts.
2. **Classic Bus-Off attack (`experiment2_classic_attack`)**: Reproduces the Cho & Shin attack in two phases. Phase 1 triggers 16 consecutive collisions (~8 ms) until both ECUs enter `ERROR_PASSIVE`. In Phase 2, the victim's TEC increases by +7 per cycle while the attacker's decreases by -1, pushing the victim to Bus-Off at **t ~ 1800 ms**. The IDS detects both phases (15 F1 alerts, 18 F2 alerts).
3. **WeepingCAN (`experiment3_weepingcan`)**: Stealthy attack with `cooling_msgs=9`. The victim's TEC climbs by +7 per cycle until Bus-Off at **t = 3600 ms**, while the attacker cools down its own TEC between attacks and triggers **0 IDS alerts**.
4. **Cooling parametric study (`experiment4_cooling_threshold`)**: Scans `cooling_msgs` from 0 to 12 to identify the minimum cooling needed for the attack to succeed.

## A note on Experiment 4

With the Error-Active/Error-Passive flag rule applied, three regimes emerge:

- **`cooling_msgs = 0 or 1`: stalemate.** The attacker drifts into `ERROR_PASSIVE` after only ~16 successful attacks and, with too little cooling to recover, gets stuck there: its flag turns passive, every further attack attempt fails, and the victim's TEC decays back toward 0 instead of climbing. The attack self-neutralizes and neither ECU ever reaches Bus-Off.
- **`cooling_msgs = 2 or 3 or 4`: slow win.** The attacker still oscillates in and out of `ERROR_PASSIVE`, but recovers often enough to keep chipping away at the victim's TEC. The victim eventually reaches Bus-Off, just more slowly as `cooling_msgs` decreases.
- **`cooling_msgs >= 5`: stable fast regime.** The attacker's TEC never drifts high enough to go Error-Passive in practice, and the victim reaches Bus-Off in the same 36 cycles (3600 ms) as the nominal `cooling_msgs = 9` case.

In short, while `cooling_msgs = 8` is needed to keep the attacker's TEC from rising over time, the simulation shows that `cooling_msgs >= 2` is already enough to force the victim into Bus-Off, and `cooling_msgs >= 5` reaches full nominal speed.

## Limitations

- **Software-only model:** No physical-layer or bit-level arbitration is simulated and timing values (frame duration, retransmit delay) are fixed illustrative constants rather than hardware measurements.
- **Simplified Phase-1 -> Phase-2 transition:** The transition between active collisions and passive divergence in the classic attack is modeled as a direct state switch.
- **Isolated two-node bus:** Only the victim and the attacker are simulated, with no background traffic or arbitration from other ECUs.
- **No Bus-Off recovery:** The simulation stops as soon as an ECU reaches Bus-Off, without modeling the standard CAN recovery sequence.
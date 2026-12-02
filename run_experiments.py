import os
import sys
import csv
import random

# Add src directory to the Python path so we can import modules from it
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from can_core import EventLogger
from victim import Victim
from attacker_basic import AttackerBasic
from attacker_weeping import AttackerWeeping, COOLING_ID
from ids import IDS

# Create the results directory if it doesn't exist
RESULTS_DIR = os.path.join(os.path.dirname(__file__), 'results')
os.makedirs(RESULTS_DIR, exist_ok=True)

# Experiment 1: Baseline (no attacker, victim transmits successfully)
def experiment1_baseline(duration_ms=5000):
    victim = Victim()
    ids = IDS()
    logger = EventLogger()

    t = 0.0
    n_cycles = int(duration_ms / Victim.PERIOD_MS)
    for _ in range(n_cycles):
        victim.transmission_attempt(success=True) # Simulate a successful transmission
        # Observe the IDS for alerts (no errors, so f1 and f2 are False)
        f1, f2 = ids.observe(t, Victim.VICTIM_ID, 'NONE', True)
        logger.log(t, 'victim_tx_success', Victim.VICTIM_ID, victim,
                    error_flag='NONE', ids_alert_f1=f1, ids_alert_f2=f2)
        t += Victim.PERIOD_MS

    # Write the event log to a CSV file for analysis
    logger.to_csv(os.path.join(RESULTS_DIR, 'experiment1_baseline.csv'))
    summary = ids.summary()
    print(f"[Exp1 Baseline] final victim TEC={victim.tec}, "
          f"f1_alerts={summary['f1_alerts']}, f2_alerts={summary['f2_alerts']}")
    return victim, summary

# Experiment 2: Classic Bus-off attack (Cho & Shin)
def experiment2_classic_attack(max_cycles=5000):
    victim = Victim()
    attacker = AttackerBasic()
    ids = IDS()
    logger = EventLogger()
    t = 0.0

    # Phase 1: Collisions until both ECUs leave ERROR_ACTIVE (enter ERROR_PASSIVE)
    phase1_collisions = 0
    while attacker.is_error_active() and victim.is_error_active():
        victim.on_tx_error()
        attacker.collide()
        phase1_collisions += 1
        # Observe the IDS for alerts (f1 = True from 2nd collision)
        f1, f2 = ids.observe(t, Victim.VICTIM_ID, 'ACTIVE', False)
        logger.log(t, 'phase1_collision', Victim.VICTIM_ID, victim, attacker,
                    error_flag='ACTIVE', ids_alert_f1=f1, ids_alert_f2=f2)
        t += Victim.RETRANSMIT_DELAY_MS

    phase1_end_time_ms = t

    # Phase 2: Continue until victim goes bus-off
    phase2_cycles = 0
    while not victim.is_bus_off():
        victim.on_tx_error()
        # Observe the IDS for alerts (f1 = False, f2 = False)
        f1, f2 = ids.observe(t, Victim.VICTIM_ID, 'PASSIVE', False)
        logger.log(t, 'phase2_victim_passive_error', Victim.VICTIM_ID, victim, attacker,
                    error_flag='PASSIVE', ids_alert_f1=f1, ids_alert_f2=f2)
        if victim.is_bus_off():
            break
        t += Victim.FRAME_TIME_MS

        attacker.on_tx_success()
        # Observe the IDS for alerts (f1 = False, f2 = True)
        f1, f2 = ids.observe(t, Victim.VICTIM_ID, 'NONE', True)
        logger.log(t, 'phase2_attacker_tx_success', Victim.VICTIM_ID, victim, attacker,
                    error_flag='NONE', ids_alert_f1=f1, ids_alert_f2=f2)
        t += Victim.FRAME_TIME_MS

        victim.on_tx_success()
        # Observe the IDS for alerts (f1 = False, f2 = False)
        f1, f2 = ids.observe(t, Victim.VICTIM_ID, 'NONE', True)
        logger.log(t, 'phase2_victim_tx_success', Victim.VICTIM_ID, victim, attacker,
                    error_flag='NONE', ids_alert_f1=f1, ids_alert_f2=f2)
        phase2_cycles += 1
        if victim.is_bus_off() or phase2_cycles > max_cycles:
            break

        remaining = Victim.PERIOD_MS - (t % Victim.PERIOD_MS)
        t += max(remaining, 0)

        # After 18 Phase 2 cycles (on the 19th error), the victim goes Bus-Off while the attacker stays active.

    # Write the event log to a CSV file for analysis
    logger.to_csv(os.path.join(RESULTS_DIR, 'experiment2_classic_attack.csv'))
    summary = ids.summary()
    print(f"[Exp2 Classic] bus-off at t={t:.1f} ms, phase1_collisions={phase1_collisions}, "
          f"phase1_end={phase1_end_time_ms:.1f} ms, "
          f"f1_alerts={summary['f1_alerts']} (first at {summary['f1_first_time_ms']} ms), "
          f"f2_alerts={summary['f2_alerts']} (first at {summary['f2_first_time_ms']} ms)")
    return victim, attacker, summary, t

# Experiment 3: WeepingCAN attack with cooling messages
# The attacker introduces an error, then allows the victim's retransmission to pass through
def _weeping_attack_step(t, victim, attacker, ids, logger):
    # return the updated time and whether either ECU is bus-off after the attack step
    bit_pos = attacker.pick_error_bit()

    # The case where the attacker is not in ERROR_ACTIVE and cannot perform an attack
    if not attacker.is_error_active():
        victim.on_tx_success()
        # Observe the IDS for alerts (f1 = False, f2 = False)
        f1, f2 = ids.observe(t, Victim.VICTIM_ID, 'NONE', True)
        logger.log(t, 'weeping_attack_failed_passive_flag', Victim.VICTIM_ID, victim, attacker,
                    error_flag='NONE', error_bit_pos=bit_pos,
                    ids_alert_f1=f1, ids_alert_f2=f2)
        if victim.is_bus_off() or attacker.is_bus_off():
            return t, True
        return t + Victim.FRAME_TIME_MS, False

    # The case where the attacker is in ERROR_ACTIVE and can perform an attack
    attacker.attack()
    victim.on_tx_error()
    # Observe the IDS for alerts (f1 = False, f2 = False)
    f1, f2 = ids.observe(t, Victim.VICTIM_ID, 'ACTIVE', False)
    logger.log(t, 'weeping_attack_error', Victim.VICTIM_ID, victim, attacker,
                error_flag='ACTIVE', error_bit_pos=bit_pos,
                ids_alert_f1=f1, ids_alert_f2=f2)
    if victim.is_bus_off() or attacker.is_bus_off():
        return t, True
    t += Victim.FRAME_TIME_MS

    # Victim retransmits successfully (attacker lets it pass to reset IDS F1)
    victim.on_tx_success()
    # Observe the IDS for alerts (f1 = False, f2 = False)
    f1, f2 = ids.observe(t, Victim.VICTIM_ID, 'NONE', True)
    logger.log(t, 'weeping_victim_retransmit_success', Victim.VICTIM_ID, victim, attacker,
                error_flag='NONE', ids_alert_f1=f1, ids_alert_f2=f2)
    if victim.is_bus_off() or attacker.is_bus_off():
        return t, True
    return t + Victim.FRAME_TIME_MS, False

# The cooling step allows the attacker to send benign messages to lower its TEC
def _weeping_cooling_step(t, victim, attacker, ids, logger):
    # A loop that simulates the attacker sending a number of benign messages to cool down its TEC.
    for _ in range(attacker.cooling_msgs):
        attacker.cool_down_once()
        # Observe the IDS for alerts (f1 = False, f2 = False)
        f1, f2 = ids.observe(t, COOLING_ID, 'NONE', True)
        logger.log(t, 'weeping_cooling_success', COOLING_ID, victim, attacker,
                    error_flag='NONE', ids_alert_f1=f1, ids_alert_f2=f2)
        if attacker.is_bus_off():
            return t, True
        t += Victim.FRAME_TIME_MS
    return t, (victim.is_bus_off() or attacker.is_bus_off())

# Launch the cycle loop for the WeepingCAN scenario 
def run_weeping_scenario(cooling_msgs, max_cycles=2000, seed=None):
    if seed is not None:
        random.seed(seed)

    victim = Victim()
    attacker = AttackerWeeping(cooling_msgs=cooling_msgs)
    ids = IDS()
    logger = EventLogger()

    t = 0.0
    cycle = 0

    # At each cycle, it calls the attack, then the cooling, then waits for the end of the 100 ms before the next cycle.
    while cycle < max_cycles:
        t, stopped = _weeping_attack_step(t, victim, attacker, ids, logger)
        if stopped:
            break

        t, stopped = _weeping_cooling_step(t, victim, attacker, ids, logger)
        if stopped:
            break

        remaining = Victim.PERIOD_MS - (t % Victim.PERIOD_MS)
        t += max(remaining, 0)
        cycle += 1

    return victim, attacker, ids, logger, t, cycle

def experiment3_weepingcan(cooling_msgs=9):
    victim, attacker, ids, logger, t, cycles = run_weeping_scenario(cooling_msgs, seed=123)
    # Write the event log to a CSV file for analysis
    logger.to_csv(os.path.join(RESULTS_DIR, 'experiment3_weepingcan.csv'))

    # Write the error bit log to a separate CSV file for analysis
    with open(os.path.join(RESULTS_DIR, 'experiment3_error_bit_distribution.csv'), 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['attack_index', 'error_bit_pos'])
        for i, pos in enumerate(attacker.error_bit_log):
            writer.writerow([i, pos])

    # Print the summary of IDS alerts and which ECU went bus-off (if any) to the console.
    summary = ids.summary()
    if attacker.is_bus_off():
        bus_off_ecu = 'attacker'
    elif victim.is_bus_off():
        bus_off_ecu = 'victim'
    else:
        bus_off_ecu = 'none'
    print(f"[Exp3 WeepingCAN cooling={cooling_msgs}] bus_off_ecu={bus_off_ecu} at t={t:.1f} ms "
          f"({cycles} cycles), victim_tec={victim.tec}, attacker_tec={attacker.tec}, "
          f"f1_alerts={summary['f1_alerts']}, f2_alerts={summary['f2_alerts']}")
    return victim, attacker, summary, t

# Experiment 4: Cooling parameter study
def experiment4_cooling_threshold(cooling_values=range(0, 13), max_cycles=1000):
    rows = []
    # For each cooling_msgs value, run the WeepingCAN scenario and record the results.
    for cooling_msgs in cooling_values:
        victim, attacker, _, _, t, cycles = run_weeping_scenario(
            cooling_msgs, max_cycles=max_cycles, seed=123)
        if attacker.is_bus_off():
            bus_off_ecu = 'attacker'
        elif victim.is_bus_off():
            bus_off_ecu = 'victim'
        else:
            bus_off_ecu = 'none'
        rows.append({
            'cooling_msgs': cooling_msgs,
            'bus_off_ecu': bus_off_ecu,
            'time_ms': '' if bus_off_ecu == 'none' else round(t, 1),
            'cycles': cycles,
            'victim_tec': victim.tec,
            'attacker_tec': attacker.tec,
        })
        # Print the results to the console for each cooling_msgs value.
        if bus_off_ecu == 'none':
            print(f"[Exp4 cooling={cooling_msgs}] STALEMATE: attacker self-neutralizes "
                  f"(victim_tec={victim.tec}, attacker_tec={attacker.tec}, "
                  f"no Bus-Off within {cycles} cycles)")
        else:
            print(f"[Exp4 cooling={cooling_msgs}] bus_off_ecu={bus_off_ecu} at t={t:.1f} ms ({cycles} cycles)")

    # Write the results to a CSV file for analysis.
    path = os.path.join(RESULTS_DIR, 'experiment4_cooling_threshold.csv')
    with open(path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['cooling_msgs', 'bus_off_ecu', 'time_ms',
                                                'cycles', 'victim_tec', 'attacker_tec'])
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == '__main__':
    print("=== Experiment 1: Baseline ===")
    experiment1_baseline()

    print("\n=== Experiment 2: Classic Bus-off attack (Cho & Shin) ===")
    experiment2_classic_attack()

    print("\n=== Experiment 3: WeepingCAN (nominal, cooling_msgs=9) ===")
    experiment3_weepingcan(cooling_msgs=9)

    print("\n=== Experiment 4: Cooling parametric study ===")
    experiment4_cooling_threshold()

    print(f"\nAll CSV results written to {RESULTS_DIR}/")

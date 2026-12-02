import os
import csv
import matplotlib
matplotlib.use('Agg') # It allows to generate figures without a display
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

# I put all the results in a folder called "results"
RESULTS_DIR = os.path.join(os.path.dirname(__file__), 'results')

COLOR_VICTIM = 'tab:red'
COLOR_ATTACKER = 'tab:blue'
COLOR_STALEMATE = 'tab:gray'

def read_csv(name):
    path = os.path.join(RESULTS_DIR, name)
    with open(path, newline='') as f:
        return list(csv.DictReader(f))

def to_bool(v):
    return str(v).strip().lower() in ('true', '1')

# Experiment 1 (baseline) is trivial (flat TEC=0, no alert), so it is not plotted.

# Plot victim and attacker TEC evolution and IDS alerts (F1/F2) during the classic Bus-Off attack.
def fig1_classic_busoff():
    rows = read_csv('experiment2_classic_attack.csv')
    # Extract the relevant data for plotting
    t = [float(r['time_ms']) for r in rows]
    victim_tec = [int(r['victim_tec']) for r in rows]
    attacker_tec = [int(r['attacker_tec']) for r in rows if r['attacker_tec'] != '']
    f1_times = [float(r['time_ms']) for r in rows if to_bool(r['ids_alert_f1'])]
    f2_times = [float(r['time_ms']) for r in rows if to_bool(r['ids_alert_f2'])]

    # Create the plot for TEC evolution and IDS alerts (victim = red, attacker = blue)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(t, victim_tec, label='Victim TEC', color=COLOR_VICTIM, linewidth=1.5)
    ax.plot(t, attacker_tec, label='Attacker TEC', color=COLOR_ATTACKER, linewidth=1.5)
    # Add horizontal lines for TEC thresholds (Error-Passive = 128, Bus-Off = 255)
    ax.axhline(128, color='orange', linestyle='--', linewidth=1, label='Error-Passive (128)')
    ax.axhline(255, color='black', linestyle='--', linewidth=1, label='Bus-Off (255)')
    # Add vertical lines for IDS alerts (F1 = purple, F2 = green)
    for x in f1_times:
        ax.axvline(x, color='purple', alpha=0.15, linewidth=0.8)
    for x in f2_times:
        ax.axvline(x, color='green', alpha=0.15, linewidth=0.8)
    ax.plot([], [], color='purple', alpha=0.5, label='IDS F1 alert')
    ax.plot([], [], color='green', alpha=0.5, label='IDS F2 alert')
    ax.set_xlabel('Time (ms)')
    ax.set_ylabel('Transmit Error Counter (TEC)')
    ax.set_title('Classic Bus-off Attack (Cho & Shin) : TEC evolution and IDS alerts')
    ax.legend(loc='upper left', fontsize=8)
    fig.tight_layout() # Adjust the layout to prevent clipping of labels and titles
    # Save the figure to the results directory with a specified filename and resolution
    fig.savefig(os.path.join(RESULTS_DIR, 'fig1_classic_busoff.png'), dpi=150)
    plt.close(fig)

# Plot victim and attacker TEC evolution during the WeepingCAN attack and display total IDS alerts.
def fig2_weepingcan_busoff():
    rows = read_csv('experiment3_weepingcan.csv')
    # Extract the relevant data for plotting
    t = [float(r['time_ms']) for r in rows]
    victim_tec = [int(r['victim_tec']) for r in rows]
    attacker_tec = [int(r['attacker_tec']) for r in rows if r['attacker_tec'] != '']
    # Count the total number of IDS alerts (F1 or F2) for display in the title
    total_alerts = sum(1 for r in rows if to_bool(r['ids_alert_f1']) or to_bool(r['ids_alert_f2']))

    # Create the plot for TEC evolution (victim = red, attacker = blue) and display the total IDS alerts in the title
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(t, victim_tec, label='Victim TEC (staircase, +7/cycle)', color=COLOR_VICTIM, linewidth=1.5)
    ax.plot(t, attacker_tec, label='Attacker TEC (cooled, stays low)', color=COLOR_ATTACKER, linewidth=1.5)
    # Add horizontal lines for TEC thresholds (Error-Passive = 128, Bus-Off = 255)
    ax.axhline(128, color='orange', linestyle='--', linewidth=1, label='Error-Passive (128)')
    ax.axhline(255, color='black', linestyle='--', linewidth=1, label='Bus-Off (255)')
    ax.set_xlabel('Time (ms)')
    ax.set_ylabel('Transmit Error Counter (TEC)')
    ax.set_title(f'WeepingCAN Attack : TEC evolution ({total_alerts} IDS Alerts)')
    ax.legend(loc='upper left', fontsize=8)
    fig.tight_layout()
    # Save the figure to the results directory with a specified filename and resolution
    fig.savefig(os.path.join(RESULTS_DIR, 'fig2_weepingcan_busoff.png'), dpi=150)
    plt.close(fig)

# Plot time to Bus-Off and attack outcome as a function of the cooling_msgs parameter.
# This plot shows how the number of benign messages between attacks affects the success of the WeepingCAN attack.
def fig3_cooling_threshold():
    rows = read_csv('experiment4_cooling_threshold.csv')
    cooling = [int(r['cooling_msgs']) for r in rows]
    bus_off_ecu = [r['bus_off_ecu'] for r in rows]
    # Determine the maximum time to Bus-Off for scaling the y-axis, with a buffer of 15% for better visualization
    resolved_times = [float(r['time_ms']) for r in rows if r['bus_off_ecu'] != 'none']
    ymax = (max(resolved_times) if resolved_times else 1000) * 1.15

    color_map = {'attacker': COLOR_ATTACKER, 'victim': COLOR_VICTIM, 'none': COLOR_STALEMATE}
    colors = [color_map[w] for w in bus_off_ecu]
    # Determine the height for the no Bus-Off (top of the y-axis) for better visualization
    heights = [ymax if w == 'none' else float(r['time_ms']) for w, r in zip(bus_off_ecu, rows)]

    fig, ax = plt.subplots(figsize=(9, 5.5))
    # Create a bar plot to visualize the effect of the cooling parameter on the attack outcome
    bars = ax.bar(cooling, heights, color=colors, width=0.8)
    ax.set_ylim(0, ymax)
    ax.set_xticks(cooling)
    # Add labels to the bars indicating the bus_off_ecu of each experiment (attacker, victim, or stalemate)
    for bar, w in zip(bars, bus_off_ecu):
        label = 'no Bus-Off (stalemate)' if w == 'none' else w
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() - ymax * 0.02,
                 label, ha='center', va='top', fontsize=8, rotation=90, color='white')
    ax.set_xlabel('cooling_msgs (benign messages between attacks)')
    ax.set_ylabel('Time to Bus-Off (ms)')
    ax.set_title('Effect of the WeepingCAN cooling parameter on the attack outcome')
    # Add a custom legend to explain the color coding of the bars (victim Bus-Off, stalemate)
    legend_elems = [Patch(facecolor=COLOR_VICTIM, label='Victim goes Bus-Off first'),
                    Patch(facecolor=COLOR_STALEMATE, label='Stalemate: attacker self-neutralizes')]
    ax.legend(handles=legend_elems, loc='upper right', fontsize=8)
    fig.tight_layout()
    # Save the figure to the results directory with a specified filename and resolution
    fig.savefig(os.path.join(RESULTS_DIR, 'fig3_cooling_threshold.png'), dpi=150)
    plt.close(fig)

# Plot the histogram of randomized error-bit positions (0-63) used during the WeepingCAN attack.
# Shows that errors are spread across the entire data field rather than concentrated at a fixed bit position as in the classic attack.
def fig4_error_bit_distribution():
    rows = read_csv('experiment3_error_bit_distribution.csv')
    # Extract the error bit positions from the logged events for plotting
    positions = [int(r['error_bit_pos']) for r in rows]

    fig, ax = plt.subplots(figsize=(8, 5))
    # Create a histogram to visualize the distribution of the randomized error-bit positions used in the WeepingCAN attacks
    ax.hist(positions, bins=range(0, 65, 4), color=COLOR_ATTACKER, edgecolor='black', alpha=0.8)
    ax.set_xlabel('Error bit position in the Data field (0-63)')
    ax.set_ylabel('Number of attacks')
    ax.set_title('WeepingCAN : distribution of the randomized error-bit position')
    fig.tight_layout()
    # Save the figure to the results directory with a specified filename and resolution
    fig.savefig(os.path.join(RESULTS_DIR, 'fig4_error_bit_distribution.png'), dpi=150)
    plt.close(fig)

if __name__ == '__main__':
    fig1_classic_busoff()
    fig2_weepingcan_busoff()
    fig3_cooling_threshold()
    fig4_error_bit_distribution()
    print(f"Figures written to {RESULTS_DIR}/")

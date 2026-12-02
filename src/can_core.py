from enum import Enum, auto
import csv

# I took the number before the bus-off state (256) and the number before the error-passive state (128).
TEC_MAX_BEFORE_ERROR_PASSIVE = 127
TEC_MAX_BEFORE_BUS_OFF = 255


class ECUState(Enum):
    # auto() is used to automatically assign values to the enum members
    ERROR_ACTIVE = auto()
    ERROR_PASSIVE = auto()
    BUS_OFF = auto()


class ECU:
    def __init__(self, name, ecu_id):
        self.name = name
        self.ecu_id = ecu_id
        self.tec = 0
        self.rec = 0 # We do not use the REC in this simulator, but it is here for completeness
        self.state = ECUState.ERROR_ACTIVE

    def _update_state(self):
        # I use > instead of >= because of the number chosen for TEC_MAX_BEFORE_BUS_OFF and TEC_MAX_BEFORE_ERROR_PASSIVE
        if self.tec > TEC_MAX_BEFORE_BUS_OFF:
            self.state = ECUState.BUS_OFF
        elif self.tec > TEC_MAX_BEFORE_ERROR_PASSIVE:
            self.state = ECUState.ERROR_PASSIVE
        else:
            self.state = ECUState.ERROR_ACTIVE

    def on_tx_error(self):
        # Guard against TEC changes once the node is already Bus-Off.
        if self.state == ECUState.BUS_OFF:
            return
        self.tec += 8
        self._update_state()

    def on_tx_success(self):
        # Guard against TEC changes once the node is already Bus-Off.
        if self.state == ECUState.BUS_OFF:
            return
        self.tec = max(0, self.tec - 1) # To avoid negative TEC values
        self._update_state()

    def is_error_active(self):
        # Used to check if the ECU is in the ERROR_ACTIVE state
        return self.state == ECUState.ERROR_ACTIVE

    def is_error_passive(self):
        # Used to check if the ECU is in the ERROR_PASSIVE state
        return self.state == ECUState.ERROR_PASSIVE

    def is_bus_off(self):
        # Used to check if the ECU is in the BUS_OFF state
        return self.state == ECUState.BUS_OFF


class EventLogger:
    # Logs simulation events and writes them to CSV.
    # FIELDS captures timing, event/message info, victim & attacker TEC/states,
    # error details, and IDS F1/F2 alerts needed for analysis and plotting.
    FIELDS = [
        'time_ms', 'event_type', 'can_id',
        'victim_tec', 'victim_state',
        'attacker_tec', 'attacker_state',
        'error_flag', 'error_bit_pos',
        'ids_alert_f1', 'ids_alert_f2',
    ]

    def __init__(self):
        self.events = []

    def log(self, time_ms, event_type, can_id, victim, attacker=None,
            error_flag='NONE', error_bit_pos=-1,
            ids_alert_f1=False, ids_alert_f2=False):
        # attacker is optional (None in the baseline run without an attacker).
        # time_ms, event_type, can_id, and victim are required for every event,
        # while the others have neutral defaults to avoid repeating them everywhere.
        self.events.append({
            'time_ms': round(time_ms, 3),
            'event_type': event_type,
            'can_id': hex(can_id),
            'victim_tec': victim.tec,
            'victim_state': victim.state.name,
            'attacker_tec': attacker.tec if attacker is not None else '',
            'attacker_state': attacker.state.name if attacker is not None else '',
            'error_flag': error_flag,
            'error_bit_pos': error_bit_pos,
            'ids_alert_f1': ids_alert_f1,
            'ids_alert_f2': ids_alert_f2,
        })

    def to_csv(self, path):
        # Save the logged events to a CSV file at the specified path.
        with open(path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=self.FIELDS)
            writer.writeheader()
            writer.writerows(self.events)

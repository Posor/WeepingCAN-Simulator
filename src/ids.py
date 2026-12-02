class IDS:
    def __init__(self):
        self.f1_alerts = 0 # Number of F1 alerts triggered
        self.f2_alerts = 0 # Number of F2 alerts triggered
        self.f1_first_time_ms = None
        self.f2_first_time_ms = None
        self._consecutive_active = {} # Keeps track of consecutive active errors
        self._pending_passive = {} # Keeps track of pending passive errors

    def observe(self, time_ms, can_id, error_flag, tx_success):
        # This method observes the CAN bus events and applies the IDS rules (F1 and F2) to detect potential attacks.
        f1_triggered = False
        f2_triggered = False

        # F1 rule: Detect 2 or more consecutive active errors
        if error_flag == 'ACTIVE':
            count = self._consecutive_active.get(can_id, 0) + 1 # Increment the count of consecutive active errors
            self._consecutive_active[can_id] = count
            if count >= 2:
                self.f1_alerts += 1
                f1_triggered = True
                if self.f1_first_time_ms is None:
                    self.f1_first_time_ms = time_ms
        else:
            self._consecutive_active[can_id] = 0

        # F2 rule: Detect a passive error followed by a successful transmission
        if error_flag == 'PASSIVE':
            self._pending_passive[can_id] = True
        elif tx_success and self._pending_passive.get(can_id, False):
            # We check if we have a successful transmission after a passive error (True + True)
            self.f2_alerts += 1
            f2_triggered = True
            if self.f2_first_time_ms is None:
                self.f2_first_time_ms = time_ms
            self._pending_passive[can_id] = False

        return f1_triggered, f2_triggered

    def summary(self):
        return {
            'f1_alerts': self.f1_alerts,
            'f1_first_time_ms': self.f1_first_time_ms,
            'f2_alerts': self.f2_alerts,
            'f2_first_time_ms': self.f2_first_time_ms,
        }

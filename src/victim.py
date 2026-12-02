from can_core import ECU

class Victim(ECU):
    # This class represents the victim ECU in the simulation.
    # It inherits from the ECU class and has specific parameters for the victim node.
    VICTIM_ID = 0x123
    PERIOD_MS = 100 # Transmission period
    FRAME_TIME_MS = 1.0 # Time taken to transmit a frame
    RETRANSMIT_DELAY_MS = 0.5 # Delay before retransmitting a frame after an error

    def __init__(self, name='Victim'):
        super().__init__(name, self.VICTIM_ID)

    def transmission_attempt(self, success):
        if success:
            self.on_tx_success()
        else:
            self.on_tx_error()

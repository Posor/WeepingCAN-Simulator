import random
from can_core import ECU
from victim import Victim

COOLING_ID = 0x456 # Arbitrary ID for the cooling message for the attacker ECU 
DEFAULT_COOLING_MSGS = 9 # Benign messages per cycle (8 offsets the +8 attack error exactly)
DATA_FIELD_BITS = 64 # Number of bits in a standard CAN data field (8 bytes * 8 bits)

class AttackerWeeping(ECU):
    def __init__(self, name='AttackerWeeping', cooling_msgs=DEFAULT_COOLING_MSGS):
        super().__init__(name, Victim.VICTIM_ID)
        self.cooling_msgs = cooling_msgs
        self.error_bit_log = [] # Keeps track of the error bit positions used in each attack for analysis and plotting.

    def pick_error_bit(self):
        # Randomly select a bit position in the data field to introduce an error.
        position = random.randint(0, DATA_FIELD_BITS - 1)
        self.error_bit_log.append(position)
        return position

    def attack(self):
        # Apply a TX error (+8 TEC) to the attacker ECU during an attack step.
        self.on_tx_error()

    def cool_down_once(self):
        # Simulate a successful transmission (-1 TEC) to allow the attacker ECU to recover.
        self.on_tx_success()

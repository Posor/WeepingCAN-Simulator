from can_core import ECU
from victim import Victim

class AttackerBasic(ECU):
    def __init__(self, name='AttackerBasic'):
        super().__init__(name, Victim.VICTIM_ID)
        self.collision_count = 0

    def collide(self):
        # Increment collisions and apply a TX error (+8 TEC) until leaving ERROR_ACTIVE.
        self.collision_count += 1
        self.on_tx_error()

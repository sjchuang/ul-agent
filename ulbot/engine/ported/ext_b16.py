"""Batch 16 core shims.

Entrant#convert_to_arrow (rule/entrant.rb 1654-1691) is used by 狐空間 (FEAT_FOX_ZONE) and is
missing from the Python Entrant.
"""
from ..card import ARW, DEF, MOVE, SPC, SWD
from ..entrant import Entrant
from ..generated import consts as C

if not hasattr(Entrant, "convert_to_arrow"):
    def convert_to_arrow(self, type_):
        ret = []
        for a in self.table:
            up = a.up_q()
            if (up and a.u_type == type_) or (not up and a.b_type == type_):
                u_value = a.u_value if up else a.b_value
                b_value = a.b_value if up else a.u_value
                b_type = a.b_type if up else a.u_type

                for _ in range(u_value - b_value):
                    ret.append(C.A1A1_EVENT_CARD_ID)

                if b_value > u_value:
                    for _ in range(b_value - u_value):
                        if b_type == SWD:
                            ret.append(C.S1S1_EVENT_CARD_ID)
                    b_value = u_value

                for _ in range(b_value):
                    if b_type == DEF:
                        ret.append(C.A1D1_EVENT_CARD_ID)
                    elif b_type == ARW:
                        ret.append(C.A1A1_EVENT_CARD_ID)
                    elif b_type == SWD:
                        ret.append(C.A1S1_EVENT_CARD_ID)
                    elif b_type == MOVE:
                        ret.append(C.A1M1_EVENT_CARD_ID)
                    elif b_type == SPC:
                        ret.append(C.A1E1_EVENT_CARD_ID)
        ret.sort()
        return ret

    Entrant.convert_to_arrow = convert_to_arrow

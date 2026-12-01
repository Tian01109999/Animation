"""Che mặt bằng hai tay: khuỷu mỗi tay nằm bên vai của nó (không bắt chéo hình chữ X trước ngực)."""
import math
import unittest

from storytoon.paths import CHARACTERS
from storytoon.render import actions
from storytoon.render.rig import Rig


class CoverFaceTest(unittest.TestCase):
    def test_arms_do_not_cross(self):
        spec = actions.load_action("cover_face").ik
        for asset in ("nu_tre_hoodie_xam", "be_gai", "chu_tu", "bao_ve"):
            rig = Rig.load(asset)
            rx = rig.root_pivot[0]
            for arm in ("arm_l", "arm_r"):
                s = arm[-1]
                out = actions.solve_arm_ik(rig, arm, spec[arm])
                S, E0 = rig.bones[f"arm_{s}_up"].pivot, rig.bones[f"arm_{s}_low"].pivot
                side = 1 if S[0] >= rx else -1
                a = math.radians(math.degrees(math.atan2(E0[1] - S[1], E0[0] - S[0])) + out[f"arm_{s}_up"])
                ex = S[0] + math.dist(S, E0) * spec[arm].get("up_scale", 1.0) * math.cos(a)
                self.assertGreater((ex - rx) * side, 0, f"{asset} {arm}: khuỷu tay vượt qua giữa người")


if __name__ == "__main__":
    unittest.main()

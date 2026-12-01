"""Người qua đường (NPC trắng không mặt): tách khỏi kho diễn viên, chỉ ở nơi công cộng, ít người, đứng sau và
không chồng lên nhân vật chính."""
import unittest

from storytoon import asset_library
from storytoon.render import crowd
from storytoon.render.compositor import ShotRenderer
from storytoon.schema import CharacterDef, CharacterInShot, Line, LocationDef, Shot, Storyboard


def _sb(shot, loc_asset="cho_co_mai", tod="day", loc_name="chợ"):
    chars = [CharacterDef(id="a", name="A", gender="female", age="young", asset_id="nu_tre_bob_khoac_jean"),
             CharacterDef(id="b", name="B", gender="male", age="young", asset_id="nam_tre_hoodie")]
    locs = [LocationDef(id="l", name=loc_name, time_of_day=tod, asset_id=loc_asset)]
    return Storyboard(title="t", characters=chars, locations=locs, shots=[shot])


def _shot(framing="wide", lines=(), chars=("a", "b")):
    slots = {"a": "left", "b": "right"}
    return Shot(id="s7", location="l", framing=framing, camera="static", duration=2,
                lines=[Line(speaker="narrator", text=t) for t in lines],
                characters=[CharacterInShot(id=c, slot=slots[c]) for c in chars])


class CatalogTest(unittest.TestCase):
    def test_npcs_not_castable(self):
        data = asset_library.catalog()
        npc_ids = {e["id"] for e in data["npcs"]}
        self.assertTrue(set(crowd.NPC_IDS) <= npc_ids)
        self.assertFalse(npc_ids & {e["id"] for e in data["characters"]})
        self.assertNotIn("npc_trang_nam", asset_library.prompt_catalog())


class RulesTest(unittest.TestCase):
    def test_public_private_quiet(self):
        self.assertTrue(crowd.public_location("cho_co_mai"))
        self.assertFalse(crowd.public_location("nha_phong_khach"))
        self.assertTrue(crowd.is_quiet(["Khu chợ vắng tanh."]))
        self.assertTrue(crowd.is_private_story_place("Phòng lấy lời khai"))

    def test_counts(self):
        self.assertEqual(crowd.npc_count("wide", "day", "wet_market", 2), 3)
        self.assertEqual(crowd.npc_count("medium", "day", "wet_market", 2), 1)
        self.assertEqual(crowd.npc_count("close", "day", "wet_market", 1), 0)
        self.assertEqual(crowd.npc_count("wide", "night", "school_exterior", 1), 0)
        self.assertEqual(crowd.npc_count("wide", "night", "night_market", 1), 3)
        self.assertEqual(crowd.npc_count("medium", "day", "wet_market", 0), 0)
        self.assertEqual(crowd.npc_count("wide", "day", "wet_market", 4), crowd.MAX_PEOPLE - 4)


class RenderTest(unittest.TestCase):
    def _r(self, shot, **kw):
        return ShotRenderer(shot, _sb(shot, **kw), None, width=320, height=180, validate_assets=False)

    def test_market_wide_has_few_npcs_behind_and_apart(self):
        r = self._r(_shot())
        self.assertTrue(1 <= len(r.npcs) <= 3)
        for n in r.npcs:
            self.assertTrue(n.cis.id.startswith("npc_"))
            for a in r.actors:
                self.assertLess(n.slot.y, a.slot.y)                    # đứng sau -> vẽ trước
                self.assertLess(n.slot.scale, a.slot.scale)
                gap = abs(n.slot.x - a.slot.x)
                self.assertGreater(gap, (crowd.BODY_HALF * 2 + crowd.GAP) * a.rig.height * a.k * 0.9)
        r.frame(3)

    def test_no_npcs_when_close_quiet_or_private(self):
        self.assertEqual(self._r(_shot(framing="close", chars=("a",))).npcs, [])
        self.assertEqual(self._r(_shot(lines=("Khu chợ vắng tanh không một bóng người.",))).npcs, [])
        self.assertEqual(self._r(_shot(), loc_asset="nha_phong_khach", loc_name="phòng khách").npcs, [])
        self.assertEqual(self._r(_shot(), loc_name="Phòng lấy lời khai").npcs, [])

    def test_can_disable(self):
        shot = _shot()
        r = ShotRenderer(shot, _sb(shot), None, width=320, height=180, validate_assets=False, crowd_enabled=False)
        self.assertEqual(r.npcs, [])


if __name__ == "__main__":
    unittest.main()

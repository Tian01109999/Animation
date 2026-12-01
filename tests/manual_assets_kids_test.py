"""Chọn asset thủ công (mọi giới tính / độ tuổi, giữ nguyên khi gán lại) + phiên bản trẻ em của nhân vật thường phục."""
import json
import unittest
from pathlib import Path
from unittest import mock

from storytoon import asset_library
from storytoon.paths import CHARACTERS
from storytoon.schema import CharacterDef, CharacterInShot, LocationDef, Shot, Storyboard

KIDS = ("be_trai_ao_khoac_kaki", "be_trai_hoodie_xam", "be_trai_khoac_soc_trang", "be_trai_toc_xoan_kinh",
        "be_trai_hoc_sinh", "be_trai_vest_toc_vuot", "be_trai_dau_dinh", "be_gai_hoc_sinh_toc_dai",
        "be_gai_bob_khoac_jean", "be_gai_hoodie_xam", "be_gai_mu_coi_vay_do", "be_gai_ao_ba_ba", "be_gai_ma_vay_do")


def _sb(manual: bool) -> Storyboard:
    chars = [CharacterDef(id="ong", name="Ông", gender="male", age="old", asset_id="be_gai_hoodie_xam",
                          asset_manual=manual)]
    locs = [LocationDef(id="l", name="phòng", asset_id="nha_phong_khach")]
    shots = [Shot(id="s1", location="l", characters=[CharacterInShot(id="ong", action="talk")])]
    return Storyboard(title="t", style="cutout", characters=chars, locations=locs, shots=shots)


class ManualPickTest(unittest.TestCase):
    def test_manual_pick_survives_assign_and_validate(self):
        sb = _sb(manual=True)
        asset_library.assign(sb)
        self.assertEqual(sb.characters[0].asset_id, "be_gai_hoodie_xam")
        asset_library.validate(sb)

    def test_auto_pick_still_strict(self):
        sb = _sb(manual=False)
        asset_library.assign(sb)
        entry = next(e for e in asset_library.catalog()["characters"] if e["id"] == sb.characters[0].asset_id)
        self.assertEqual((entry["gender"], entry["age"]), ("male", "old"))

    def test_ai_assign_keeps_manual(self):
        sb = _sb(manual=True)
        reply = json.dumps({"characters": [{"id": "ong", "asset_id": "chu_tu"}], "locations": []})
        with mock.patch("storytoon.chatgpt.generate", return_value=reply):
            asset_library.ai_assign(sb)
        self.assertEqual(sb.characters[0].asset_id, "be_gai_hoodie_xam")

    def test_flag_not_sent_to_llm(self):
        from storytoon.script.llm_schema import storyboard_response_schema
        cdef = storyboard_response_schema()["properties"]["characters"]["items"]
        self.assertNotIn("asset_manual", cdef["properties"])


class KidVersionsTest(unittest.TestCase):
    def test_kids_in_library(self):
        entries = {e["id"]: e for e in asset_library.catalog()["characters"]}
        jobs = {"police", "security", "nurse", "driver", "shop_owner", "monk", "office", "workwear", "night_shift"}
        for kid in KIDS:
            self.assertTrue((Path(CHARACTERS) / kid / "character.json").exists(), kid)
            e = entries[kid]
            self.assertTrue(e["ready"], kid)
            self.assertEqual(e["age"], "child", kid)
            self.assertFalse(set(e.get("traits", [])) & jobs, kid)


if __name__ == "__main__":
    unittest.main()

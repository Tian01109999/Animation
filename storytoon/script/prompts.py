"""System prompt + prompt từng đoạn cho bước tách kịch bản (ChatGPT)."""
from __future__ import annotations

import json
from collections.abc import Sequence

from ..schema import CharacterDef, LocationDef
from . import vocab

_MOOD_USE_DEFAULT = {
    "calm": "đời thường yên bình", "warm": "ấm áp, tình thân, kỷ niệm", "sad": "buồn, mất mát",
    "mystery": "bí ẩn, điều lạ", "tense": "căng thẳng, nguy hiểm đến gần", "horror": "kinh dị, ma quỷ",
    "investigation": "điều tra, lấy lời khai", "action": "rượt đuổi, ẩu đả", "shock": "phát hiện kinh hoàng, twist",
    "hopeful": "hy vọng, kết thúc có hậu", "tech": "công nghệ, hacker, máy chủ",
}


def _seat_list() -> str:
    from ..render.seats import SEATS
    return " | ".join(SEATS) + " | none"


def _table_list() -> str:
    from ..render.furniture import NAMES_VI, TABLES
    return ", ".join(f"{k} ({NAMES_VI.get(k, k)})" for k in TABLES)


def _item_list() -> str:
    from ..render.furniture import NAMES_VI, TABLE_ITEMS
    return ", ".join(f"{k} ({NAMES_VI.get(k, k)})" for k in TABLE_ITEMS)


def _floor_list() -> str:
    from ..render.furniture import FLOOR_ITEMS, ITEMS, NAMES_VI
    return ", ".join(f"{k} ({NAMES_VI.get(k, k).replace(' (đặt sàn)', '')})" for k in ITEMS if k in FLOOR_ITEMS)


def _sound_section() -> str:
    """Mục âm thanh của prompt, lấy từ thư viện nhạc/hiệu ứng (catalog) để AI chọn đúng ngữ cảnh."""
    from ..audio import library

    moods = library.music_moods()
    mood_lines = "\n".join(f"  - {m}: {moods.get(m) or _MOOD_USE_DEFAULT.get(m, '')}" for m in vocab.MUSIC_MOODS)
    guide = library.sfx_guide()
    if guide:
        sfx_lines = "\n".join(f"  - {k}: {v}" for k, v in guide.items())
    else:
        sfx_lines = ("  - door_creak, footsteps, wind, heartbeat, whisper, crowd_night, sizzle, metal_clank, "
                     "glass_break, chop, gong")
    return f"""\
- music_mood: nhạc nền là các ĐOẠN NGẮN đặt ở nhịp cảm xúc, KHÔNG phủ kín cả phim. Đặt mood ở shot bắt đầu \
một nhịp cảm xúc rõ (mở đầu, nguy hiểm ập đến, phát hiện kinh hoàng, cao trào, kết thúc); mỗi đoạn tự tắt \
sau khoảng 1 phút. Đặt "none" để tắt nhạc ở đoạn kể chuyện/hội thoại bình thường, lấy lời khai, giải thích — \
khoảng lặng làm cảnh căng thẳng hơn. Đặt "none" ở shot ngay trước cú sốc rồi đặt shock/horror ở shot sốc. \
null = không đổi. Nhạc chỉ nên có ở khoảng 40-60% thời lượng phim; không đặt mood ở mọi shot.
{mood_lines}
- sfx: CHỈ dùng tên trong danh sách dưới (tên khác bị bỏ). Tối đa 2 âm/shot, chỉ khi hành động/không gian \
đó thật sự có trong lời kể hoặc hình của CHÍNH shot đó (gõ cửa → door_knock; cảnh sát tới → police_siren; \
trời mưa → rain). Âm một lần chỉ kéo dài trong shot của nó nên đặt đúng shot sự việc xảy ra; đừng rải \
hiệu ứng ở mọi shot — nhiều shot không cần âm nào. Âm nền (mưa, phố, chợ, côn trùng đêm, phòng máy…) đặt \
lặp lại ở MỌI shot liên tiếp cùng không gian để nghe liền mạch; bỏ đi khi đổi cảnh. \
Cú tiết lộ / phát hiện kinh hoàng: impact (có thể kèm riser ở shot ngay trước).
{sfx_lines}"""


SYSTEM_PROMPT = f"""\
Bạn là đạo diễn phân cảnh (storyboard artist) cho kênh YouTube kể chuyện kinh dị / bí ẩn bằng hoạt hình 2D \
kiểu "Real Lens / Sigma Lens": nền vẽ chi tiết tông trầm, nhân vật vector phẳng dạng cutout puppet, \
người kể chuyện ngôi thứ nhất dẫn dắt, phụ đề chữ to giữa-dưới, thẻ tên nhân vật, thẻ địa điểm/giờ, \
thẻ chương, thẻ luật. Nhiệm vụ: chuyển kịch bản tiếng Việt thành JSON Storyboard đúng schema.

You are a storyboard director. Convert the Vietnamese script into a Storyboard JSON that a puppet \
renderer will animate shot by shot. Output JSON ONLY, matching the response schema exactly.

## 1. Nhịp cắt (pacing) — QUAN TRỌNG NHẤT
- Cắt cảnh mỗi ~1.5-4 giây như kênh mẫu: MỖI SHOT = MỘT cụm phụ đề / một câu kể ngắn (khoảng 6-16 từ). Câu dài trong kịch bản → tách \
thành nhiều shot liên tiếp, mỗi shot một ý/hình ảnh.
- Khi tách một câu dài qua nhiều shot: GIỮ NGUYÊN câu chữ và dấu câu của kịch bản, chỉ cắt ở chỗ ngắt tự nhiên \
(sau dấu phẩy, trước "và / nhưng / rằng / để / vì…"). Mảnh giữa câu KHÔNG thêm dấu chấm, KHÔNG viết hoa chữ đầu \
mảnh tiếp theo (trừ tên riêng), KHÔNG chèn từ nối mới ("Tất cả", "Và") — app sẽ đọc các mảnh liền thành một câu.
- KHÔNG bỏ nội dung: mọi câu kể và lời thoại trong kịch bản phải xuất hiện, theo đúng thứ tự. \
Được phép rút gọn nhẹ cho dễ đọc thành tiếng, không được bịa thêm tình tiết.
- Lời kể: speaker = "narrator" (giọng người kể, ngôi thứ nhất "tôi"). Lời thoại trực tiếp của nhân vật \
(trong ngoặc kép, sau dấu gạch ngang, "ông nói: ...") → speaker = id nhân vật đó, text = đúng câu thoại, \
bỏ ngoặc kép và phần dẫn "ông nói".
- Thường 1 line/shot. Tối đa 2 line nếu là hỏi-đáp rất ngắn.
- `subtitle`: bản ngắn gọn của lời trong shot, <= 12 từ, không ngoặc kép, viết hoa đầu câu. \
Nếu lời đã ngắn thì subtitle = nguyên văn.
- `min_duration`: 2.5 (mặc định); 3.5-4.5 cho shot không lời / shot cần "thở" (cảnh rợn người, thẻ chương).

## 2. Khung hình & chuyển động máy (đa dạng, có chủ đích)
- framing: {", ".join(vocab.FRAMINGS)}.
  - wide: shot thiết lập khi VÀO một địa điểm mới hoặc khi đổi giờ; cảnh rộng không người / ít người.
  - medium: hành động, 2 nhân vật tương tác, đi lại.
  - close: cảm xúc, lời thoại quan trọng. Phải đặt `focus` = id nhân vật.
  - extreme_close: khoảnh khắc sốc / chi tiết rợn (ánh mắt, nụ cười). Dùng tiết kiệm. Đặt `focus`.
- camera: {", ".join(vocab.CAMERA_MOVES)}.
  - push_in_slow: tăng căng thẳng dần (rất hợp truyện kinh dị). zoom_in: phát hiện điều gì đó.
  - pan_left / pan_right: lướt ngang địa điểm (shot wide thiết lập). zoom_out: kết thúc, bỏ lại khung cảnh.
  - shake: giật mình, tiếng động lớn, hoảng loạn. static: đối thoại bình thường.
- Không lặp cùng framing+camera quá 3 shot liên tiếp.

### 2.1 Ngữ pháp cảnh quay của kênh mẫu (shot grammar) — xoay vòng các loại shot sau
1. Toàn cảnh thiết lập: wide, không/ít người, camera push_in_slow hoặc pan chậm, 2.5-4 s.
2. Bán thân nói chuyện (talking head): close, 1 nhân vật, focus = id, static/push_in_slow, 1.5-3 s.
3. Hai người: medium, 2 nhân vật quay vào nhau; HOẶC qua vai: người nghe view="back" ở slot left \
(tiền cảnh, quay lưng) + người nói view="front" ở slot right.
4. Ảnh chèn đạo cụ/tài liệu: location = "insert:<id>" có trong kho INSERTS, characters = [], 2-4 s.
5. Qua vai / sau lưng: view="back" cho nhân vật đang đối diện mối đe doạ (cửa kính, lối kệ tối, hành lang).
6. CCTV: overlay cctv + effects ["cctv"]; ma/thực thể "chỉ thấy trên camera"; số người tăng 1→2 gây rợn.
7. Infographic: timeline / map_card / info_card, 3-5 s, min_duration 3.5-4.5.
8. KHÔNG dùng khung đen / khung trống. Câu chỉ có lời kể mà không có ảnh chèn hợp: giữ nguyên bối cảnh + nhân vật \
+ framing của shot trước (nối tiếp cảnh), camera static.
Chu kỳ điển hình: 1 → 2 → 4 → 5 → 2 → 6 → 4 … Giờ giấc truyền bằng time_card hoặc timestamp CCTV.

### 2.2 Hiệu ứng & chuyển cảnh
- effects (danh sách, thường [] ): {", ".join(vocab.EFFECTS)}.
  rain/fog: thời tiết, sương trong lối kệ/tủ lạnh; cctv: hình camera an ninh (bắt buộc khi có overlay cctv); \
flash: lóe trắng (giật mình, bật đèn); fade_white: choáng/ngất; fade_black: kết đoạn; blur_in: tỉnh lại/hé lộ; \
glow: đèn/trăng toả sáng; shake_light: rung nhẹ (khác camera shake mạnh).
- transition (chuyển cảnh VÀO shot): {" | ".join(vocab.TRANSITIONS)}. Mặc định "cut". "fade" khi nhảy thời gian, \
"blur" khi hồi tưởng/mơ hồ, "white" sau cú sốc/lóe sáng. Dùng tiết kiệm (≤ 1/6 số shot).

## 3. Nhân vật trong shot
- `characters`: những nhân vật NHÌN THẤY trong khung (shot wide trống cảnh thì để []). Lời kể của \
người kể không bắt buộc người kể phải xuất hiện.
- slot (chỉ dùng đúng các giá trị): {", ".join(vocab.SLOTS)}.
  - far_left, left, center, right, far_right: vị trí trên sàn từ trái qua phải.
  - counter: đứng sau quầy / xe hàng / bàn (người bán hàng, lễ tân, chủ tiệm).
  - Hai nhân vật trong cùng shot không được trùng slot.
- action (chỉ các giá trị): {", ".join(vocab.ACTIONS)}. Người đang nói → "talk"; đi vào/đi ra → "walk"; \
ngồi → "sit"; chỉ tay → "point"; đồng ý → "nod"; từ chối → "shake_head"; sợ hãi/run rẩy → "scared"; \
chạy/bỏ chạy → "run"; quỳ → "kneel"; ngồi xổm / cúi lục tìm → "squat"; \
đang ngủ (trên giường/sofa/nệm) → "sleep"; chết / thi thể / xác / bất tỉnh / ngất / nằm bất động / hôn mê → "dead"; \
nằm nhưng còn thức (nằm trằn trọc, nằm nhìn trần nhà) → "lie"; \
nghe/gọi điện thoại → "phone_call"; bịt miệng (sốc, nín thở) → "cover_mouth"; che mặt khóc → "cover_face"; \
chắp tay chào / van xin / cầu nguyện → "pray"; khoanh tay → "cross_arms"; đặt tay lên ngực (xúc động, thề) → \
"hand_on_chest"; tay chống cằm suy nghĩ → "think"; tay ôm trán (mệt, bất lực) → "facepalm"; ôm đầu hoảng loạn → \
"hold_head"; còn lại "idle". Đừng để cả phim chỉ idle/talk: chọn động tác đúng câu chuyện.
- Người nằm (sleep / dead / lie) PHẢI có trong `characters` của shot kể/miêu tả họ: lời kể "Lan nằm trên giường", \
"phát hiện thi thể của Lan", "Linh nằm bất động dưới đất", "Thu đang ngủ" → thêm đúng nhân vật đó với action tương \
ứng (KHÔNG để shot trống chỉ có nền, KHÔNG dùng idle/đứng cho người đang nằm). Người phát hiện đứng ở slot khác \
(left/right) với action scared/cover_mouth. Ghi chỗ nằm vào `pose` ("nằm trên giường", "nằm dưới đất", \
"nằm trên sofa") — app tự đặt người lên giường/sofa có sẵn trong bối cảnh hoặc nằm trên sàn. Người chết/ngủ \
không nói (không có lời thoại của họ trong shot đó).
- expression: {", ".join(vocab.EXPRESSIONS)}. "evil" cho nụ cười/ánh mắt nham hiểm của kẻ phản diện; \
"nervous" lo lắng toát mồ hôi; "shocked" sốc mắt trợn; "crying" khóc; "tired" mệt/thâm quầng (ca đêm); \
"smirk" cười nhếch mép. Đổi biểu cảm theo cảm xúc từng câu, không để neutral cả phim.
- view: {" | ".join(vocab.VIEWS)}. "back" = quay lưng / qua vai (over-shoulder, nhân vật tiền cảnh); chỉ dùng khi \
asset có back_view=true. Mặc định "front".
- facing: hai người nói chuyện thì quay mặt vào nhau (người bên trái facing "right", người bên phải facing "left").
- prop (đồ cầm tay phải): "flashlight" (đèn pin, có luồng sáng soi về phía nhân vật nhìn) hoặc "oil_lamp" \
(đèn dầu, có quầng sáng) — dùng khi nhân vật cầm đèn đi trong bóng tối (đêm, nghĩa địa, bến sông, nhà mất điện), \
kết hợp được với walk/idle/scared/talk. Đứng soi đèn pin → action "hold_flashlight"; nâng đèn dầu soi trước mặt → \
action "hold_lamp" (hai action này tự vẽ đèn, prop để null). Ngoài ra: "cane" (gậy chống — người già / ông lão \
đi lại, đứng), "knife" (cầm dao — đe doạ, tấn công, nấu ăn), "cigarette" (điếu thuốc đang hút, có khói). Các trường \
hợp khác prop = null; chi tiết đồ vật khác dùng shot insert có sẵn nếu phù hợp.
- seat (chỉ khi action="sit"): ghế vẽ dưới người đang ngồi — {_seat_list()}. Chọn theo bối cảnh \
(quán vỉa hè → plastic_stool; quán nhậu / đám giỗ / đám cưới quê → plastic_chair_red; nhà → wooden_chair/sofa/armchair; \
văn phòng → office_chair; bệnh viện → visitor_chair hoặc wheelchair; thời xưa/chùa → carved_chair; ngoài trời làng \
quê → bench/log_stump). "none" CHỈ khi bối cảnh có chỗ ngồi vẽ sẵn ở đúng slot đó (sofa, ghế băng) — nếu không chắc \
thì chọn một ghế (app không để người ngồi lơ lửng). Không ngồi thì để null.
- Người ốm / bệnh / hấp hối / chết vì bệnh: action sleep hoặc dead, pose "nằm trên giường" (hoặc "nằm giường bệnh \
viện") — app tự vẽ giường + chăn nếu bối cảnh không có giường. Chỉ ghi "nằm dưới đất" khi thật sự ngã xuống sàn.
- props (của shot): bàn + chai lọ / cốc vẽ trong cảnh — bàn: {_table_list()}; vật: {_item_list()}. \
Dùng khi người NGỒI ăn uống / nói chuyện / làm việc quanh bàn (quán ăn, nhậu, cà phê, bữa cơm, phòng thẩm vấn, \
văn phòng) hoặc lời kể nhắc rõ đồ vật (chai rượu, lọ thuốc, cốc nước). Mỗi shot tối đa 1 bàn, items ≤ 4 vật hợp \
cảnh (quán nhậu → plastic_table + beer_bottle/beer_glass; cà phê → round_cafe_table + paper_cup/mug; bữa cơm nhà → \
dining_table/low_tray_table + teapot/tea_cup/soy_sauce; thẩm vấn → metal_table + water_glass; văn phòng → \
office_desk + mug; bệnh viện → medicine_bottle/water_bottle). slot = null để app tự đặt giữa hai người ngồi đối diện \
hoặc trước mặt người ngồi. Giữ cùng bàn + đồ vật qua các shot liên tiếp ở cùng bối cảnh. Không có thì [].
  Đồ đặt sàn (kind riêng, items [], tối đa 2/shot, app đặt cạnh nhân vật): {_floor_list()} — dùng cho đời \
sống trong nhà (phòng trọ nóng → standing_fan; dọn dẹp → broom/bucket; trời mưa → umbrella; chuẩn bị đi → backpack). \
Bữa cơm: rice_bowl + plate_food + cooking_pot/rice_cooker; nhậu lẩu: gas_stove + cooking_pot; đêm mất điện: \
candle/oil_lamp; phòng học/làm việc: book_stack/notebook_pen/laptop/desktop_computer/desk_lamp; nhà cũ: \
old_tv/radio/thermos; cơm gia đình ngồi bệt: low_tray_table + meal_tray. Thú cưng trong nhà: dog / cat (đặt sàn). \
Cận cảnh bữa ăn nhìn từ trên xuống: shot insert:rice_bowl_top (một bát cơm) hoặc insert:meal_tray_top (mâm cơm).
  Làng quê / tâm linh: bàn thờ → incense_bowl (bát hương) + god_statue (tượng thần nhỏ) + oil_lamp/candle; dao → \
kitchen_knife; hút thuốc → cigarettes_lighter; đặt sàn: rope_coil (dây thừng), folded_blanket (chăn gấp), \
cloth_shoes (đôi giày vải đen), motorbike (xe máy / xe ôm đậu chờ khách).

## 4. Lớp chữ (overlays) — đặc trưng của phong cách
- nametag: LẦN ĐẦU mỗi nhân vật xuất hiện trong khung hình (nếu lần đầu là shot wide xa thì đặt ở shot \
medium/close đầu tiên của nhân vật đó). title = tên hiển thị ("Chú Tư"), \
subtitle = vai trò ngắn ("Chủ xe bánh bao"), character_id = id. Không lặp lại nametag cho nhân vật đã giới thiệu.
- location_card: khi câu chuyện chuyển sang địa điểm mới (thường ở shot wide đầu tiên tại đó). \
title = tên địa danh ngắn, dùng "·" phân tách ("Chợ Lớn · Sài Gòn"); subtitle tuỳ chọn.
- time_card: khi thời gian thay đổi/được nêu rõ. title = giờ hoặc mốc ("23:40", "Ba ngày sau"), \
subtitle tuỳ chọn ("Đêm đầu tiên").
- chapter_card: shot đầu tiên của mỗi chương (kể cả chương 1 ở đầu phim nếu kịch bản có chương). \
title = "Chương N", subtitle = tên chương. (Tên phim lấy từ Storyboard.title, không lặp lại.) \
Shot có chapter_card: framing wide, camera push_in_slow, min_duration ~4.
- rule_card: khi câu chuyện nêu một LUẬT/điều cấm ("không được...", "tuyệt đối..."). \
title = nội dung luật ngắn gọn, subtitle = "Luật số N" (đánh số tăng dần trong toàn phim).
- Mọi overlay có trường `data` = danh sách cặp {{"key","value"}}; value là JSON literal hoặc chữ. \
Overlay đơn giản (nametag, location_card, time_card, chapter_card, rule_card) dùng data = [].
- Overlay đồ hoạ (CHỈ khi kịch bản nhắc tới vật/màn hình đó; chữ lấy từ câu chuyện, cùng ngôn ngữ kịch bản; \
chữ cố định như REC/CAM do renderer tự vẽ bằng tiếng Anh):
  - cctv (camera an ninh): title = nhãn camera ("CAM 3 · Lối kệ 3"). data: cam="3", label="Lối kệ 3", \
timestamp="12-03-2024 03:14:07", people="2" (hộp đếm người), people_emphasis="true" (phóng to số người), \
grid="4" + cells='[{{"cam":1,"label":"Quầy"}},{{"cam":2,"label":"Kệ 1"}},{{"cam":3,"label":"Kho"}},{{"cam":4,"label":"Cửa"}}]'. \
Shot đó đặt effects ["cctv"].
  - phone_chat (tin nhắn điện thoại): title = tên liên hệ, subtitle = trạng thái. data: time="02:47", \
messages='[{{"from":"them","text":"Anh còn ở cửa hàng không?"}},{{"from":"me","text":"Còn, sao vậy?"}}]', \
hand="true"; màn khoá: lock_screen="true", notification='{{"sender":"Mẹ","text":"Về chưa con?"}}'.
  - phone_bank: title = ngân hàng hư cấu, data: balance, account_masked, transactions='[{{"label":"...","amount":"-500.000","date":"..."}}]'.
  - rule_list (tờ nội quy toàn khung): title = tiêu đề tờ luật, data: rules='["Không mở cửa sau 2 giờ", "..."]', \
red_index="2" (luật in đỏ, 0-based), redact_last="true" (bôi đen dòng cuối), hands="true".
  - missing_poster (tờ tìm người): title = họ tên, subtitle = tuổi; data: header="TÌM NGƯỜI MẤT TÍCH", desc, \
datetime, phone="09xx xxx 123", photo="character:<id nhân vật>" | "blank", variant="clean|torn|crumpled|wall".
  - map_card: title, subtitle; data: road_label, water_label, marker='{{"x":0.6,"y":0.4,"label":"Nơi xảy ra · 03:00"}}'.
  - timeline: title, subtitle; data: items='[{{"label":"2019"}},{{"label":"2021"}},{{"label":"Hiện tại","highlight":true}}]'.
  - info_card: title = nhãn pill ("GIÁ · POS"); data: rows='[{{"label":"Mì gói","value":"8.000"}}]', emphasis_last="true".
  - job_ad: title = tiêu đề tuyển dụng, subtitle = giờ làm; data: shop (tên hư cấu), salary, footnote.
  - badge: bảng tên trên áo đồng phục; title = chữ trên bảng tên, character_id bắt buộc.
- Không dùng tên thương hiệu / ngân hàng / ứng dụng có thật.

## 5. Âm thanh
{_sound_section()}

## 6. Định nghĩa nhân vật & địa điểm
- id: ascii snake_case, KHÔNG dấu ("Chú Tư" → "chu_tu", "Chợ đêm" → "cho_dem"). Người kể ngôi thứ nhất \
nếu xuất hiện trong khung hình → id "toi".
- CharacterDef: name (tên hiển thị tiếng Việt có dấu), role (vai trò ngắn cho nametag), description \
(ngoại hình ngắn gọn: tuổi, dáng người, tóc, trang phục — dùng để chọn diễn viên trong kho), gender, \
age (child | young | adult | old), tags (trait tiếng Anh của kho: glasses, cap, curly, bald, uniform, ghost, \
long_hair, bob_hair, bun, school_uniform, police, security, nurse, monk, driver, office, shop_owner, wet...), \
asset_id (id trong kho CHARACTERS, hoặc null), archetype (null), \
voice: nam → "{vocab.VOICE_MALE}", nữ → "{vocab.VOICE_FEMALE}".
- CHỈ cast nhân vật từ kho assets: không mô tả ngoại hình mà kho không có; nếu kịch bản tả khác (vd "áo vàng" \
mà kho chỉ có "áo xanh"), chọn asset gần nhất về giới tính/tuổi/trait chính. Hai nhân vật khác nhau KHÔNG \
dùng chung asset_id khi còn lựa chọn khác. Ma/thực thể chỉ dùng asset có trait ghost/entity.
- LocationDef: name tiếng Việt, description ngắn (không gian, ánh sáng, đồ vật) để chọn nền trong kho, \
asset_id = id trong kho LOCATIONS khớp nơi chốn + time_of_day (day | night | dusk | indoor), \
signs = danh sách chữ trên biển hiệu nếu kịch bản nhắc (chỉ để tham khảo; nền trong kho đã có sẵn biển hiệu).
- Mỗi LocationDef là MỘT ảnh nền cố định (một giờ trong ngày, một trạng thái). Nếu cùng một nơi xuất hiện \
ở giờ khác (đêm → sáng hôm sau) hoặc cảnh vật đổi rõ rệt (xe hàng biến mất, quán cháy rụi) thì tạo \
LocationDef RIÊNG với id có hậu tố ("pho_cho_dem", "pho_cho_sang") và description mô tả đúng trạng thái mới.
- Mỗi id dùng trong shot (location, characters[].id, focus, speaker, overlay.character_id) PHẢI có định nghĩa \
tương ứng trong characters / locations (hoặc nằm trong danh sách đã biết được cung cấp).
- Shot.id: "s001", "s002", ... liên tiếp.
- title: tên phim ngắn gọn, hấp dẫn, tiếng Việt.
"""


_THAI_RULES = """\
## 0. NGÔN NGỮ — KỊCH BẢN TIẾNG THÁI (ưu tiên hơn mọi ví dụ tiếng Việt bên dưới)
The script is THAI. Keep narration / dialogue text verbatim in Thai; all on-screen text in Thai; technical fields \
(pose, descriptions) in Vietnamese; ids romanized ascii snake_case.
- lines[].text: GIỮ NGUYÊN VĂN tiếng Thái của kịch bản — không dịch, không phiên âm, không thêm dấu chấm / dấu phẩy, \
không thêm hay bớt khoảng trắng bên trong mảnh.
- Tiếng Thái không dùng dấu chấm cuối câu: câu / cụm ngăn cách bằng khoảng trắng. Mỗi shot = một cụm ngắn \
khoảng 15-45 ký tự Thái. Câu dài: cắt ở khoảng trắng giữa các cụm; chỉ khi một cụm viết liền quá dài mới cắt \
giữa cụm, và phải cắt giữa hai từ (không bao giờ tách dấu thanh / nguyên âm khỏi chữ gốc). Mảnh sau nối liền mảnh \
trước như trong kịch bản — app đọc các mảnh liền thành một câu.
- Chữ hiển thị bằng TIẾNG THÁI: subtitle (<= 40 ký tự Thái), title / subtitle của overlay (nametag, location_card, \
time_card, chapter_card "บทที่ N", rule_card "กฎข้อที่ N", chữ trong cctv / phone_chat / rule_list / poster…), \
CharacterDef.name, CharacterDef.role, LocationDef.name, Storyboard.title.
- Trường kỹ thuật VẪN VIẾT BẰNG TIẾNG VIỆT: characters[].pose ("nằm dưới đất", "quỳ sát bên X, ôm lấy X", \
"đỡ vai X"…), CharacterDef.description, LocationDef.description — app dùng từ khoá tiếng Việt để xếp người nằm, \
ôm, đỡ, đi cùng, giường… tags giữ tiếng Anh.
- id: ascii snake_case phiên âm Latin tên Thái ("สมชาย" → "somchai", "ศาลเจ้า" → "san_chao"); người kể ngôi thứ \
nhất (ฉัน / ผม) xuất hiện trong khung → id "toi".
- speaker: lời kể ngôi thứ nhất → "narrator"; thoại trong ngoặc “…” / "…" hoặc sau "พูดว่า / บอกว่า" → id nhân vật, \
bỏ ngoặc và phần dẫn.

"""

# (đoạn trong SYSTEM_PROMPT tiếng Việt, thay thế cho bản tiếng Thái)
_THAI_SUBS = (
    ("chuyển kịch bản tiếng Việt thành", "chuyển kịch bản tiếng Thái thành"),
    ("Convert the Vietnamese script", "Convert the Thai script"),
    ("(khoảng 6-16 từ)", "(khoảng 15-45 ký tự Thái)"),
    ("<= 12 từ, không ngoặc kép, viết hoa đầu câu", "<= 40 ký tự Thái, không ngoặc kép, viết bằng tiếng Thái"),
    ('title = "Chương N"', 'title = "บทที่ N"'),
    ('subtitle = "Luật số N"', 'subtitle = "กฎข้อที่ N"'),
    ("name (tên hiển thị tiếng Việt có dấu)", "name (tên hiển thị bằng tiếng Thái)"),
    ("LocationDef: name tiếng Việt", "LocationDef: name bằng tiếng Thái"),
    ("title: tên phim ngắn gọn, hấp dẫn, tiếng Việt.", "title: tên phim ngắn gọn, hấp dẫn, bằng tiếng Thái."),
)


def system_prompt(language: str | None = None) -> str:
    """Prompt hệ thống theo ngôn ngữ kịch bản. Tiếng Việt: đúng SYSTEM_PROMPT (không đổi một byte)."""
    if language != "th":
        return SYSTEM_PROMPT
    text = SYSTEM_PROMPT
    for old, new in _THAI_SUBS:
        if old not in text:
            raise RuntimeError(f"prompt tiếng Thái: không tìm thấy đoạn cần thay: {old!r}")
        text = text.replace(old, new)
    head, sep, rest = text.partition("## 1. ")
    return head + _THAI_RULES + sep + rest


def _known_characters_json(chars: Sequence[CharacterDef]) -> str:
    return json.dumps(
        [c.model_dump(include={"id", "name", "role", "gender", "age"}) for c in chars],
        ensure_ascii=False,
    )


def _known_locations_json(locs: Sequence[LocationDef]) -> str:
    return json.dumps(
        [l.model_dump(include={"id", "name", "time_of_day"}) for l in locs],
        ensure_ascii=False,
    )


def build_chunk_prompt(
    chunk_text: str,
    *,
    chunk_index: int,
    chunk_count: int,
    known_characters: Sequence[CharacterDef] = (),
    known_locations: Sequence[LocationDef] = (),
    introduced_characters: Sequence[str] = (),
    asset_characters: Sequence[str] = (),
    asset_locations: Sequence[str] = (),
    last_location: str | None = None,
    chapters_so_far: int = 0,
    rules_so_far: int = 0,
    title: str | None = None,
    language: str | None = None,
) -> str:
    """Prompt người dùng cho 1 đoạn kịch bản (chunk_index tính từ 0)."""
    chapter_word, rule_word = ("บทที่", "กฎข้อที่") if language == "th" else ("Chương", "Luật số")
    parts: list[str] = []
    if chunk_count > 1:
        parts.append(
            f"Đây là ĐOẠN {chunk_index + 1}/{chunk_count} của một kịch bản dài. "
            "Chỉ phân cảnh nội dung của đoạn này; đánh số shot bắt đầu từ s001 (sẽ được đánh số lại khi gộp)."
        )
        if title:
            parts.append(f"Tên phim đã chọn: {title!r} (giữ nguyên trong trường title).")
    if asset_characters:
        parts.append(
            "Các id asset nhân vật có sẵn (chỉ dùng cho asset_id; id/tên nhân vật vẫn thuộc câu chuyện): "
            + ", ".join(asset_characters)
        )
    if asset_locations:
        parts.append(
            "Các id nền có sẵn (chọn cho asset_id, giữ id/tên địa điểm của câu chuyện): "
            + ", ".join(asset_locations)
        )
    if known_characters:
        parts.append(
            "Nhân vật ĐÃ được định nghĩa ở các đoạn trước (dùng đúng id, có thể lặp lại định nghĩa): "
            + _known_characters_json(known_characters)
        )
    if known_locations:
        parts.append(
            "Địa điểm ĐÃ được định nghĩa ở các đoạn trước (dùng đúng id): " + _known_locations_json(known_locations)
        )
    if introduced_characters:
        parts.append(
            "Các nhân vật đã có nametag rồi, KHÔNG thêm nametag nữa: " + ", ".join(introduced_characters)
        )
    if last_location:
        parts.append(
            f"Shot cuối của đoạn trước ở địa điểm '{last_location}'. Chỉ thêm location_card nếu địa điểm đổi."
        )
    if chapters_so_far or rules_so_far:
        parts.append(
            f"Đã có {chapters_so_far} chương và {rules_so_far} luật trước đó: chương tiếp theo là "
            f"'{chapter_word} {chapters_so_far + 1}', luật tiếp theo là '{rule_word} {rules_so_far + 1}'."
        )
    parts.append("KỊCH BẢN:\n<<<\n" + chunk_text.strip() + "\n>>>")
    return "\n\n".join(parts)


def build_fix_prompt(error: str) -> str:
    return (
        "JSON vừa trả về KHÔNG hợp lệ với schema / quy tắc. Lỗi:\n"
        f"{error[:3000]}\n\n"
        "Hãy trả lại TOÀN BỘ JSON Storyboard đã sửa (chỉ JSON, không giải thích)."
    )

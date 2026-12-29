# 八字格局分析（獨立試用版）
# 算法：第八章計分法（天干5分，地支本氣年25/月100/日50/時75，藏干中餘氣各20%，
# 五行加生我明分三分一）；格局月支本氣定格；強弱印比分界加兩邊比較；
# 喜忌分析法：身弱用印喜比忌官殺同財，食傷制官有功不列忌。
import json
import streamlit as st
import sxtwl
from streamlit_js import st_js

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
STEM_EL = "木木火火土土金金水水"
HIDDEN = {"子":"癸","丑":"己癸辛","寅":"甲丙戊","卯":"乙","辰":"戊乙癸","巳":"丙戊庚",
          "午":"丁己","未":"己丁乙","申":"庚壬戊","酉":"辛","戌":"戊辛丁","亥":"壬甲"}
ELS = "木火土金水"
BRANCH_MAIN = [25, 100, 50, 75]
LU = {"甲":"寅","乙":"卯","丙":"巳","丁":"午","戊":"巳","己":"午","庚":"申","辛":"酉","壬":"亥","癸":"子"}
REN = {"甲":"卯","乙":"寅","丙":"午","丁":"巳","戊":"午","己":"巳","庚":"酉","辛":"申","壬":"子","癸":"亥"}
EL_COLOR = {"木":"#16a34a","火":"#dc2626","土":"#ca8a04","金":"#a16207","水":"#2563eb"}

def ten_god(day_stem, stem):
    de, e = STEM_EL[day_stem], STEM_EL[stem]
    same = (day_stem % 2) == (stem % 2)
    rel = (ELS.index(e) - ELS.index(de)) % 5
    return {0: "比肩" if same else "劫財", 1: "食神" if same else "傷官",
            2: "偏財" if same else "正財", 3: "七殺" if same else "正官",
            4: "偏印" if same else "正印"}[rel]

SHORT = {"比肩":"比","劫財":"劫","食神":"食","傷官":"傷","偏財":"才",
         "正財":"財","七殺":"殺","正官":"官","偏印":"梟","正印":"印"}

def pillars(y, m, d, hour, calendar="solar", leap=False):
    import datetime
    if calendar == "lunar":
        day = sxtwl.fromLunar(y, m, d, leap)
        # sxtwl 會將不存在的農曆日期（如小月三十、該年無閏月）靜默順延，
        # 必須核對回讀的農曆年月日與閏月標記，不符即視為輸入有誤。
        if (day.getLunarYear(), day.getLunarMonth(), day.getLunarDay(),
                day.isLunarLeap()) != (y, m, d, leap):
            raise ValueError("農曆日期不存在")
    else:
        datetime.date(y, m, d)  # 不存在的西曆日期（如 2 月 30 日）在此報錯
        day = sxtwl.fromSolar(y, m, d)
    yg, mg, dg = day.getYearGZ(), day.getMonthGZ(), day.getDayGZ()
    if hour >= 23:  # 晚子時換日，西曆與農曆同一處理
        nd = datetime.date(day.getSolarYear(), day.getSolarMonth(),
                           day.getSolarDay()) + datetime.timedelta(days=1)
        dg = sxtwl.fromSolar(nd.year, nd.month, nd.day).getDayGZ()
    hb = (hour + 1) // 2 % 12
    hs = (dg.tg % 5 * 2 + hb) % 10
    return [(yg.tg, yg.dz), (mg.tg, mg.dz), (dg.tg, dg.dz), (hs, hb)]

def scores(p):
    raw = {e: 0 for e in ELS}; ming = {e: 0 for e in ELS}
    for i, (s, b) in enumerate(p):
        raw[STEM_EL[s]] += 5; ming[STEM_EL[s]] += 5
        for j, h in enumerate(HIDDEN[BRANCHES[b]]):
            el = STEM_EL[STEMS.index(h)]
            pts = BRANCH_MAIN[i] if j == 0 else BRANCH_MAIN[i] * 0.2
            raw[el] += pts
            if j == 0: ming[el] += pts
    total = {}
    for e in ELS:
        gen = ELS[(ELS.index(e) - 1) % 5]
        total[e] = raw[e] + (round(ming[gen] / 3) if ming[e] > 0 else 0)
    return total

def analyse(p):
    ds = p[2][0]; de = STEM_EL[ds]; gen = ELS[(ELS.index(de) - 1) % 5]
    total = scores(p)
    yinbi = total[de] + total[gen]; other = sum(total.values()) - yinbi
    ratio = yinbi / (yinbi + other) * 100
    if yinbi <= 20: level = "極弱"
    elif ratio < 45: level = "弱"
    elif ratio < 55: level = "不弱"
    elif ratio < 65: level = "旺"
    else: level = "極旺"
    mb = BRANCHES[p[1][1]]; main = HIDDEN[mb][0]
    if mb == LU[STEMS[ds]]: pat = "建祿格"
    elif mb == REN[STEMS[ds]]: pat = "羊刃格"
    else: pat = ten_god(ds, STEMS.index(main)) + "格"
    help_els = [de, gen]; drain = [e for e in ELS if e not in help_els]
    note = ""
    if level in ("極弱", "弱"):
        yong, xi = gen, de
        ji = [ELS[(ELS.index(de) + 3) % 5], ELS[(ELS.index(de) + 2) % 5]]
        top2 = sorted(drain, key=lambda e: -total[e])[:2]
        if set(top2) != set(ji):
            shishang = ELS[(ELS.index(de) + 1) % 5]
            note = (f"說明：計分最高為{top2[0]}、{top2[1]}；"
                    f"{shishang}為食傷制官有功，故忌神取{ji[0]}、{ji[1]}。")
    elif level in ("旺", "極旺"):
        s = sorted(drain, key=lambda e: -total[e]); yong, xi = s[0], s[1]
        ji = sorted(help_els, key=lambda e: -total[e])
    else:
        order = sorted(ELS, key=lambda e: total[e])
        yong, xi, ji = order[0], order[1], [order[-1]]
    if mb in "亥子丑": tiao = "冬生寒命，喜火暖局"
    elif mb in "巳午未": tiao = "夏生炎熱，喜水潤局"
    elif mb in "寅卯辰": tiao = "春生木旺，調候次要"
    else: tiao = "秋生金旺，調候次要"
    return {"四柱": [STEMS[s] + BRANCHES[b] for s, b in p], "格局": pat, "強弱": level,
            "日主": STEMS[ds] + de, "印比%": round(ratio), "用": yong, "喜": xi,
            "忌": ji, "說明": note, "調候": tiao,
            "五行分": {k: round(v) for k, v in total.items()}, "干支": p}

def make_pdf(r):
    import io, os, urllib.request
    from PIL import Image, ImageDraw, ImageFont
    font_path = "/tmp/font.ttf"
    if not os.path.exists(font_path):
        urllib.request.urlretrieve(
            "https://github.com/googlefonts/noto-cjk/raw/main/Serif/OTF/TraditionalChinese/NotoSerifCJKtc-Regular.otf",
            font_path)
    img = Image.new("RGB", (1240, 1754), "white")
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, 0, 1240, 150], fill="#b91c1c")
    dr.text((620, 75), "八字格局分析", font=ImageFont.truetype(font_path, 64),
            fill="white", anchor="mm")
    _ds = r["干支"][2][0]
    _tg = []
    for _pi in (3, 2, 1, 0):
        _s, _b = r["干支"][_pi]
        _sg = "日主" if _pi == 2 else SHORT[ten_god(_ds, _s)]
        _hid = "、".join(f"{h}·{SHORT[ten_god(_ds, STEMS.index(h))]}"
                          for h in HIDDEN[BRANCHES[_b]])
        _tg.append(f"{r['四柱'][_pi]}（{_sg}）藏 {_hid}")
    lines = ["　".join(reversed(r["四柱"])), "；".join(_tg), "",
             f"格局：{r['格局']}",
             f"日主：{r['日主']}　身強弱：{r['強弱']}（印比 {r['印比%']}%）",
             f"用神：{r['用']}　喜神：{r['喜']}　忌神：{'、'.join(r['忌'])}"]
    if r["說明"]: lines.append(r["說明"])
    lines += [f"調候：{r['調候']}", "", "五行分數"]
    lines += [f"{e} {r['五行分'][e]}" for e in ELS]
    y = 230
    for ln in lines:
        dr.text((90, y), ln, font=ImageFont.truetype(font_path, 42), fill="#111111")
        y += 78
    buf = io.BytesIO(); img.save(buf, "PDF")
    return buf.getvalue()

st.set_page_config(page_title="八字格局分析", page_icon="🧭")
st.markdown("<h2 style='text-align:center;color:#b91c1c'>八字格局分析</h2>",
            unsafe_allow_html=True)
st.caption("輸入出生資料或直接輸入八字，查看格局、身強弱與喜用忌神")
st.markdown("""<style>
[data-testid="stHorizontalBlock"]{flex-wrap:nowrap !important;gap:8px !important}
[data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{min-width:0 !important;flex:1 1 0 !important}
</style>""", unsafe_allow_html=True)
# 點入輸入格自動全選原有內容，打字即覆蓋，唔使逐字刪除
try:
    st_js("""
    const doc = window.parent.document;
    if (!doc.__gejuSelectAll) {
      doc.__gejuSelectAll = true;
      doc.addEventListener('focusin', function(e) {
        if (e.target && e.target.tagName === 'INPUT' && e.target.type === 'text') {
          setTimeout(function(){ e.target.select(); }, 50);
        }
      });
    }
    return true;
    """, key="js_select_all")
except Exception:
    pass

if "result" not in st.session_state:
    st.session_state.result = None
if "saved" not in st.session_state:
    st.session_state.saved = {}
    try:
        _res = st_js("return JSON.stringify({v: localStorage.getItem('bazi_geju_input')});",
                     key="ls_load_geju")
        if _res and _res.get("v"):
            st.session_state.saved = json.loads(_res["v"])
    except Exception:
        pass
_saved = st.session_state.saved

if st.session_state.result is None:
    _modes = ["西曆", "農曆", "直接入八字"]
    mode = st.radio("輸入方式", _modes, horizontal=True, label_visibility="collapsed",
                    index=_modes.index(_saved.get("mode", "西曆"))
                    if _saved.get("mode") in _modes else 0)
    gender = st.radio("性別", ["男", "女"], horizontal=True, label_visibility="collapsed",
                      index=1 if _saved.get("gender") == "女" else 0)
    with st.form("input_form"):
        if mode == "直接入八字":
            cols = st.columns(4)
            chars = []
            for i, label in enumerate(["年柱", "月柱", "日柱", "時柱"]):
                with cols[i]:
                    _sc = _saved.get("chars", [[0, 0]] * 4)
                    s = st.selectbox(label + "天干", list(STEMS), key=f"s{i}",
                                     index=_sc[i][0])
                    b = st.selectbox(label + "地支", list(BRANCHES), key=f"b{i}",
                                     index=_sc[i][1])
                    chars.append((STEMS.index(s), BRANCHES.index(b)))
            leap = False
        else:
            c1, c2, c3 = st.columns([2, 1, 1])
            y = c1.text_input("年", value=str(_saved.get("y", "1990")))
            m = c2.text_input("月", value=str(_saved.get("m", "1")))
            d = c3.text_input("日", value=str(_saved.get("d", "1")))
            c4, c5 = st.columns(2)
            hour = c4.selectbox("時", list(range(24)),
                                index=int(_saved.get("hour", 12)))
            minute = c5.selectbox("分", list(range(60)),
                                  index=int(_saved.get("minute", 0)))
            leap = (st.checkbox("閏月", value=bool(_saved.get("leap", False)))
                    if mode == "農曆" else False)
        submitted = st.form_submit_button("排盤分析", type="primary",
                                          use_container_width=True)
    if submitted:
        try:
            if mode == "直接入八字":
                if any(s % 2 != b % 2 for s, b in chars):
                    raise ValueError("干支組合不存在")
                p = chars
            else:
                p = pillars(int(y), int(m), int(d), int(hour),
                            "lunar" if mode == "農曆" else "solar", leap)
            _payload = {"mode": mode, "gender": gender}
            if mode == "直接入八字":
                _payload["chars"] = [list(c) for c in chars]
            else:
                _payload.update({"y": y, "m": m, "d": d, "hour": int(hour),
                                 "minute": int(minute), "leap": bool(leap)})
            st.session_state.saved = _payload
            try:
                st_js(f"localStorage.setItem('bazi_geju_input', "
                      f"{json.dumps(json.dumps(_payload))}); return true;",
                      key="ls_save_geju")
            except Exception:
                pass
            st.session_state.result = analyse(p)
            st.rerun()
        except Exception:
            st.error("輸入有誤，請檢查八字干支組合。" if mode == "直接入八字"
                     else "輸入有誤，請檢查出生年月日。")
else:
    r = st.session_state.result
    _ds = r["干支"][2][0]
    _cells = ""
    for _i, (label, gz) in enumerate(zip(["時柱", "日柱", "月柱", "年柱"],
                                         reversed(r["四柱"]))):
        _pi = 3 - _i
        _s, _b = r["干支"][_pi]
        _sg = "日主" if label == "日柱" else SHORT[ten_god(_ds, _s)]
        _bg = SHORT[ten_god(_ds, STEMS.index(HIDDEN[BRANCHES[_b]][0]))]
        _hid = "<br>".join(
            f"{h}·{SHORT[ten_god(_ds, STEMS.index(h))]}"
            for h in HIDDEN[BRANCHES[_b]])
        stem_color = "#b91c1c" if label == "日柱" else "inherit"
        _cells += (
            f"<div style='flex:1;text-align:center'>"
            f"<div style='font-size:12px;color:#888'>{label}</div>"
            f"<div style='position:relative;line-height:42px'>"
            f"<span style='position:absolute;right:calc(50% + 22px);top:50%;"
            f"transform:translateY(-50%);font-size:12px;color:#888;white-space:nowrap'>{_sg}</span>"
            f"<span style='font-size:30px;font-weight:700;color:{stem_color}'>{gz[0]}</span></div>"
            f"<div style='position:relative;line-height:42px'>"
            f"<span style='position:absolute;right:calc(50% + 22px);top:50%;"
            f"transform:translateY(-50%);font-size:12px;color:#888'>{_bg}</span>"
            f"<span style='font-size:30px;font-weight:700'>{gz[1]}</span></div>"
            f"<div style='font-size:12px;color:#888;margin-top:4px;line-height:1.7'>{_hid}</div>"
            f"</div>")
    st.markdown(f"<div style='display:flex;flex-wrap:nowrap;gap:4px'>{_cells}</div>",
                unsafe_allow_html=True)
    st.divider()
    st.markdown(f"格局：**{r['格局']}**")
    st.markdown(f"日主：**{r['日主']}**　身強弱：**{r['強弱']}**（印比 {r['印比%']}%）")
    st.markdown(f"用神：**{r['用']}**　喜神：**{r['喜']}**　忌神：**{'、'.join(r['忌'])}**")
    if r["說明"]:
        st.caption(r["說明"])
    st.markdown(f"調候：{r['調候']}")
    st.divider()
    st.caption("五行分數")
    mx = max(r["五行分"].values()) or 1
    for e in ELS:
        v = r["五行分"][e]
        st.markdown(
            f"<div style='display:flex;align-items:center;gap:8px;margin:6px 0'>"
            f"<span style='width:56px;white-space:nowrap'>{e} {v}</span>"
            f"<span style='height:9px;width:{v/mx*72:.0f}%;background:{EL_COLOR[e]};"
            f"border-radius:5px'></span></div>", unsafe_allow_html=True)
    st.caption("權重（測試用）：天干每字 5 分；地支本氣年 25、月 100、日 50、時 75 分，"
               "藏干中氣、餘氣各為本氣 20%；五行總分再加生我五行明分的三分一"
               "（明分＝天干＋地支本氣，無明分不受生）。")
    st.download_button("下載 PDF", make_pdf(r), file_name="bazi-geju.pdf",
                       mime="application/pdf", type="primary", use_container_width=True)
    if st.button("返回主頁", type="primary", use_container_width=True):
        st.session_state.result = None
        st.rerun()

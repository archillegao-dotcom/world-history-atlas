"""对得上的小岛轮廓，以及有条约的移交。没有轮廓的不画。

用法：WHA_PORT=8792 python3 tools/accept/next_batch13.py
"""
import json, os, sys, urllib.parse, urllib.request

B = f"http://127.0.0.1:{os.environ.get('WHA_PORT', '8792')}"
fails = []


def get(path, **kw):
    return json.load(urllib.request.urlopen(B + path + "?" + urllib.parse.urlencode(kw), timeout=300))


def check(label, cond, got):
    print(("PASS " if cond else "FAIL ") + label + " | " + str(got)[:220])
    if not cond:
        fails.append(label)


def hit(date, lat, lon):
    return get("/api/layers/status_layers", date=date, lat=lat, lon=lon, rows=1)["hits"]


def area(date, name):
    return get("/api/layers/status_layers", date=date, area=name, rows=1)["area"]


def feats(date):
    return get("/api/layers/status_layers", date=date)["items"]


def text(rs):
    return " ".join((r.get("party") or {}).get("zh", "") + " " + (r.get("text") or "") for r in rs)


def plain(date, name):
    a = area(date, name)
    return a, text(a["rows"])


a, t = plain("2001-03-16", "hawar")
check("哈瓦尔画出且判给巴林", a["probe"] is not None and "巴林" in t and "贾南" in t, t[:140])
check("2001-03-15 哈瓦尔仍有卡塔尔虚线", "卡塔尔" in text(area("2001-03-15", "hawar")["rows"]), "q")

a, t = plain("1985-05-02", "beagle_islands")
check("1985-05-02 三岛归智利", a["probe"] is not None and "智利" in t and "海域线不画" in t, t[:160])
check("1985-05-01 三岛仍是阿根廷声索", "阿根廷" in text(area("1985-05-01", "beagle_islands")["rows"]), "ar")
check("纳瓦里诺不在三岛里", not any(x["id"] == "beagle_islands" for x in hit("1985-05-02", -55.114, -67.618)), "nav")

a, t = plain("1998-10-09", "hanish")
check("祖盖尔哈尼什判给也门", a["probe"] is not None and "也门" in t and "厄立特里亚" in t, t[:160])
check("裁决前一天仍有厄立特里亚声索", "厄立特里亚" in text(area("1998-10-08", "hanish")["rows"]), "er")

a, t = plain("1971-11-30", "abu_musa")
check("阿布穆萨不整岛填色", a["probe"] is not None and "不填色" in t and not any(i["id"] == "abu_musa-control" for i in feats("1971-11-30")), t[:140])
check("1971-12-02 阿联酋也声索阿布穆萨", "阿拉伯联合酋长国" in text(area("1971-12-02", "abu_musa")["rows"]), "ae")

a, t = plain("1971-11-30", "greater_tunb")
check("大通布从登陆日起记伊朗", a["probe"] is not None and "伊朗" in t, t[:120])
a, t = plain("1971-11-30", "lesser_tunb")
check("小通布不画", a["probe"] is None and "不画" in t and "伊朗" in t, t[:100])

a, t = plain("2008-10-13", "heixiazi")
check("揭幕前一天黑瞎子岛还不写成已经换防", a["probe"] is None and "不画" in t and "还不是界桩" in t, t[:140])
_, t = plain("2008-10-14", "heixiazi")
check("2008-10-14 黑瞎子岛按线执勤且不整岛填色", "2008-10-14" in t and "不把整岛" in t, t[:160])

a, t = plain("1995-09-11", "cn_kz_border")
check("中哈界线不画", a["probe"] is None and "不画" in t and "还没定" in t, t[:120])
a, t = plain("1999-08-26", "cn_kg_border")
check("中吉补充协定不画", a["probe"] is None and "不画" in t and "待考" in t, t[:100])
a, t = plain("2010-04-27", "cn_tj_border")
check("中塔勘界议定书不画", a["probe"] is None and "不画" in t, t[:100])

a, t = plain("2018-10-01", "bolivia_sea")
check("玻利维亚出海口没有判出走廊", a["probe"] is None and "不画" in t and "法律义务" in t, t[:140])
a, t = plain("1998-10-26", "tiwinza")
check("蒂温萨主权仍是秘鲁", a["probe"] is None and "秘鲁" in t and "不是主权" in t and "不画" in t, t[:140])

print(f"FAILS {len(fails)}")
for f in fails:
    print(" -", f)
sys.exit(1 if fails else 0)

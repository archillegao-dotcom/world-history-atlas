"""黄岩岛、索马里兰、关塔那摩、比尔泰维勒、查戈斯、南巴塔哥尼亚冰原、休达与梅利利亚。

用法：WHA_PORT=8792 python3 tools/accept/next_batch11.py
"""
import json, os, sys, urllib.parse, urllib.request

B = f"http://127.0.0.1:{os.environ.get('WHA_PORT', '8792')}"
fails = []


def get(path, **kw):
    return json.load(urllib.request.urlopen(B + path + "?" + urllib.parse.urlencode(kw), timeout=300))


def check(label, cond, got):
    print(("PASS " if cond else "FAIL ") + label + " | " + str(got)[:260])
    if not cond:
        fails.append(label)


def hit(date, lat, lon):
    return get("/api/layers/status_layers", date=date, lat=lat, lon=lon, rows=1)["hits"]


def area(date, name):
    return get("/api/layers/status_layers", date=date, area=name, rows=1)["area"]


def feats(date):
    return get("/api/layers/status_layers", date=date)["items"]


def rows(hits, aid, role):
    h = next(x for x in hits if x["id"] == aid)
    return [r for r in h["rows"] if r["role"] == role]


def text(rs):
    return " ".join((r.get("party") or {}).get("zh", "") + " " + r.get("text", "") for r in rs)


def ids(date, prefix):
    return [i["id"] for i in feats(date) if i["id"].startswith(prefix)]


check("2012-04-07 黄岩岛这一层还没开始", area("2012-04-07", "scarborough")["rows"] == [], "before")
h = hit("2012-06-15", 15.15, 117.75)
check("2012-06-15 黄岩岛还不填成中国", "不把礁石填成一方" in text(rows(h, "scarborough", "control")), text(rows(h, "scarborough", "control")))
h = hit("2012-06-16", 15.15, 117.75)
check("2012-06-16 黄岩岛实控中国、菲律宾声索不是实控", "中华人民共和国" in text(rows(h, "scarborough", "control")) and "不是主权" in text(rows(h, "scarborough", "control")) and "菲律宾" in text(rows(h, "scarborough", "claim")), text(rows(h, "scarborough", "claim")))
h = hit("2016-07-12", 15.15, 117.75)
check("2016-07-12 仲裁不决定主权", "不决定黄岩岛的主权" in text(rows(h, "scarborough", "recognition")), text(rows(h, "scarborough", "recognition")))

sl = area("2010-06-01", "somaliland")
check("2010 索马里兰不整片填色且索马里仍声索", sl["rows"] and "不填色" in text(sl["rows"]) and "索马里" in text(sl["rows"]) and "somaliland-control" not in ids("2010-06-01", "somaliland"), text(sl["rows"])[:180])
check("2010 哈尔格萨落在索马里兰轮廓", any(x["id"] == "somaliland" for x in hit("2010-06-01", 9.56, 44.065)), "hargeisa")

h = hit("1950-06-01", 19.935, -75.204)
check("1950 关塔那摩实控美国、古巴主权不是美国主权", "美国" in text(rows(h, "guantanamo", "control")) and "不是割让" in text(rows(h, "guantanamo", "control")) and "古巴" in text(rows(h, "guantanamo", "claim")), text(rows(h, "guantanamo", "claim")))
check("1903-02-22 关塔那摩还没开始", area("1903-02-22", "guantanamo")["rows"] == [], "before")

bt = area("2000-06-01", "bir_tawil")
check("比尔泰维勒两边都不声索且不填", "不声索" in text(bt["rows"]) and "bir_tawil-control" not in ids("2000-06-01", "bir_tawil"), text(bt["rows"])[:160])
check("哈拉伊卜不落入比尔泰维勒", not any(x["id"] == "bir_tawil" for x in hit("2000-06-01", 22.2, 36.5)), "halaib")

h = hit("2020-06-01", -7.356, 72.435)
check("2020 迪戈加西亚实控英国、毛里求斯声索不是实控、决议不是移交", "英国" in text(rows(h, "chagos", "control")) and "毛里求斯" in text(rows(h, "chagos", "claim")) and "不是实控" in text(rows(h, "chagos", "claim")) and "73/295" in text(rows(h, "chagos", "recognition")) and "2025-05-22" not in text(rows(h, "chagos", "recognition")), text(rows(h, "chagos", "recognition"))[:200])
h = hit("2025-05-22", -7.356, 72.435)
check("2025-05-22 查戈斯协定尚未生效、实控仍是英国", "尚未生效" in text(rows(h, "chagos", "control")) and "英国" in text(rows(h, "chagos", "control")) and "尚未生效" in text(rows(h, "chagos", "recognition")), text(rows(h, "chagos", "recognition"))[:200])

check("2000 冰原点落在未定段", any(x["id"] == "patagonian_ice" for x in hit("2000-06-01", -49.519, -73.315)), "ice")
ice = area("2000-06-01", "patagonian_ice")
check("冰原不填且阿根廷智利都声索", "不填色" in text(ice["rows"]) and "阿根廷" in text(ice["rows"]) and "智利" in text(ice["rows"]) and "patagonian_ice-control" not in ids("2000-06-01", "patagonian"), text(ice["rows"])[:160])

check("1956-03-01 休达这一层还没开始", not any(x["id"] == "ceuta_melilla" for x in hit("1956-03-01", 35.889, -5.321)), "before")
h = hit("2000-06-01", 35.889, -5.321)
check("2000 休达实控西班牙、摩洛哥声索不是实控", "西班牙" in text(rows(h, "ceuta_melilla", "control")) and "摩洛哥" in text(rows(h, "ceuta_melilla", "claim")) and "不是实控" in text(rows(h, "ceuta_melilla", "claim")), text(rows(h, "ceuta_melilla", "claim")))
h = hit("2000-06-01", 35.292, -2.938)
check("2000 梅利利亚同一层", any(x["id"] == "ceuta_melilla" for x in h), [x["id"] for x in h])

es = area("2000-06-01", "essequibo")
check("2000 埃塞奎博不画、圭亚那管治、委内瑞拉声索", es["probe"] is None and "圭亚那" in text(es["rows"]) and "委内瑞拉" in text(es["rows"]) and "不画" in text(es["rows"]) and not any(i["area"] == "essequibo" for i in feats("2000-06-01")), text(es["rows"])[:180])
check("2023-12-03 公投不是边界条约", "不是国际边界条约" in text(area("2023-12-03", "essequibo")["rows"]), text(area("2023-12-03", "essequibo")["rows"])[:180])
check("2012-11-18 巴霍努埃沃还没有哥伦比亚实控", "哥伦比亚" not in text([r for r in area("2012-11-18", "bajo_nuevo")["rows"] if r["role"]=="control"]), text(area("2012-11-18", "bajo_nuevo")["rows"])[:120])
check("判决日巴霍努埃沃写第103段和哥伦比亚", "第 103 段" in text(area("2012-11-19", "bajo_nuevo")["rows"]) and "哥伦比亚" in text(area("2012-11-19", "bajo_nuevo")["rows"]), text(area("2012-11-19", "bajo_nuevo")["rows"])[:180])
check("判决日塞拉尼亚写第251段", "第 251 段" in text(area("2012-11-19", "serranilla")["rows"]), text(area("2012-11-19", "serranilla")["rows"])[:160])
h = hit("2000-06-01", 17.25, -88.77)
check("2000 贝尔莫潘不另铺实控、危地马拉声索不是1859年线", any(x["id"] == "belize" for x in h) and "不另铺" in text(rows(h, "belize", "control")) and "不是 1859 年的线" in text(rows(h, "belize", "claim")) and "belize-control" not in ids("2000-06-01", "belize"), text(rows(h, "belize", "claim"))[:160])
check("1991-09-10 危地马拉还没建交", "还没有承认" in text(area("1991-09-10", "belize")["rows"]), text(area("1991-09-10", "belize")["rows"])[:120])
check("1991-09-11 承认独立不是接受边界", "不是接受今天的边界" in text(area("1991-09-11", "belize")["rows"]), text(area("1991-09-11", "belize")["rows"])[:160])
check("2019-06-07 伯利兹案还没有判决", "还没有判决" in text(area("2019-06-07", "belize")["rows"]), text(area("2019-06-07", "belize")["rows"])[:180])
check("危地马拉城不落入伯利兹", not any(x["id"] == "belize" for x in hit("2000-06-01", 14.63, -90.51)), "guatemala city")

print(f"FAILS {len(fails)}")
for f in fails:
    print(" -", f)
sys.exit(1 if fails else 0)

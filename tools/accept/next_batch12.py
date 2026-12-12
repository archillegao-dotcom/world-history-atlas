"""国际法院/仲裁领土案，以及南极主张扇区。没有轮廓的不画。

用法：WHA_PORT=8792 python3 tools/accept/next_batch12.py
"""
import json, os, sys, urllib.parse, urllib.request

B = f"http://127.0.0.1:{os.environ.get('WHA_PORT', '8792')}"
fails = []


def get(path, **kw):
    return json.load(urllib.request.urlopen(B + path + "?" + urllib.parse.urlencode(kw), timeout=300))


def check(label, cond, got):
    print(("PASS " if cond else "FAIL ") + label + " | " + str(got)[:240])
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


a, t = plain("2008-05-23", "pedra_branca")
check("白礁不画且三国结果分开", a["probe"] is None and "新加坡" in t and "马来西亚" in t and "南礁" in t and "不画" in t and not any(i["area"] == "pedra_branca" for i in feats("2008-05-23")), t[:180])

a, t = plain("2002-12-17", "ligitan_sipadan")
check("利吉丹西巴丹判给马来西亚且不画", a["probe"] is None and "马来西亚" in t and "不画" in t and "不是周围海域" in t, t[:160])

a, t = plain("2002-10-11", "bakassi")
check("判决次日贝巴西实控仍是尼日利亚、主权是喀麦隆", a["probe"] is None and "尼日利亚" in t and "喀麦隆" in t and "不画" in t, t[:180])
_, t = plain("2008-08-14", "bakassi")
check("2008-08-14 贝巴西实控改为喀麦隆", "喀麦隆" in t and "2008-08-14" in t, t[:160])

_, t = plain("1989-03-14", "taba")
check("1989-03-14 塔巴仍是以色列", "以色列" in t and "不画" in t, t[:120])
_, t = plain("1989-03-15", "taba")
check("1989-03-15 塔巴交给埃及", "埃及" in t and "1989-03-15" in t, t[:120])

_, t = plain("2013-11-11", "preah_vihear")
check("2013 柏威夏海角属于柬埔寨且不画", "柬埔寨" in t and "整个海角" in t and "不画" in t, t[:160])

_, t = plain("1994-05-29", "aouzou")
check("撤出前一天奥祖仍记利比亚", "利比亚" in t and "不画" in t, t[:120])
_, t = plain("1994-05-30", "aouzou")
check("1994-05-30 奥祖记乍得", "乍得" in t and "1994-05-30" in t, t[:140])

a, t = plain("1999-12-13", "kasikili")
check("卡西基利判给博茨瓦纳且不画", a["probe"] is None and "博茨瓦纳" in t and "不画" in t, t[:140])

h = hit("1950-06-01", -82.721, -38.399)
ht = " ".join(text(x["rows"]) for x in h)
check("1950 英国扇区还没有条约第四条", any(x["id"] == "ant_uk" for x in h) and "还没生效" in ht and "第四条" not in ht, ht[:160])
h = hit("1961-06-23", -82.721, -38.399)
ht = " ".join(text(x["rows"]) for x in h)
ids = [x["id"] for x in h]
check("1961-06-23 重叠处有英国和阿根廷且写第四条", "ant_uk" in ids and "ant_ar" in ids and "第四条" in ht and "不填色" in ht, ids)
check("1961 南极主张是虚线不是填色", any(i["id"] == "ant_uk-claim" for i in feats("1961-06-23")) and not any(i["id"].startswith("ant_") and i["draw"] == "fill" for i in feats("1961-06-23")), "dash")
check("玛丽伯德地不落入七国扇区", hit("1961-06-23", -80, -120) == [], "byrd")
check("1930 阿黛利地还没按经度画出", not any(x["id"] == "ant_fr" for x in hit("1930-06-01", -78.4, 139)), "fr")
check("1940 阿黛利地已是法国主张", any(x["id"] == "ant_fr" for x in hit("1940-06-01", -78.4, 139)), "fr2")
pen = [x["id"] for x in hit("1961-06-23", -70, -64)]
check("南极半岛重叠三国", set(pen) >= {"ant_uk", "ant_ar", "ant_cl"}, pen)
check("福克兰层同时写出马尔维纳斯", "马尔维纳斯" in area("1982-06-14", "falklands")["name_zh"], area("1982-06-14", "falklands")["name_zh"])
h = hit("1950-06-01", -82.721, -38.399)
ht = " ".join(text(x["rows"]) for x in h)
check("1950 英国扇区还不写 1962 年枢密院令", "1962" not in ht and "敕令" in ht, ht[:160])

a, t = plain("1953-11-17", "minquiers_ecrehos")
check("曼基埃和埃克勒奥判给英国且不画", a["probe"] is None and "英国" in t and "不画" in t and "法国" in t, t[:140])
a, t = plain("1959-06-20", "baarle_plots")
check("巴勒两块地判给比利时且不画", a["probe"] is None and "比利时" in t and "不画" in t and "飞地" in t, t[:140])
a, t = plain("2001-03-16", "qatar_bahrain_land")
check("祖巴拉和贾南仍不画且海域不在这层", a["probe"] is None and "卡塔尔" in t and "不画" in t and "海域" in t, t[:180])
a, t = plain("1992-09-11", "fonseca_islands")
check("丰塞卡三岛分开且陆界不画", a["probe"] is None and "洪都拉斯" in t and "萨尔瓦多" in t and "陆界" in t and "不画" in t, t[:180])
a, t = plain("1986-12-22", "burkina_mali_frontier")
check("布基纳法索马里陆界只写走向不画", a["probe"] is None and "不画" in t and "待考" in t and "尼日尔" in t, t[:160])
a, t = plain("1928-04-04", "palmas")
check("帕尔马斯岛判给荷兰并画出小岛", a["probe"] is not None and "荷兰" in t and "美国" in t, t[:140])
_, t = plain("1949-12-28", "palmas")
check("1949-12-28 起帕尔马斯不再填荷兰", "不再填荷兰" not in t and "荷兰" not in t.split("美国")[0], t[:120])
a, t = plain("1931-01-28", "clipperton")
check("克利珀顿岛判给法国并画出该岛", a["probe"] is not None and "法国" in t and "墨西哥" in t, t[:120])
a, t = plain("1933-04-05", "eastern_greenland")
check("东格陵兰判给丹麦且不另铺", a["probe"] is None and "丹麦" in t and "不画" in t and "待考" in t, t[:140])
a, t = plain("1993-05-27", "umm_qasr")
check("乌卡沙商港仍是伊拉克且没有写成返还", a["probe"] is None and "伊拉克" in t and "没有返还" in t and "不是把领土" in t, t[:180])

print(f"FAILS {len(fails)}")
for f in fails:
    print(" -", f)
sys.exit(1 if fails else 0)

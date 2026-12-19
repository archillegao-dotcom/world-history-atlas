"""中东、非洲、南亚：实控 / 声索 / 承认按日期分开。

不改克里米亚那一批的断言。缺几何的不画。实控不等于法理归属。
用法：WHA_PORT=8792 python3 tools/accept/status_mea.py
"""
import json
import os
import sys
import urllib.parse
import urllib.request

B = f"http://127.0.0.1:{os.environ.get('WHA_PORT', '8792')}"
fails = []


def get(path, **kw):
    return json.load(urllib.request.urlopen(B + path + "?" + urllib.parse.urlencode(kw), timeout=300))


def check(label, cond, got):
    print(("PASS " if cond else "FAIL ") + label + " | " + str(got)[:300])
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
    return " ".join((r.get("party") or {}).get("zh", "") + " " + (r.get("text") or "") for r in rs)


def ids_of(date, aid):
    return [i["id"] for i in feats(date) if i["area"] == aid]


# 索马里兰：五天独立、合并、1991 事实控制、2025-12-26 才有以色列承认
h = hit("1960-06-28", 9.56, 44.065)
c, cl, rec = text(rows(h, "somaliland", "control")), text(rows(h, "somaliland", "claim")), text(rows(h, "somaliland", "recognition"))
check("1960-06-28 索马里兰是独立的五天", "索马里兰国" in c and "1991" not in c, c)
check("1960-06-28 承认国数待考", "待考" in rec and "以色列" not in rec, rec)
check("1960-06-28 不填色", "somaliland-control" not in ids_of("1960-06-28", "somaliland"), ids_of("1960-06-28", "somaliland"))

h = hit("1960-07-02", 9.56, 44.065)
c = text(rows(h, "somaliland", "control"))
check("1960-07-02 已并入索马里", "索马里共和国" in c and "索马里兰国" not in c, c)

h = hit("1991-05-17", 9.56, 44.065)
c = text(rows(h, "somaliland", "control"))
check("1991-05-17 还没有布尔奥大会后的事实共和国", "索马里共和国" in c and "布尔奥" not in c, c)

h = hit("2000-06-01", 9.56, 44.065)
c, cl, rec = text(rows(h, "somaliland", "control")), text(rows(h, "somaliland", "claim")), text(rows(h, "somaliland", "recognition"))
check("2000 实控是索马里兰且大致", "索马里兰" in c and "大致" in c, c)
check("2000 声索仍有索马里", "索马里" in cl and "索马里兰" in cl, cl)
check("2000 没有联合国会员承认", "没有联合国会员" in rec and "以色列" not in rec, rec)
ids = ids_of("2000-06-01", "somaliland")
check("2000 有填色也有声索虚线", "somaliland-control" in ids and "somaliland-claim" in ids, ids)
check("2000 摩加迪沙不是索马里兰", hit("2000-06-01", 2.046, 45.318) == [] or all(x["id"] != "somaliland" for x in hit("2000-06-01", 2.046, 45.318)), "mog")

h = hit("2025-12-25", 9.56, 44.065)
check("2025-12-25 还没有以色列承认", "以色列" not in text(rows(h, "somaliland", "recognition")), text(rows(h, "somaliland", "recognition"))[:180])
h = hit("2025-12-26", 9.56, 44.065)
rec = text(rows(h, "somaliland", "recognition"))
check("2025-12-26 以色列承认但不是联合国会籍", "以色列" in rec and "不是联合国会籍" in rec and "索马里兰" in text(rows(h, "somaliland", "control")), rec[:220])

# 厄立特里亚：联邦、取消日不择一、1991 事实管治、1993-05-24 独立还不是会员
h = hit("1960-06-01", 15.322, 38.925)
c, cl = text(rows(h, "eritrea_pre1993", "control")), text(rows(h, "eritrea_pre1993", "claim"))
check("1960 厄立特里亚是联邦不是普通省", "联邦" in c and "普通" in c and "埃塞俄比亚" in cl, c + " || " + cl)
check("1960 厄立特里亚有填色", "eritrea_pre1993-control" in ids_of("1960-06-01", "eritrea_pre1993"), ids_of("1960-06-01", "eritrea_pre1993"))
check("1960 亚的斯亚贝巴不是这层", all(x["id"] != "eritrea_pre1993" for x in hit("1960-06-01", 9.03, 38.747)), "addis")

h = hit("1962-11-14", 15.322, 38.925)
c = text(rows(h, "eritrea_pre1993", "control"))
check("1962-11-14 取消自治的日子不择一且不填色", "不择一" in c and "eritrea_pre1993-control" not in ids_of("1962-11-14", "eritrea_pre1993"), c)

h = hit("1988-06-01", 15.322, 38.925)
c = text(rows(h, "eritrea_pre1993", "control"))
check("1988 不把国境填成某一方全部占有", "不把今国境填成" in c and "eritrea_pre1993-control" not in ids_of("1988-06-01", "eritrea_pre1993"), c)

h = hit("1992-06-01", 15.322, 38.925)
c, rec = text(rows(h, "eritrea_pre1993", "control")), text(rows(h, "eritrea_pre1993", "recognition"))
check("1992 是解放阵线事实管治", "人民解放阵线" in c and "不是已经加入联合国" in c, c)
check("1992 还不是会员", "不是联合国会员" in rec, rec)

h = hit("1993-05-24", 15.322, 38.925)
rec = text(rows(h, "eritrea_pre1993", "recognition"))
check("1993-05-24 独立但 28 日才入联", "1993-05-24" in rec and "还不是会员" in rec and "eritrea_pre1993-control" not in ids_of("1993-05-24", "eritrea_pre1993"), rec[:200])
h = hit("1993-05-28", 15.322, 38.925)
check("1993-05-28 写 47/230", "47/230" in text(rows(h, "eritrea_pre1993", "recognition")), text(rows(h, "eritrea_pre1993", "recognition"))[:160])

# 没有几何的：比夫拉、阿卜耶伊、哈拉伊卜、黎巴嫩、叙利亚、锡亚琴、飞地、奥加登、奥祖、哈塔伊
b = area("1968-06-01", "biafra")
bt = text(b["rows"])
check("1968 比夫拉不画，四国承认，海地不写成已核实", b["probe"] is None and "不画" in bt and "坦桑尼亚" in bt and "不把它算成已核实" in bt and not any(i["area"] == "biafra" for i in feats("1968-06-01")), bt[:200])
check("1970-01-15 比夫拉投降", "投降" in text(area("1970-01-15", "biafra")["rows"]), text(area("1970-01-15", "biafra")["rows"])[:120])

ab = area("2011-06-01", "abyei")
abt = text(ab["rows"])
check("2011-06 阿卜耶伊只画北界、不成面，苏丹军队在镇上，1990 号决议还没写", ab["probe"] is not None and "不闭合成面" in abt and "10°10" in abt and "苏丹武装部队" in abt and "1990" not in abt and "2009-07-22" in abt and "abyei-claim" in ids_of("2011-06-01", "abyei") and "abyei-control" not in ids_of("2011-06-01", "abyei"), abt[:220])
check("2009-07-21 阿卜耶伊北界还没画", "abyei-claim" not in ids_of("2009-07-21", "abyei"), ids_of("2009-07-21", "abyei"))
check("阿卜耶伊镇不落在北界上", all(x["id"] != "abyei" for x in hit("2011-06-01", 9.59, 28.43)), "abyei town")
check("2011-07 阿卜耶伊写 1990 且没有并进南苏丹", "1990" in text(area("2011-07-01", "abyei")["rows"]) and "没有把阿卜耶伊带进南苏丹" in text(area("2011-07-01", "abyei")["rows"]), "abyei jul")
check("朱巴不是阿卜耶伊层", all(x["id"] != "abyei" for x in hit("2011-06-01", 4.859, 31.582)), "juba")

ha = area("2000-06-01", "halaib")
hat = text(ha["rows"])
check("2000 哈拉伊卜有大致虚线、不填实控", ha["probe"] is not None and "1899" in hat and "1902" in hat and "大致" in hat and "不填实控" in hat, hat[:220])
check("2000 哈拉伊卜只有声索虚线", ids_of("2000-06-01", "halaib") == ["halaib-claim"], ids_of("2000-06-01", "halaib"))
check("2000 三角区内点能点到，开罗点不到", any(x["id"] == "halaib" for x in hit("2000-06-01", 22.22, 36.63)) and all(x["id"] != "halaib" for x in hit("2000-06-01", 30.04, 31.24)), "hit")
check("1902-11-03 三角区虚线还没开始", "halaib-claim" not in ids_of("1902-11-03", "halaib"), ids_of("1902-11-03", "halaib"))

# 南苏丹：自治不等于独立
h = hit("1980-06-01", 4.859, 31.582)
c, cl = text(rows(h, "south_sudan_pre2011", "control")), text(rows(h, "south_sudan_pre2011", "claim"))
check("1980 南方自治仍属苏丹", "南方自治区" in c and "不是独立国家" in c and "苏丹" in cl, c[:180])
check("1980 喀土穆不是南苏丹层", all(x["id"] != "south_sudan_pre2011" for x in hit("1980-06-01", 15.5, 32.56)), "kht")
h = hit("1990-06-01", 4.859, 31.582)
check("1990 南方内战不填色", "不填色" in text(rows(h, "south_sudan_pre2011", "control")) and "south_sudan_pre2011-control" not in ids_of("1990-06-01", "south_sudan_pre2011"), text(rows(h, "south_sudan_pre2011", "control"))[:160])
h = hit("2011-07-08", 4.859, 31.582)
check("2011-07-08 还是南方政府", "苏丹南方政府" in text(rows(h, "south_sudan_pre2011", "control")), text(rows(h, "south_sudan_pre2011", "control"))[:120])
h = hit("2011-07-09", 4.859, 31.582)
check("2011-07-09 独立还不是会员", "还不是会员" in text(rows(h, "south_sudan_pre2011", "recognition")) and "south_sudan_pre2011-control" not in ids_of("2011-07-09", "south_sudan_pre2011"), text(rows(h, "south_sudan_pre2011", "recognition"))[:160])
h = hit("2011-07-14", 4.859, 31.582)
check("2011-07-14 写入联", "2011-07-14" in text(rows(h, "south_sudan_pre2011", "recognition")), text(rows(h, "south_sudan_pre2011", "recognition"))[:120])

# 库尔德：三省不是基尔库克，公投不是独立
h = hit("1993-06-01", 36.191, 44.009)
c = text(rows(h, "krg_core", "control"))
check("1993 三省有地区政府填色", "地区政府" in c and "krg_core-control" in ids_of("1993-06-01", "krg_core"), c[:160])
h = hit("1995-06-01", 36.191, 44.009)
check("1995 两党分裂不填色", "不填色" in text(rows(h, "krg_core", "control")) and "krg_core-control" not in ids_of("1995-06-01", "krg_core"), text(rows(h, "krg_core", "control"))[:160])
h = hit("2010-06-01", 36.191, 44.009)
c, rec = text(rows(h, "krg_core", "control")), text(rows(h, "krg_core", "recognition"))
check("2010 是联邦地区不是独立", "不是独立国家" in rec and "第 117 条" in rec and "krg_core-control" in ids_of("2010-06-01", "krg_core"), rec[:180])
check("基尔库克不在三省轮廓里", all(x["id"] != "krg_core" for x in hit("2010-06-01", 35.466, 44.392)), "kirkuk")
h = hit("2017-09-25", 36.191, 44.009)
check("2017 公投没有变成独立", "没有变成独立" in text(rows(h, "krg_core", "claim")), text(rows(h, "krg_core", "claim"))[:180])

# 也门：南北大致范围，1994 不获承认，内战不填色
h = hit("1980-06-01", 12.785, 45.018)
check("1980 亚丁是南也门", "南也门" in text(rows(h, "yemen_south", "control")) and "yemen_north" not in [x["id"] for x in h], text(rows(h, "yemen_south", "control"))[:120])
check("1980 南部有虚线无填色", "yemen_south-claim" in ids_of("1980-06-01", "yemen_south") and "yemen_south-control" not in ids_of("1980-06-01", "yemen_south"), ids_of("1980-06-01", "yemen_south"))
h = hit("1980-06-01", 15.369, 44.191)
check("1980 萨那是北也门", "阿拉伯也门共和国" in text(rows(h, "yemen_north", "control")) and "yemen_south" not in [x["id"] for x in h], text(rows(h, "yemen_north", "claim"))[:120])
h = hit("1980-06-01", 13.696, 44.731)
check("1980 达利阿不判给南北", "yemen_south" not in [x["id"] for x in h] and "yemen_north" not in [x["id"] for x in h], [x["id"] for x in h])
h = hit("1994-06-01", 12.785, 45.018)
rec = text(rows(h, "yemen_south", "recognition"))
check("1994-06 脱离没有国际承认且不填色", "没有获得国际承认" in rec and "yemen_south-control" not in ids_of("1994-06-01", "yemen_south"), rec[:160])
h = hit("1994-07-08", 12.785, 45.018)
check("1994-07-08 脱离已结束", all(r["role"] != "control" or "也门民主共和国" not in ((r.get("party") or {}).get("zh") or "") for r in next(x for x in h if x["id"] == "yemen_south")["rows"]) if any(x["id"] == "yemen_south" for x in h) else True, [x["id"] for x in h])
h = hit("2015-04-01", 15.369, 44.191)
c = text(rows(h, "yemen_war", "control"))
check("2015 内战不填色", "不填色" in c and "yemen_war-control" not in ids_of("2015-04-01", "yemen_war") and "yemen_war-claim" in ids_of("2015-04-01", "yemen_war"), c[:180])

# 加丹加：声索虚线，不填全省
h = hit("1961-06-01", -11.664, 27.479)
c, rec = text(rows(h, "katanga", "control")), text(rows(h, "katanga", "recognition"))
check("1961 加丹加不填色且没有国家承认", "不填色" in c and "没有国家正式承认" in rec and "katanga-control" not in ids_of("1961-06-01", "katanga") and "katanga-claim" in ids_of("1961-06-01", "katanga"), c[:120] + " || " + rec[:80])
check("金沙萨不是加丹加", all(x["id"] != "katanga" for x in hit("1961-06-01", -4.322, 15.313)), "kin")

# 东帝汶
h = hit("1975-12-01", -8.556, 125.56)
c = text(rows(h, "timor_leste_1975", "control"))
check("1975-12-01 宣布独立但不填成印尼", "独立革命阵线" in c and "timor_leste_1975-control" not in ids_of("1975-12-01", "timor_leste_1975"), c[:140])
h = hit("1980-06-01", -8.556, 125.56)
c, cl, rec = text(rows(h, "timor_leste_1975", "control")), text(rows(h, "timor_leste_1975", "claim")), text(rows(h, "timor_leste_1975", "recognition"))
check("1980 东帝汶是印尼占领不是承认的省", "印度尼西亚" in c and "不是印尼的合法省份" in rec and "葡萄牙" in cl, c[:80] + " || " + rec[:80])
check("1980 东帝汶有占领填色和葡萄牙虚线", "timor_leste_1975-control" in ids_of("1980-06-01", "timor_leste_1975") and "timor_leste_1975-claim" in ids_of("1980-06-01", "timor_leste_1975"), ids_of("1980-06-01", "timor_leste_1975"))
h = hit("2000-06-01", -8.556, 125.56)
c = text(rows(h, "timor_leste_1975", "control"))
check("2000 是联合国过渡行政", "过渡行政" in c and "印度尼西亚" not in c, c[:140])
h = hit("2002-05-20", -8.556, 125.56)
check("2002-05-20 独立还不是会员", "还不是" in text(rows(h, "timor_leste_1975", "recognition")) or "这期间不再填成" in text(rows(h, "timor_leste_1975", "recognition")), text(rows(h, "timor_leste_1975", "recognition"))[:160])
h = hit("2002-09-27", -8.556, 125.56)
check("2002-09-27 是联合国会员", "联合国会员" in text(rows(h, "timor_leste_1975", "recognition")), text(rows(h, "timor_leste_1975", "recognition"))[:120])

# 利比亚：虚线不是分界
h = hit("2015-06-01", 32.887, 13.191)
c, rec = text(rows(h, "libya_governments", "control")), text(rows(h, "libya_governments", "recognition"))
check("2015-06 利比亚两政府不填色", "不填色" in c and "libya_governments-control" not in ids_of("2015-06-01", "libya_governments"), c[:140])
check("2015-06 2259 还没通过", "还没有通过" in rec, rec[:160])
check("班加西同一层", any(x["id"] == "libya_governments" for x in hit("2015-06-01", 32.116, 20.068)), "ben")
h = hit("2016-06-01", 32.887, 13.191)
rec = text(rows(h, "libya_governments", "recognition"))
check("2016 2259 是政府承认不是两块主权", "2259" in rec and "不是把国土划给两个主权者" in rec, rec[:200])
check("恩贾梅纳不是利比亚层", all(x["id"] != "libya_governments" for x in hit("2016-06-01", 12.134, 15.044)), "ndj")

# 其余不画
for aid, date, needle in (
    ("lebanon_civil_war", "1983-06-01", "不画"),
    ("lebanon_civil_war", "2000-05-23", "安全带"),
    ("lebanon_civil_war", "2000-05-24", "不再记为以色列控制"),
    ("syria_civil_war", "2016-12-22", "不是阿勒颇全省"),
    ("syria_civil_war", "2019-03-23", "巴古兹"),
    ("syria_civil_war", "2024-12-08", "不是全国"),
    ("syria_civil_war", "2026-05-01", "待考"),
    ("siachen", "1990-06-01", "不画"),
    ("bd_enclaves", "2010-06-01", "111"),
    ("bd_enclaves", "2015-07-31", "还没有过户"),
    ("bd_enclaves", "2015-08-01", "不再把它们写成境外飞地"),
    ("ogaden", "1977-12-01", "不画"),
    ("ogaden", "1978-03-15", "不写成已经全部易手"),
    ("ogaden", "1978-03-24", "埃塞俄比亚"),
    ("aouzou", "1994-02-04", "不是当天已经撤军"),
    ("aouzou", "1994-05-30", "乍得控制"),
    ("hatay_1938", "1938-10-01", "不是已经并入土耳其"),
    ("hatay_1938", "1939-07-22", "不写成法国当局已经走完"),
    ("hatay_1938", "1939-07-23", "土耳其实际控制"),
    ("cpa_mile14", "2012-06-01", "不画"),
    ("cpa_joda", "2012-06-01", "待考"),
    ("cpa_jabal_megeinus", "2012-06-01", "待考"),
    ("cpa_kaka", "2012-06-01", "待考"),
    ("heglig", "2012-09-26", "不画"),
    ("eebc_2002", "2002-04-13", "14°15.4"),
    ("doumeira", "2008-06-10", "不画"),
    ("hawar", "2001-03-16", "贾南"),
    ("hanish", "1998-10-09", "大哈尼什"),
    ("sir_creek", "1968-02-19", "不予考虑"),
    ("kalapani", "1816-03-04", "迦利河"),
    ("taba", "1988-09-29", "第 91 号"),
    ("kasikili", "1999-12-13", "博茨瓦纳"),
    ("benin_niger_islands", "2005-07-12", "莱特贡古"),
    ("burkina_mali", "1986-12-22", "点 M"),
    ("saudi_yemen", "1934-06-22", "纳季兰"),
    ("saudi_yemen", "2000-06-12", "还没有生效"),
    ("saudi_yemen", "2000-07-04", "16°24′14.8″"),
    ("iraq_kuwait_boundary", "1991-04-03", "687"),
    ("iraq_kuwait_boundary", "1993-05-27", "162"),
    ("burkina_niger", "2013-04-16", "塔奥"),
    ("somalia_kenya_maritime", "2021-10-12", "114"),
    ("rann_of_kutch", "1968-02-19", "恰德贝特"),
    ("shatt_al_arab", "1975-03-06", "主航道中心线"),
    ("shatt_al_arab", "1976-06-22", "不选边"),
    ("saudi_kuwait_neutral", "1922-12-02", "权利平等"),
    ("saudi_kuwait_neutral", "1966-07-25", "六海里"),
    ("saudi_iraq_neutral", "1975-07-02", "面积相等"),
    ("saudi_iraq_neutral", "1982-02-24", "265"),
    ("jordan_saudi_1965", "1965-11-04", "哈拉特阿马尔"),
    ("ghana_cote_divoire", "2017-09-23", "BP 55+"),
):
    a = area(date, aid)
    blob = text(a["rows"])
    check(f"{date} {aid} 含「{needle}」且不画", a["probe"] is None and needle in blob and not any(i["area"] == aid for i in feats(date)), blob[:180])

ee = text(area("2010-06-01", "eebc_2002")["rows"])
check("2010 埃厄坐标表含东端和布雷待定点，不对巴德梅下判词", "12°28.3" in ee and "标界时再定" in ee and "巴德梅" in ee and "不写成已经判给一方" in ee and "14° '19.1'" in ee, ee[:180])
dm = text(area("2009-01-14", "doumeira")["rows"])
check("2009-01-14 杜梅拉写第 1862 号决议且不判给一方", "1862" in dm and "没有把杜梅拉角或杜梅拉岛判给" in dm and "不画" in dm, dm[:200])
og = text(area("1955-03-01", "ogaden")["rows"])
check("1955-03 保留区写 1955-02-28 撤出且不画", "1955-02-28" in og and "保留区" in og and "不画" in og and area("1955-03-01", "ogaden")["probe"] is None, og[:200])
enc = text(area("2015-08-01", "bd_enclaves")["rows"])
check("2015-08-01 飞地过户不含达哈格拉姆和贝鲁巴里", "达哈格拉姆" in enc and "贝鲁巴里" in enc and "库奇比哈尔" in enc and "不再把它们写成境外飞地" in enc, enc[:240])

# 西撒哈拉、北塞浦路斯只补空档；查戈斯、马约特画大致虚线；沙巴不画整州
ws = area("1975-12-01", "western_sahara_to_1976")
parties = [(r.get("party") or {}).get("zh") for r in ws["rows"]]
check("1975-12 西撒哈拉空档有摩洛哥和毛里塔尼亚，声索方还没有萨赫拉维", "摩洛哥" in parties and "毛里塔尼亚" in parties and "萨赫拉维阿拉伯民主共和国" not in parties and "不填色" in text(ws["rows"]), parties)
check("1975-12 西撒哈拉空档只有虚线", ids_of("1975-12-01", "western_sahara_to_1976") == ["western_sahara_to_1976-claim"], ids_of("1975-12-01", "western_sahara_to_1976"))
check("1976-02-27 空档结束，原层仍在", area("1976-02-27", "western_sahara_to_1976")["rows"] == [] and "摩洛哥" in text(area("1976-02-27", "western_sahara")["rows"]), "ws handoff")
nc = area("1974-07-25", "northern_cyprus_july1974")
check("1974-07-25 北塞浦路斯战斗线不画", nc["probe"] is None and "不画" in text(nc["rows"]) and "1974-07-20" in text(nc["rows"]), text(nc["rows"])[:160])
check("1974-08-16 七月空档结束", area("1974-08-16", "northern_cyprus_july1974")["rows"] == [], "nc handoff")
ch = area("2010-06-01", "chagos")
cht = text(ch["rows"])
check("2010 查戈斯实控英国、声索毛里求斯，还没有咨询意见", ch["probe"] is not None and "英国" in cht and "毛里求斯" in cht and "咨询意见" not in cht, cht[:180])
check("2010 查戈斯只有声索虚线", ids_of("2010-06-01", "chagos") == ["chagos-claim"], ids_of("2010-06-01", "chagos"))
check("迪戈加西亚点到查戈斯", any(x["id"] == "chagos" for x in hit("2010-06-01", -7.313, 72.411)), "diego")
check("2020 查戈斯写 73/295", "73/295" in text(area("2020-06-01", "chagos")["rows"]), text(area("2020-06-01", "chagos")["rows"])[:160])
ch = area("2025-05-22", "chagos")
ctrl = " ".join(r["text"] for r in ch["rows"] if r["role"] == "control")
check("2025-05-22 协定已签署但未生效，实控仍是英国", "尚未生效" in text(ch["rows"]) and "英国" in ctrl, text(ch["rows"])[:200])
my = area("1980-06-01", "mayotte")
myt = text(my["rows"])
check("1980 马约特实控法国、声索科摩罗，写 31/4", my["probe"] is not None and "法国" in myt and "科摩罗" in myt and "31/4" in myt, myt[:180])
check("1980 马约特只有虚线", ids_of("1980-06-01", "mayotte") == ["mayotte-claim"], ids_of("1980-06-01", "mayotte"))
check("马约特岛内点能点到，莫罗尼点不到", any(x["id"] == "mayotte" for x in hit("1980-06-01", -12.861, 45.148)) and all(x["id"] != "mayotte" for x in hit("1980-06-01", -11.702, 43.255)), "mayotte hit")
check("2011-03-31 马约特成为法国的省，声索仍在", "101" in text(area("2011-03-31", "mayotte")["rows"]) and "科摩罗" in text(area("2011-03-31", "mayotte")["rows"]), "mayotte 2011")
sb = area("2000-06-01", "sabah_lease")
sbt = text(sb["rows"])
check("2000 沙巴不画整州，马来西亚管治、菲律宾声索东岸", sb["probe"] is None and "不画" in sbt and "马来西亚" in sbt and "菲律宾" in sbt and "不是今天整个沙巴州" in (sb.get("precision_zh") or "") and "东沙巴" in sbt, sbt[:220])
h = hit("1990-08-03", 29.376, 47.977)
c, cl, rec = text(rows(h, "kuwait_1990", "control")), text(rows(h, "kuwait_1990", "claim")), text(rows(h, "kuwait_1990", "recognition"))
check("1990-08-03 科威特实控伊拉克、声索仍是科威特", "伊拉克" in c and "科威特" in cl and "第十九省" not in cl, c[:80] + " || " + cl[:80])
check("1990-08-03 有 660、合并决议还没通过", "660" in rec and "还没有通过" in rec and "662" not in rec, rec[:160])
check("1990-08-03 科威特有占领填色和主权虚线", "kuwait_1990-control" in ids_of("1990-08-03", "kuwait_1990") and "kuwait_1990-claim" in ids_of("1990-08-03", "kuwait_1990"), ids_of("1990-08-03", "kuwait_1990"))
check("利雅得不是科威特占领层", all(x["id"] != "kuwait_1990" for x in hit("1990-08-03", 24.63, 46.72)), "riyadh")
h = hit("1990-08-09", 29.376, 47.977)
check("1990-08-09 662 宣布合并无效", "662" in text(rows(h, "kuwait_1990", "recognition")) and "无效" in text(rows(h, "kuwait_1990", "recognition")), text(rows(h, "kuwait_1990", "recognition"))[:140])
check("1991-02-26 仍记占领", "伊拉克" in text(rows(hit("1991-02-26", 29.376, 47.977), "kuwait_1990", "control")), "feb26")
check("1991-02-27 占领层结束", area("1991-02-27", "kuwait_1990")["rows"] == [], "feb27")
abm = area("1980-06-01", "abu_musa_tunbs")
check("1980 阿布穆萨与通布不画，伊朗实控、阿联酋声索", abm["probe"] is None and "不画" in text(abm["rows"]) and "伊朗" in text(abm["rows"]) and "阿拉伯联合酋长国" in text(abm["rows"]), text(abm["rows"])[:160])
bk = area("2006-06-01", "bakassi")
check("2006 巴卡西实控尼日利亚、判决已给喀麦隆、不画", bk["probe"] is None and "尼日利亚" in text(bk["rows"]) and "2002-10-10" in text(bk["rows"]) and "不画" in text(bk["rows"]), text(bk["rows"])[:180])
check("2008-08-14 巴卡西改记喀麦隆，移交日标待考", "喀麦隆" in text(area("2008-08-14", "bakassi")["rows"]) and "待考" in text(area("2008-08-14", "bakassi")["rows"]) and "2006-06-12" in text(area("2007-06-01", "bakassi")["rows"]), "bakassi 2008")
es = area("2020-06-01", "essequibo")
check("2020 埃塞奎博不画，圭亚那管治、委内瑞拉声索，判决未出", es["probe"] is None and "不画" in text(es["rows"]) and "圭亚那" in text(es["rows"]) and "委内瑞拉" in text(es["rows"]) and "还没有就" in text(es["rows"]), text(es["rows"])[:180])
ee = area("1995-06-01", "tamil_eelam")
check("1995 泰米尔伊拉姆不画且没有国家承认", ee["probe"] is None and "不画" in text(ee["rows"]) and "没有国家承认" in text(ee["rows"]), text(ee["rows"])[:140])
check("2009-05-19 泰米尔战争层的实控改为斯里兰卡", "斯里兰卡" in text([r for r in area("2009-05-19", "tamil_eelam")["rows"] if r["role"] == "control"]), "eelam end")
wsf = area("1985-06-01", "western_sahara_front")
check("1985 西撒哈拉沙墙两侧不画，毛里塔尼亚已放弃", wsf["probe"] is None and "不画" in text(wsf["rows"]) and "沙墙" in text(wsf["rows"]) and "毛里塔尼亚" in text(wsf["rows"]) and not any((r.get("party") or {}).get("zh") == "毛里塔尼亚" and (r.get("until") or "9999") > "1985" for r in wsf["rows"] if r["role"] == "claim" and (r.get("party") or {}).get("zh") == "毛里塔尼亚"), text(wsf["rows"])[:160])
check("1978 西撒哈拉南部仍有毛里塔尼亚", "毛里塔尼亚" in text(area("1978-06-01", "western_sahara_front")["rows"]), "mau")
gd = area("1976-06-01", "golan_disengagement")
check("1976 戈兰脱离接触不画，写 350", gd["probe"] is None and "不画" in text(gd["rows"]) and "350" in text(gd["rows"]) and "库奈特拉" in text(gd["rows"]), text(gd["rows"])[:160])
cb = area("1990-06-01", "cyprus_buffer")
check("1990 塞浦路斯缓冲区不画，不是北塞浦路斯领土", cb["probe"] is None and "不画" in text(cb["rows"]) and "不归北塞浦路斯" in text(cb["rows"]), text(cb["rows"])[:140])
kk = area("2012-06-01", "kafia_kingi")
check("2012 卡菲亚金吉有大致虚线、不填实控，南苏丹按1956年声索", kk["probe"] is not None and "不画" in text(kk["rows"]) and "南苏丹" in text(kk["rows"]) and "1956" in text(kk["rows"]) and ids_of("2012-06-01", "kafia_kingi") == ["kafia_kingi-claim"], text(kk["rows"])[:180] + " | " + str(ids_of("2012-06-01", "kafia_kingi")))
il = area("2000-06-01", "ilemi")
check("2000 伊勒米不画，肯尼亚行政、苏丹声索、承认待考", il["probe"] is None and "不画" in text(il["rows"]) and "肯尼亚" in text(il["rows"]) and "苏丹" in text(il["rows"]) and "待考" in text(il["rows"]), text(il["rows"])[:160])
so = area("2010-06-01", "south_ossetia")
check("2010 南奥塞梯承认写第1261号令，不是阿布哈兹的令", "1261" in text(so["rows"]) and "2008-08-26" in text(so["rows"]) and "1260" in text(so["rows"]) and "待考" in text(so["rows"]), text(so["rows"])[:200])
check("2012 卡菲亚金吉写公报第947号和1960-06-15，原件未核", "947" in text(area("2012-06-01", "kafia_kingi")["rows"]) and "1960-06-15" in text(area("2012-06-01", "kafia_kingi")["rows"]) and "未核" in text(area("2012-06-01", "kafia_kingi")["rows"]) and "9°49′01″" in text(area("2012-06-01", "kafia_kingi")["rows"]), "kafia gazette")
il = area("2000-06-01", "ilemi")
check("2000 伊勒米写事实文件端点、1914线、红线和巡逻线，仍不画", il["probe"] is None and "4°37′41″" in text(il["rows"]) and "1914" in text(il["rows"]) and "红线" in text(il["rows"]) and "1950" in text(il["rows"]) and "不画" in text(il["rows"]) and "待考" in text(il["rows"]) and "1914 年线的南缘" not in text(il["rows"]), text(il["rows"])[:200])
check("锡亚琴不写成克什米尔全境", "不是克什米尔全境" in text(area("1990-06-01", "siachen")["rows"]), "siachen scope")
sy = text(area("2000-07-04", "saudi_yemen")["rows"])
check("2000-07-04 吉达条约写第二段尚未划定，附件坐标未转写", "尚未划定" in sy and "没有转写" in sy and "不画" in sy and area("2000-07-04", "saudi_yemen")["probe"] is None, sy[:200])
check("1934 塔伊夫不把英文译文的西北和法文译文的东北并成一句", "西北" in text(area("1934-06-22", "saudi_yemen")["rows"]) and "东北" in text(area("1934-06-22", "saudi_yemen")["rows"]) and "待考" in text(area("1934-06-22", "saudi_yemen")["rows"]), "taif turn")
ik = text(area("1993-05-27", "iraq_kuwait_boundary")["rows"])
check("1993 伊科边界写最终标定且不改 1990 占领层", "最终" in ik and "不是重新分配领土" in ik and "30°06′13.3181″" in ik and area("1990-08-03", "kuwait_1990")["rows"], ik[:200])
bn = text(area("2013-04-16", "burkina_niger")["rows"])
check("2013 布基纳—尼日尔写主文坐标，塔奥坐标留给双方", "14°24′53.2″" in bn and "留给双方" in bn and "待考" in bn, bn[:200])
sk = text(area("2021-10-12", "somalia_kenya_maritime")["rows"])
check("2021 索肯海上边界驳回纬线，点 B 坐标在", "1°39′43.2″" in sk and "3°4′21.3″" in sk and "不画" in sk, sk[:200])
rk = text(area("1968-02-19", "rann_of_kutch")["rows"])
check("1968 卡奇兰恩不写百分比，锡尔克里克另条", "百分比" in rk and "锡尔克里克" in rk and "不画" in rk, rk[:200])
sh = text(area("1985-06-01", "shatt_al_arab")["rows"])
check("1985 阿拉伯河不选边，战争后的废约标待考", "不选边" in sh and "待考" in sh and "不画" in sh and area("1985-06-01", "shatt_al_arab")["probe"] is None, sh[:200])
check("1975-06-13 巴格达条约还没有生效", "还没有生效" in text(area("1975-06-13", "shatt_al_arab")["rows"]), "shatt signed")
nk = text(area("1969-12-18", "saudi_kuwait_neutral")["rows"])
check("1969 沙特—科威特分界坐标没有转写", "没有转写" in nk and "自然资源" in nk, nk[:180])
si = text(area("1922-12-02", "saudi_iraq_neutral")["rows"])
check("1922 沙特—伊拉克中立区议定书正文未打开", "没有在联合国条约集里打开" in si and "待考" in si, si[:180])
check("1981 条约回历年份标待考", "1302" in text(area("1981-12-26", "saudi_iraq_neutral")["rows"]) and "待考" in text(area("1981-12-26", "saudi_iraq_neutral")["rows"]), "hijri")
js = text(area("1965-11-04", "jordan_saudi_1965")["rows"])
check("1965 约旦—沙特不补东经北纬，绿色地带石油平分", "不补方向" in js and "平分" in js and "不画" in js, js[:180])
gc = text(area("2017-09-23", "ghana_cote_divoire")["rows"])
check("2017 加纳—科特迪瓦写点 F 和方位角", "02°40′36.4″" in gc and "191°38′06.7″" in gc and "不画" in gc, gc[:180])
check("1990 锡亚琴实控写印度", "印度" in text(area("1990-06-01", "siachen")["rows"]) and "巴基斯坦" in text(area("1990-06-01", "siachen")["rows"]), "siachen parties")

print(f"FAILS {len(fails)}")
for f in fails:
    print(" -", f)
sys.exit(1 if fails else 0)

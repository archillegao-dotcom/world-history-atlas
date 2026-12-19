#!/usr/bin/env python3
"""墨西哥革命、俄国内战：只标有日子的驻地。没有历史界线的不画。服务需已在 8792。"""
import json
import os
import sys
import urllib.request

BASE = f"http://127.0.0.1:{os.environ.get('WHA_PORT', '8792')}"
FAIL = 0


def get(url):
    with urllib.request.urlopen(BASE + url, timeout=60) as r:
        return json.load(r)


def check(label, ok, detail=""):
    global FAIL
    if ok:
        print("PASS", label)
    else:
        FAIL += 1
        print("FAIL", label, detail)


def ids(date):
    pack = get(f"/api/layers/control_zones?date={date}")
    return pack, {i["id"] for i in pack["items"]}


pack, have = ids("1913-11-15")
check("1913-11-15 有华雷斯活动点", "mx_villa_juarez_1913" in have, have)
ju = next(i for i in pack["items"] if i["id"] == "mx_villa_juarez_1913")
check("华雷斯是活动点不是辖境", ju.get("activity_only") and "不是辖境" in (ju.get("note") or "") and "待考" in (ju.get("note") or ""), ju.get("note"))
check("华雷斯不写成奇瓦瓦州", "不画奇瓦瓦州" in (ju.get("note") or ""), ju.get("note"))

_, d16 = ids("1913-11-16")
check("11月16日不顺延华雷斯", "mx_villa_juarez_1913" not in d16, d16)

_, ay = ids("1911-11-28")
check("11月28日有阿亚拉活动点", "mx_zapata_ayala_1911" in ay, ay)
_, ay2 = ids("1911-11-29")
check("11月29日不顺延阿亚拉", "mx_zapata_ayala_1911" not in ay2, ay2)
pack, vz = ids("1914-11-23")
check("11月23日有韦拉克鲁斯入城点", "mx_veracruz_evac_1914" in vz, vz)
ev = next(i for i in pack["items"] if i["id"] == "mx_veracruz_evac_1914")
check("韦拉克鲁斯是阿吉拉尔部不是卡兰萨本人", "阿吉拉尔" in (ev.get("controller") or {}).get("zh", "") and "待考" in (ev.get("dates_note") or "") and "不写成卡兰萨本人" in (ev.get("dates_note") or ""), ev.get("dates_note"))
_, vz26 = ids("1914-11-26")
check("11月26日韦拉克鲁斯仍标", "mx_veracruz_evac_1914" in vz26, vz26)
_, vz27 = ids("1914-11-27")
check("11月27日不顺延韦拉克鲁斯", "mx_veracruz_evac_1914" not in vz27, vz27)
_, jz = ids("1915-12-22")
check("12月22日华雷斯改标卡兰萨部", "mx_juarez_carranza_1915" in jz and "mx_villa_juarez_1913" not in jz, jz)
_, jz2 = ids("1915-12-23")
check("12月23日不顺延华雷斯", "mx_juarez_carranza_1915" not in jz2, jz2)
_, lv = ids("1915-12-19")
check("12月19日奇瓦瓦城是离城点", "mx_villa_leaves_chihuahua_1915" in lv, lv)
_, lv2 = ids("1915-12-22")
check("12月22日不把奇瓦瓦城画成交接", "mx_villa_leaves_chihuahua_1915" not in lv2, lv2)
_, zn = ids("1919-04-10")
check("4月10日有奇纳梅卡遇害点", "mx_zapata_chinameca_1919" in zn, zn)
_, zn2 = ids("1919-04-11")
check("4月11日不顺延奇纳梅卡", "mx_zapata_chinameca_1919" not in zn2, zn2)
_, uf = ids("1919-06-09")
check("6月9日有乌法入城点", "ru_kolchak_ufa_1919" in uf, uf)
_, uf2 = ids("1919-06-10")
check("6月10日不顺延乌法", "ru_kolchak_ufa_1919" not in uf2, uf2)
_, cy = ids("1919-07-25")
check("7月25日有车里雅宾斯克", "ru_kolchak_chelyabinsk_1919" in cy, cy)
_, vl = ids("1922-10-25")
check("10月25日有符拉迪沃斯托克", "ru_fer_vladivostok_1922" in vl, vl)
_, vl2 = ids("1922-10-26")
check("10月26日不顺延符拉迪沃斯托克", "ru_fer_vladivostok_1922" not in vl2, vl2)
_, ce = ids("1915-04-06")
check("4月6日有塞拉亚战役点", "mx_celaya_1915" in ce, ce)
_, ce2 = ids("1915-04-15")
check("4月15日塞拉亚仍在", "mx_celaya_1915" in ce2, ce2)
_, ce3 = ids("1915-04-16")
check("4月16日塞拉亚拿掉", "mx_celaya_1915" not in ce3, ce3)

_, ch = ids("1913-11-26")
check("11月26日有奇瓦瓦城活动点", "mx_villa_chihuahua_1913" in ch, ch)
_, ch2 = ids("1913-11-27")
check("11月27日不顺延奇瓦瓦城", "mx_villa_chihuahua_1913" not in ch2, ch2)

pack, omsk = ids("1919-07-01")
check("1919-07-01 有鄂木斯克驻地", "ru_kolchak_omsk" in omsk, omsk)
ko = next(i for i in pack["items"] if i["id"] == "ru_kolchak_omsk")
check("鄂木斯克不是西伯利亚", ko.get("activity_only") and "不是西伯利亚" in (ko.get("note") or ""), ko.get("note"))
check("名义所属仍写在说明里", "名义" in (ko.get("note") or ""), ko.get("note"))
_, after = ids("1919-11-14")
check("11月14日鄂木斯克驻地拿掉", "ru_kolchak_omsk" not in after, after)

_, den = ids("1920-03-26")
check("3月26日有新罗西斯克活动点", "ru_denikin_novorossiysk_1920" in den, den)
_, den2 = ids("1920-03-27")
check("3月27日不留新罗西斯克", "ru_denikin_novorossiysk_1920" not in den2, den2)

pack, wr = ids("1920-11-14")
check("11月14日仍标塞瓦斯托波尔", "ru_wrangel_sevastopol_1920" in wr, wr)
w = next(i for i in pack["items"] if i["id"] == "ru_wrangel_sevastopol_1920")
check("塞瓦斯托波尔不是半岛", w.get("activity_only") and "不是克里米亚半岛" in (w.get("note") or ""), w.get("note"))
_, wr2 = ids("1920-11-15")
check("11月15日拿掉塞瓦斯托波尔", "ru_wrangel_sevastopol_1920" not in wr2, wr2)
_, wr0 = ids("1920-04-03")
check("4月3日还没有弗兰格尔驻地", "ru_wrangel_sevastopol_1920" not in wr0, wr0)

_, fer = ids("1920-04-06")
check("4月6日有上乌金斯克驻地", "ru_fer_verkhneudinsk_1920" in fer, fer)
_, fer2 = ids("1920-10-22")
check("10月22日改标赤塔", "ru_fer_verkhneudinsk_1920" not in fer2 and "ru_fer_chita_1920" in fer2, fer2)
_, fer3 = ids("1922-11-14")
check("11月14日赤塔仍在", "ru_fer_chita_1920" in fer3, fer3)
_, fer4 = ids("1922-11-15")
check("11月15日远东共和国驻地拿掉", "ru_fer_chita_1920" not in fer4, fer4)

_, hp = ids("1918-11-27")
check("11月27日有古利亚伊波列", "ru_makhno_huliaipole_1918" in hp, hp)
_, hp2 = ids("1918-11-28")
check("11月28日不顺延古利亚伊波列", "ru_makhno_huliaipole_1918" not in hp2, hp2)
_, okh = ids("1560-06-12")
check("1560-06-12 有桶狭间", "jp_okehazama_1560" in okh, okh)
_, okh2 = ids("1560-06-13")
check("6月13日不留桶狭间", "jp_okehazama_1560" not in okh2, okh2)
_, sk = ids("1600-10-21")
check("1600-10-21 有关原", "jp_sekigahara_1600" in sk, sk)
_, sk2 = ids("1600-10-22")
check("10月22日不留关原", "jp_sekigahara_1600" not in sk2, sk2)

_, yg = ids("1948-12-19")
check("12月19日有日惹入城点", "id_yogya_kraai_1948" in yg, yg)
_, yg2 = ids("1948-12-20")
check("12月20日不顺延日惹", "id_yogya_kraai_1948" not in yg2, yg2)
_, en = ids("1967-10-04")
check("10月4日有埃努古", "ng_enugu_1967" in en, en)
_, en2 = ids("1967-10-03")
check("10月3日还不标埃努古入城", "ng_enugu_1967" not in en2, en2)
_, sj = ids("1948-04-24")
check("4月24日有圣何塞", "cr_sanjose_1948" in sj, sj)
_, sj2 = ids("1948-04-23")
check("4月23日还不标圣何塞入城", "cr_sanjose_1948" not in sj2, sj2)

_, bb = ids("1937-06-19")
check("6月19日有毕尔巴鄂", "es_bilbao_1937" in bb, bb)
_, bb2 = ids("1937-06-18")
check("6月18日还不标毕尔巴鄂", "es_bilbao_1937" not in bb2, bb2)
_, bc = ids("1939-01-26")
check("1月26日有巴塞罗那", "es_barcelona_1939" in bc, bc)
_, bc2 = ids("1939-01-27")
check("1月27日不顺延巴塞罗那", "es_barcelona_1939" not in bc2, bc2)
_, md = ids("1939-03-28")
check("3月28日有马德里", "es_madrid_1939" in md, md)
_, md2 = ids("1939-03-29")
check("3月29日不顺延马德里", "es_madrid_1939" not in md2, md2)
_, dn = ids("1975-03-29")
check("3月29日有岘港", "vn_danang_1975" in dn, dn)
_, dn2 = ids("1975-03-28")
check("3月28日还不标岘港", "vn_danang_1975" not in dn2, dn2)
_, sg = ids("1975-04-30")
check("4月30日有西贡", "vn_saigon_1975" in sg, sg)
_, sg2 = ids("1975-04-29")
check("4月29日还不标西贡", "vn_saigon_1975" not in sg2, sg2)
pack, pp = ids("1975-04-17")
check("4月17日有金边红色高棉入城点", "kh_phnompenh_1975" in pp, pp)
_, pp2 = ids("1975-04-18")
check("4月18日不顺延金边1975", "kh_phnompenh_1975" not in pp2, pp2)
_, hue = ids("1975-03-25")
check("顺化两说并存不画", "vn_hue_1975" not in hue, hue)

undrawn = {i["id"] for i in pack.get("undrawn") or []}
for key in ("mx-carranza", "mx-zapata", "mx-obregon", "ru-denikin", "ru-wrangel", "ru-green", "ru-fer", "ru-ethnic", "jp-sengoku", "mm-civil", "ye-om-civil", "cd-katanga-end", "py-1947", "vn-hue-1975", "so-mogadishu-1991"):
    check(f"未画清单有{key}", key in undrawn, sorted(undrawn))
blob = json.dumps(pack.get("undrawn"), ensure_ascii=False)
check("未画清单写明待考", "待考" in blob and "不画" in blob, blob[:180])
check("日本战国领国不新造", "不新造" in blob and "长篠" in blob, "")

print("FAIL", FAIL)
sys.exit(1 if FAIL else 0)

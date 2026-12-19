"""奥利文萨、南库页岛，以及西撒哈拉和查戈斯的承认日期。

用法：WHA_PORT=8792 python3 tools/accept/next_batch15.py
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


def area(date, name):
    return get("/api/layers/status_layers", date=date, area=name, rows=1)["area"]


def text(rs):
    return " ".join((r.get("party") or {}).get("zh", "") + " " + (r.get("text") or "") for r in rs)


a = area("1817-05-07", "olivenza")
t = text(a["rows"])
check("奥利文萨不画且葡萄牙声索", a["probe"] is None and "葡萄牙" in t and "西班牙" in t and "不画" in t and "第 105 条" in t, t[:180])
check("1817-05-06 还没有奥利文萨层", area("1817-05-06", "olivenza")["rows"] == [], "before")

a = area("1952-04-28", "sakhalin_south")
t = text(a["rows"])
check("南库页岛不画且和约放弃", a["probe"] is None and "苏联" in t and "放弃" in t and "不是库页岛" in t, t[:180])
check("1991-12-26 南库页岛改记俄罗斯", "俄罗斯" in text(area("1991-12-26", "sakhalin_south")["rows"]), "ru")
check("1991-12-25 南库页岛仍是苏联", "苏联" in text(area("1991-12-25", "sakhalin_south")["rows"]) and "俄罗斯" not in text(area("1991-12-25", "sakhalin_south")["rows"]), "su")

t = text(area("1975-10-16", "western_sahara")["rows"])
check("1975-10-16 西撒哈拉写入咨询意见", "咨询意见" in t and "没有拘束力" in t, t[:160])
check("1975-10-15 还没有咨询意见", "咨询意见" not in text(area("1975-10-15", "western_sahara")["rows"]), "pre")
t = text(area("1979-11-21", "western_sahara")["rows"])
check("1979-11-21 西撒哈拉写入第 34/37 号决议", "34/37" in t and "待考" in t, t[:160])

t = text(area("2026-10-08", "chagos")["rows"])
check("2026-10-08 查戈斯条约仍未生效", "还没有生效" in t and "英国" in t, t[:180])
check("2026-10-07 还不写图书馆简报", "2026-10-08" not in text(area("2026-10-07", "chagos")["rows"]), "pre")

print(f"FAILS {len(fails)}")
for f in fails:
    print(" -", f)
sys.exit(1 if fails else 0)

"""马约特、沙巴、姆巴涅、汉斯岛。

用法：WHA_PORT=8792 python3 tools/accept/next_batch14.py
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


def feats(date):
    return get("/api/layers/status_layers", date=date)["items"]


def text(rs):
    return " ".join((r.get("party") or {}).get("zh", "") + " " + (r.get("text") or "") for r in rs)


a = area("1976-10-21", "mayotte")
t = text(a["rows"])
check("马约特有轮廓且科摩罗声索", a["probe"] is not None and "科摩罗" in t and "31/4" in t, t[:160])
check("马约特不另铺法国实控", not any(i["id"] == "mayotte-control" for i in feats("1976-10-21")) and any(i["id"] == "mayotte-claim" for i in feats("1976-10-21")), "dash")
check("1994-11-27 还没有第 49/18 号决议", "49/18" not in text(area("1994-11-27", "mayotte")["rows"]), "pre")
check("1994-11-28 写入第 49/18 号决议", "49/18" in text(area("1994-11-28", "mayotte")["rows"]), "post")

a = area("2025-03-19", "sabah")
t = text(a["rows"])
check("沙巴画出且菲律宾声索", a["probe"] is not None and "菲律宾" in t and "北婆罗洲" in t, t[:140])
check("沙巴不另铺马来西亚实控", not any(i["id"] == "sabah-control" for i in feats("2025-03-19")), "nofill")
check("照会前一天还没有沙巴层", area("2025-03-18", "sabah")["rows"] == [], "before")

a = area("2025-05-19", "mbanie")
t = text(a["rows"])
check("姆巴涅判决日主权归赤道几内亚、撤出日待考", a["probe"] is not None and "赤道几内亚" in t and "待考" in t and "加蓬" in t, t[:180])
check("姆巴涅仍填加蓬直到撤出日核对", any(i["id"] == "mbanie-control" for i in feats("2025-05-19")), "fill")

a = area("2022-06-14", "hans")
t = text(a["rows"])
check("汉斯岛画出且不填色", a["probe"] is not None and "不填色" in t and "生效日待考" in t, t[:160])
check("汉斯岛没有实控填色", not any(i["id"] == "hans-control" for i in feats("2022-06-14")), "nofill")
check("签署前一天还没有汉斯岛层", area("2022-06-13", "hans")["rows"] == [], "before")

print(f"FAILS {len(fails)}")
for f in fails:
    print(" -", f)
sys.exit(1 if fails else 0)

"""马修和亨特、纳瓦萨、佩雷希尔、勃朗峰、鸟岛、马奇亚斯海豹岛。

用法：WHA_PORT=8792 python3 tools/accept/next_batch16.py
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


a = area("2026-02-10", "matthew_hunter")
t = text(a["rows"])
check("马修和亨特画出且法国主张", a["probe"] is not None and "法国" in t and "没有谈割让" in t, t[:160])
check("2026-02-10 还没有瓦努阿图总理府新闻稿", "总理府" not in t, t[:80])
t = text(area("2026-09-02", "matthew_hunter")["rows"])
check("2026-09-02 瓦努阿图声索且没有判决", "瓦努阿图" in t and "没有判决" in t, t[:160])

a = area("1946-10-04", "navassa")
t = text(a["rows"])
check("纳瓦萨画出且海地声索", a["probe"] is not None and "美国" in t and "海地" in t, t[:140])
check("2026-03-31 国务院名单仍记美国主权", "2026-03-31" in text(area("2026-03-31", "navassa")["rows"]), "state")

a = area("2002-07-20", "perejil")
t = text(a["rows"])
check("佩雷希尔画出且不填成一方", a["probe"] is not None and "不把岛填成一方" in t and not any(i["id"] == "perejil-control" for i in feats("2002-07-20")), t[:160])

a = area("2021-05-06", "mont_blanc")
t = text(a["rows"])
check("勃朗峰不画", a["probe"] is None and "不画" in t and "意大利" in t and "三公里" in t, t[:140])

a = area("1865-06-30", "isla_de_aves")
t = text(a["rows"])
check("鸟岛画出且裁决归委内瑞拉", a["probe"] is not None and "委内瑞拉" in t and "待考" in t, t[:140])

a = area("2025-09-29", "machias_seal")
t = text(a["rows"])
check("马奇亚斯海豹岛不画", a["probe"] is None and "不画" in t and "美国" in t and "加拿大" in t, t[:140])

print(f"FAILS {len(fails)}")
for f in fails:
    print(" -", f)
sys.exit(1 if fails else 0)

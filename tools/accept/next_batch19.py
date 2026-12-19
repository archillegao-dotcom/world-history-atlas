"""坦噶尼喀、卢安达—乌隆迪、西萨摩亚、新几内亚、叙利亚黎巴嫩、伊拉克。

用法：WHA_PORT=8792 python3 tools/accept/next_batch19.py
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


check("坦噶尼喀不画", area("1922-07-20", "tanganyika")["probe"] is None and "不画" in text(area("1922-07-20", "tanganyika")["rows"]), "tg")
check("1961-11-05 还不写独立日提前", "1961-12-09" not in text(area("1961-11-05", "tanganyika")["rows"]), "pre")
check("1961-12-09 坦噶尼喀托管终止", "1961-12-09" in text(area("1961-12-09", "tanganyika")["rows"]) and "停止生效" in text(area("1961-12-09", "tanganyika")["rows"]), "ind")

check("卢安达—乌隆迪不画", area("1946-12-13", "ruanda_urundi")["probe"] is None and "比利时" in text(area("1946-12-13", "ruanda_urundi")["rows"]), "ru")
check("1962-07-01 卢旺达和布隆迪独立", "卢旺达" in text(area("1962-07-01", "ruanda_urundi")["rows"]) and "布隆迪" in text(area("1962-07-01", "ruanda_urundi")["rows"]), "ind")

check("西萨摩亚不画", area("1920-12-17", "western_samoa")["probe"] is None and "新西兰" in text(area("1920-12-17", "western_samoa")["rows"]), "ws")
check("1962-01-01 西萨摩亚独立", "1962-01-01" in text(area("1962-01-01", "western_samoa")["rows"]), "ind")

check("新几内亚不画且不含巴布亚", area("1946-12-13", "new_guinea_trust")["probe"] is None and "不包括" in area("1946-12-13", "new_guinea_trust")["precision_zh"], "ng")
check("1975-09-16 新几内亚托管终止", "1975-09-16" in text(area("1975-09-16", "new_guinea_trust")["rows"]), "ind")

t = text(area("1945-10-24", "syria_lebanon_mandate")["rows"])
check("1945-10-24 叙利亚黎巴嫩不把会员日写成终止日", "不是国联文件里写出的委任统治终止日" in t, t[:160])
t = text(area("1946-04-18", "syria_lebanon_mandate")["rows"])
check("1946-04-18 终止日待考且不选边", "待考" in t and "不在" in t, t[:160])

t = text(area("1932-10-03", "iraq_mandate")["rows"])
check("1932-10-03 伊拉克加入国联", area("1932-10-03", "iraq_mandate")["probe"] is None and "1932-10-03" in t and "不画" in t, t[:160])
t = text(area("1946-04-09", "iraq_mandate")["rows"])
check("伊拉克独立年份冲突不选边", "1923" in t and "不选边" in t, t[:160])

print(f"FAILS {len(fails)}")
for f in fails:
    print(" -", f)
sys.exit(1 if fails else 0)

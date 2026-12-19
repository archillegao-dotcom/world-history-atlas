"""西南非洲、巴勒斯坦委任统治、太平洋托管、瑙鲁、多哥兰和喀麦隆。

用法：WHA_PORT=8792 python3 tools/accept/next_batch18.py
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


a = area("1920-12-17", "south_west_africa")
t = text(a["rows"])
check("西南非洲不画且委任统治", a["probe"] is None and "1920-12-17" in t and "不画" in t and "2145" not in t, t[:160])
check("1966-10-27 委任统治终止", "2145" in text(area("1966-10-27", "south_west_africa")["rows"]) and "终止" in text(area("1966-10-27", "south_west_africa")["rows"]), "2145")
check("1990-03-21 纳米比亚独立", "1990-03-21" in text(area("1990-03-21", "south_west_africa")["rows"]), "nam")

a = area("1922-07-24", "palestine_mandate")
t = text(a["rows"])
check("1922-07-24 巴勒斯坦委任尚未生效", a["probe"] is None and "不写成已经施行" in t, t[:160])
check("1923-09-29 巴勒斯坦委任生效", "生效" in text(area("1923-09-29", "palestine_mandate")["rows"]), "in force")
check("1948-05-14 仍记委任统治", "英国" in text(area("1948-05-14", "palestine_mandate")["rows"]), "eve")
check("1948-05-15 委任统治终止", "终止" in text(area("1948-05-15", "palestine_mandate")["rows"]) and "英国" not in text([r for r in area("1948-05-15", "palestine_mandate")["rows"] if r.get("role")=="control"]), "end")

a = area("1947-07-18", "pacific_trust")
t = text(a["rows"])
check("太平洋托管不画且美国管理", a["probe"] is None and "美国" in t and "1947-07-18" in t and "不画" in t, t[:160])
check("1986-10-21 马绍尔不再托管", "马绍尔" in text(area("1986-10-21", "pacific_trust")["rows"]), "mh")
check("1990-12-22 安理会确认三地终止", "683" in text(area("1990-12-22", "pacific_trust")["rows"]), "683")
check("1994-10-01 帕劳托管终止", "帕劳" in text(area("1994-10-01", "pacific_trust")["rows"]) and "1994-11-10" in text(area("1994-10-01", "pacific_trust")["rows"]), "palau")

a = area("1920-12-17", "nauru")
t = text(a["rows"])
check("瑙鲁画出且委任统治", a["probe"] is not None and "1920-12-17" in t and "还没有签订" in t, t[:160])
check("1968-01-31 瑙鲁独立", "1968-01-31" in text(area("1968-01-31", "nauru")["rows"]) and "瑙鲁" in text(area("1968-01-31", "nauru")["rows"]), "ind")
check("1967-12-19 还没有写成已经独立", "独立日起" not in text(area("1967-12-19", "nauru")["rows"]), "pre")

check("英管多哥兰不画", area("1922-07-20", "togoland_british")["probe"] is None and "不画" in text(area("1922-07-20", "togoland_british")["rows"]), "bt")
check("1957-03-06 英管多哥兰并入加纳", "1957-03-06" in text(area("1957-03-06", "togoland_british")["rows"]), "gh")
check("法管多哥兰 1960-04-27 独立", "1960-04-27" in text(area("1960-04-27", "togoland_french")["rows"]), "tg")
check("法管喀麦隆 1960-01-01 独立", "1960-01-01" in text(area("1960-01-01", "cameroons_french")["rows"]), "cm")
check("英管喀麦隆 1961-06-01 北部结束", "1961-06-01" in text(area("1961-06-01", "cameroons_british")["rows"]), "n")
check("英管喀麦隆 1961-10-01 南部结束", "1961-10-01" in text(area("1961-10-01", "cameroons_british")["rows"]), "s")

print(f"FAILS {len(fails)}")
for f in fails:
    print(" -", f)
sys.exit(1 if fails else 0)

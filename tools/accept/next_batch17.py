"""萨尔、但泽、的里雅斯特、新赫布里底、坎顿和恩德伯里、巴拿马运河区。

用法：WHA_PORT=8792 python3 tools/accept/next_batch17.py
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


a = area("1925-06-01", "saar")
t = text(a["rows"])
check("萨尔不画且国际联盟受托", a["probe"] is None and "国际联盟" in t and "第 49 条" in t and "不画" in t, t[:160])
check("1935-03-01 萨尔回到德国治理", "1935-03-01" in text(area("1935-03-01", "saar")["rows"]) and "德国" in text(area("1935-03-01", "saar")["rows"]), "1935")
check("1957-01-01 基本法适用于萨尔", "1957-01-01" in text(area("1957-01-01", "saar")["rows"]), "1957")

a = area("1925-06-01", "danzig")
t = text(a["rows"])
check("但泽不画且自由市", a["probe"] is None and "自由市" in t and "1920-11-15" in t, t[:160])
check("1939-09-01 但泽单方法律", "单方" in text(area("1939-09-01", "danzig")["rows"]), "1939")
check("1945-08-02 但泽由波兰行政", "波兰" in text(area("1945-08-02", "danzig")["rows"]) and "最后划定" in text(area("1945-08-02", "danzig")["rows"]), "1945")

a = area("1947-09-15", "trieste")
t = text(a["rows"])
check("的里雅斯特不画且自由区", a["probe"] is None and "自由区" in t and "不画" in t, t[:160])
check("1954-10-05 备忘录交出行政", "1954-10-05" in text(area("1954-10-05", "trieste")["rows"]) and "南斯拉夫" in text(area("1954-10-05", "trieste")["rows"]), "1954")
check("1977-04-03 奥西莫生效", "1977-04-03" in text(area("1977-04-03", "trieste")["rows"]) and "不是生效日" in text(area("1977-04-03", "trieste")["rows"]), "1977")

a = area("1907-01-09", "new_hebrides")
t = text(a["rows"])
check("新赫布里底不画且共同影响", a["probe"] is None and "共同影响" in t and "不画" in t, t[:160])
check("1980-07-30 共管停止", "1980-07-30" in text(area("1980-07-30", "new_hebrides")["rows"]) and "瓦努阿图" in text(area("1980-07-30", "new_hebrides")["rows"]), "1980")

a = area("1939-04-06", "canton_enderbury")
t = text(a["rows"])
check("坎顿和恩德伯里画出且不填成一方", a["probe"] is not None and "共同管制" in t and not any(i["id"] == "canton_enderbury-control" for i in feats("1939-04-06")), t[:160])
check("1979-07-12 两岛列入基里巴斯", "基里巴斯" in text(area("1979-07-12", "canton_enderbury")["rows"]), "kir")
check("1983-09-23 美国承认生效", "1983-09-23" in text(area("1983-09-23", "canton_enderbury")["rows"]), "treaty")
check("1983-09-22 还没有写成条约生效", "1983-09-23" not in text(area("1983-09-22", "canton_enderbury")["rows"]), "pre")

a = area("1904-02-26", "panama_canal_zone")
t = text(a["rows"])
check("运河区不画且没有写成割让", a["probe"] is None and "没有写成把主权割让" in t and "不画" in t, t[:160])
check("1947-09-15 的里雅斯特还不写 1954 年备忘录", "1954" not in text(area("1947-09-15", "trieste")["rows"]), "pre")
check("1979-10-01 1903 年专约终止", "1903 年专约终止" in text(area("1979-10-01", "panama_canal_zone")["rows"]), "1979")
check("1999-12-31 条约权利终止", "1999-12-31" in text(area("1999-12-31", "panama_canal_zone")["rows"]), "1999")
check("1904-02-25 还没有运河区层", area("1904-02-25", "panama_canal_zone")["rows"] == [], "before")

print(f"FAILS {len(fails)}")
for f in fails:
    print(" -", f)
sys.exit(1 if fails else 0)

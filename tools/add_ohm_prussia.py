"""补 OpenHistoricalMap 里 HistoGIS 结束之后的普鲁士各省。

只收带起止日期、且没有另标非 CC0 许可的关系。
和已经画上的同名省重叠的日子，从已有结束日之后再画。
"""
from __future__ import annotations

import json
from pathlib import Path

from shapely.geometry import Point, shape

from add_ohm_admin import as_span, fetch, polygon_of
from build_europe_admin import clean_geom, dump_geom

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "curated" / "geom" / "europe_admin.geojson"
# 必须落点, 不能落点
KOENIGSBERG = (20.510, 54.710)
STETTIN = (14.553, 53.429)
POTSDAM = (13.064, 52.391)
BERLIN = (13.405, 52.520)
MAGDEBURG = (11.627, 52.120)
BRESLAU = (17.038, 51.107)
KASSEL = (9.479, 51.312)
MAINZ = (8.247, 49.993)
COLOGNE = (6.960, 50.938)
MUENSTER = (7.626, 51.960)
HANOVER = (9.732, 52.375)
KIEL = (10.122, 54.323)
PILA = (16.738, 53.151)
POZNAN = (16.925, 52.406)
SIGMARINGEN = (9.216, 48.086)

META = {
    2855667: ("东普鲁士", KOENIGSBERG, [STETTIN]),
    2855640: ("东普鲁士", KOENIGSBERG, []),
    2691479: ("东普鲁士", KOENIGSBERG, []),
    2855639: ("东普鲁士", KOENIGSBERG, []),
    2855636: ("东普鲁士", KOENIGSBERG, []),
    2692539: ("东普鲁士", KOENIGSBERG, []),
    2693088: ("东普鲁士", KOENIGSBERG, []),
    2694035: ("波美拉尼亚", STETTIN, [KOENIGSBERG]),
    2942206: ("波美拉尼亚", STETTIN, []),
    2694044: ("波美拉尼亚", STETTIN, []),
    2691582: ("勃兰登堡", POTSDAM, [BERLIN]),
    2694831: ("勃兰登堡", POTSDAM, [BERLIN]),
    2806722: ("勃兰登堡", POTSDAM, [BERLIN]),
    2694818: ("勃兰登堡", POTSDAM, [BERLIN]),
    2694830: ("勃兰登堡", POTSDAM, [BERLIN]),
    2694829: ("勃兰登堡", POTSDAM, [BERLIN]),
    2692587: ("萨克森省", MAGDEBURG, [BRESLAU]),
    2806726: ("萨克森省", MAGDEBURG, []),
    2748641: ("萨克森省", MAGDEBURG, []),
    2745182: ("萨克森省", MAGDEBURG, []),
    2806983: ("萨克森省", MAGDEBURG, []),
    2806719: ("萨克森省", MAGDEBURG, []),
    2694853: ("萨克森省", MAGDEBURG, []),
    2856587: ("萨克森省", MAGDEBURG, []),
    2747844: ("西里西亚", BRESLAU, [MAGDEBURG]),
    2747846: ("西里西亚", BRESLAU, []),
    2857457: ("西里西亚", BRESLAU, []),
    2747845: ("西里西亚", BRESLAU, []),
    2746247: ("黑森-拿骚", KASSEL, [MAINZ, COLOGNE]),
    2690499: ("黑森-拿骚", KASSEL, [MAINZ]),
    2745180: ("黑森-拿骚", KASSEL, [MAINZ]),
    2690500: ("黑森-拿骚", KASSEL, [MAINZ]),
    2746246: ("莱茵省", COLOGNE, [MUENSTER, KASSEL]),
    2690378: ("莱茵省", COLOGNE, [MUENSTER]),
    2690504: ("莱茵省", COLOGNE, [MUENSTER]),
    2690503: ("莱茵省", COLOGNE, [MUENSTER]),
    2747935: ("莱茵省", COLOGNE, [MUENSTER]),
    2747934: ("莱茵省", COLOGNE, [MUENSTER]),
    2690428: ("威斯特法伦", MUENSTER, [COLOGNE, KASSEL]),
    2745233: ("汉诺威", HANOVER, [KIEL]),
    2745100: ("汉诺威", HANOVER, []),
    2691489: ("汉诺威", HANOVER, []),
    2745181: ("汉诺威", HANOVER, []),
    2748671: ("汉诺威", HANOVER, []),
    2857503: ("汉诺威", HANOVER, []),
    2806982: ("汉诺威", HANOVER, []),
    2856511: ("石勒苏益格-荷尔斯泰因", KIEL, [HANOVER]),
    2856514: ("石勒苏益格-荷尔斯泰因", KIEL, []),
    2856513: ("石勒苏益格-荷尔斯泰因", KIEL, []),
    2694718: ("波森-西普鲁士", PILA, [POZNAN, KOENIGSBERG]),
    2661247: ("霍亨索伦", SIGMARINGEN, [(9.182, 48.775)]),
}
NOTE = (
    "OpenHistoricalMap 关系，数据库为 CC0。只收带起止日期、且没有另标非 CC0 许可的关系。"
    "普鲁士各省在 HistoGIS 已经画到的年份不重复。这里补的是那之后、到 1945 年前后的省。"
    "省会落点对不上的关系没有收。柏林如果落在勃兰登堡多边形里，那一份也不收。"
)
GAP = (
    "OpenHistoricalMap 补了 HistoGIS 结束之后的普鲁士各省，大约 1919/1920 年至 1945 年。"
    "勃兰登堡这些关系把柏林包在省里，柏林自 1881 年起不是勃兰登堡的一部分，所以不收。"
    "西里西亚只有 1938–1941 年的关系。1919 年至 1938 年的西里西亚，以及南斯拉夫王国的巴纳特省，OHM 没有带起止日期的多边形。"
    "芬兰的省、1918–1938 年的斯洛伐克、1922 年以后的维也纳，这一轮在 OHM 里没有带起止日期的一级区划。"
)


def clip_start(features, name: str, start: str, end: str, capital: tuple[float, float]) -> str | None:
    """只让开已经盖住省会的同名区划。波兰的波美拉尼亚省和捷克的西里西亚不挡普鲁士的同名省。"""
    point = Point(*capital)
    for feat in features:
        prop = feat["properties"]
        if prop.get("name") != name:
            continue
        if not (prop.get("from", "9999") < end and start < prop.get("until", "")):
            continue
        if shape(feat["geometry"]).covers(point):
            start = max(start, prop["until"])
    if not start < end:
        return None
    return start


def main():
    data = json.loads(OUT.read_text(encoding="utf-8"))
    drop = {f"ohm-{i}" for i in META}
    features = [feat for feat in data["features"] if feat["properties"].get("id") not in drop]
    parsed = []
    for element in fetch(list(META)):
        tags = element.get("tags") or {}
        lic = (tags.get("license") or tags.get("licence") or "").lower()
        if lic and "cc0" not in lic:
            print("skip license", element["id"], lic)
            continue
        span = as_span(tags.get("start_date") or "", tags.get("end_date") or "")
        geom = clean_geom(polygon_of(element), 0.03) if span else None
        if geom is None or span is None:
            print("skip geom", element["id"], tags.get("name"))
            continue
        zh, must, banned = META[element["id"]]
        if not geom.covers(Point(*must)):
            print("skip capital", element["id"], tags.get("name"), zh)
            continue
        if any(geom.covers(Point(*pt)) for pt in banned):
            print("skip banned", element["id"], tags.get("name"), zh)
            continue
        parsed.append((span[0], element["id"], span, geom, tags.get("name") or zh, zh, must))
    parsed.sort()
    added = []
    for _start, eid, span, geom, name_src, zh, must in parsed:
        start = clip_start(features, zh, span[0], span[1], must)
        if start is None:
            print("skip overlap", eid, zh, span)
            continue
        feat = {
            "type": "Feature",
            "properties": {
                "id": f"ohm-{eid}",
                "name_src": name_src,
                "name": zh,
                "kind": "省",
                "nominal": "普鲁士",
                "from": start,
                "until": span[1],
                "source_id": "ohm",
                "license": "CC0",
                "url": f"https://www.openhistoricalmap.org/relation/{eid}",
                "precision": NOTE,
            },
            "geometry": dump_geom(geom),
        }
        features.append(feat)
        added.append(feat)
        print("add", eid, zh, start, span[1])
    units = [(shape(feat["geometry"]), feat["properties"]) for feat in added]
    checks = [
        ("1930-06-01", *KOENIGSBERG, "东普鲁士"),
        ("1930-06-01", *STETTIN, "波美拉尼亚"),
        ("1930-06-01", *POTSDAM, None),
        ("1930-06-01", *BERLIN, None),
        ("1930-06-01", *MAGDEBURG, "萨克森省"),
        ("1930-06-01", *MUENSTER, "威斯特法伦"),
        ("1930-06-01", *COLOGNE, "莱茵省"),
        ("1930-06-01", *KASSEL, "黑森-拿骚"),
        ("1930-06-01", *HANOVER, "汉诺威"),
        ("1930-06-01", *KIEL, "石勒苏益格-荷尔斯泰因"),
        ("1930-06-01", *PILA, "波森-西普鲁士"),
        ("1930-06-01", *POZNAN, None),
        ("1925-06-01", *SIGMARINGEN, "霍亨索伦"),
        ("1938-06-01", *BRESLAU, "西里西亚"),
        ("1914-06-01", *KOENIGSBERG, None),
        ("1943-06-01", *KOENIGSBERG, "东普鲁士"),
        ("1943-06-01", *COLOGNE, "莱茵省"),
    ]
    failed = False
    for day, lon, lat, expect in checks:
        point = Point(lon, lat)
        hits = [prop["name"] for geom, prop in units if prop["from"] <= day < prop["until"] and geom.covers(point)]
        got = hits[0] if len(hits) == 1 else (None if not hits else hits)
        ok = got == expect
        print(("OK" if ok else "DIFF"), day, expect, got)
        failed = failed or not ok
    if failed:
        raise SystemExit(1)
    data["features"] = features
    gaps = [item for item in data.get("gaps") or [] if not item.startswith("OpenHistoricalMap 补了 HistoGIS")]
    gaps.append(GAP)
    data["gaps"] = gaps
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("added", len(added))


if __name__ == "__main__":
    main()

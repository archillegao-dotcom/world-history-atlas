"""补 OpenHistoricalMap 里 1918 年以后的德意志各邦，以及 1969–1992 年的斯洛伐克。

只收带起止日期、且没有另标非 CC0 许可的关系。
和已经画上的同名区划重叠的那几天，从已有结束日之后再画。
"""
from __future__ import annotations

import json
from pathlib import Path

from shapely.geometry import Point, shape

from add_ohm_admin import as_span, fetch, polygon_of
from build_europe_admin import clean_geom, dump_geom

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "curated" / "geom" / "europe_admin.geojson"
# id, 中文名, 类别, 所属, 必须落在里面的点, 绝不能落进去的点
META = {
    2661270: ("符腾堡", "邦", "德意志", (9.182, 48.775), [(11.575, 48.137)]),
    2661248: ("巴登", "邦", "德意志", (8.404, 49.007), [(9.182, 48.775)]),
    2661278: ("符腾堡-巴登", "邦", "德意志", (9.182, 48.775), [(7.842, 47.999)]),
    2661279: ("符腾堡-霍亨索伦", "邦", "德意志", (9.057, 48.521), [(9.182, 48.775)]),
    2661277: ("巴登", "邦", "德意志", (7.842, 47.999), [(8.404, 49.007), (9.182, 48.775)]),
    2690322: ("巴登-符腾堡", "邦", "德意志", (9.182, 48.775), []),
    2687406: ("巴伐利亚", "邦", "德意志", (11.575, 48.137), [(9.182, 48.775)]),
    2694418: ("巴伐利亚", "邦", "德意志", (11.575, 48.137), []),
    2661374: ("巴伐利亚", "邦", "德意志", (11.575, 48.137), []),
    2693420: ("巴伐利亚", "邦", "德意志", (11.575, 48.137), []),
    2856995: ("巴伐利亚", "邦", "德意志", (11.575, 48.137), []),
    2856996: ("巴伐利亚", "邦", "德意志", (11.575, 48.137), []),
    2856997: ("巴伐利亚", "邦", "德意志", (11.575, 48.137), []),
    2690418: ("绍姆堡-利珀", "邦", "德意志", (9.049, 52.260), []),
    2690429: ("利珀", "邦", "德意志", (8.879, 51.938), []),
    2690433: ("黑森", "邦", "德意志", (8.651, 49.872), [(11.575, 48.137)]),
    2746244: ("黑森", "邦", "德意志", (8.651, 49.872), []),
    2690501: ("黑森-普法尔茨", "邦", "德意志", (8.247, 49.993), [(8.651, 49.872)]),
    2690502: ("莱茵兰-黑森-拿骚", "邦", "德意志", (8.242, 50.082), [(8.651, 49.872)]),
    2690508: ("莱茵兰-普法尔茨", "邦", "德意志", (8.247, 49.993), [(8.651, 49.872)]),
    2690507: ("莱茵兰-普法尔茨", "邦", "德意志", (8.247, 49.993), [(8.651, 49.872)]),
    2690515: ("莱茵兰-普法尔茨", "邦", "德意志", (8.247, 49.993), [(8.651, 49.872), (8.682, 50.110)]),
    2690505: ("黑森", "邦", "德意志", (8.682, 50.110), [(8.247, 49.993)]),
    2694820: ("梅克伦堡-什未林", "邦", "德意志", (11.414, 53.635), [(13.063, 53.362)]),
    2694119: ("梅克伦堡-施特雷利茨", "邦", "德意志", (13.063, 53.362), [(11.414, 53.635)]),
    2691477: ("梅克伦堡", "邦", "德意志", (11.414, 53.635), []),
    2694819: ("梅克伦堡", "邦", "德意志", (11.414, 53.635), []),
    2808181: ("梅克伦堡-前波美拉尼亚", "邦", "德意志", (11.414, 53.635), []),
    2695362: ("梅克伦堡-前波美拉尼亚", "邦", "德意志", (12.140, 54.092), []),
    2691487: ("不伦瑞克", "邦", "德意志", (10.526, 52.269), []),
    2806979: ("不伦瑞克", "邦", "德意志", (10.526, 52.269), []),
    2856533: ("不伦瑞克", "邦", "德意志", (10.526, 52.269), []),
    2691493: ("奥尔登堡", "邦", "德意志", (8.214, 53.143), []),
    2691492: ("奥尔登堡", "邦", "德意志", (8.214, 53.143), []),
    2693286: ("施瓦茨堡-鲁多尔施塔特", "邦", "德意志", (11.341, 50.717), []),
    2693287: ("施瓦茨堡-松德斯豪森", "邦", "德意志", (10.870, 51.370), []),
    2695309: ("罗伊斯", "邦", "德意志", (12.082, 50.880), []),
    2696187: ("萨克森-迈宁根", "邦", "德意志", (10.415, 50.567), []),
    2696188: ("萨克森-魏玛-艾森纳赫", "邦", "德意志", (11.324, 50.979), []),
    2696197: ("萨克森-阿尔滕堡", "邦", "德意志", (12.434, 50.985), []),
    2696202: ("图林根", "邦", "德意志", (11.324, 50.979), [(11.029, 50.978)]),
    2745091: ("图林根", "邦", "德意志", (11.324, 50.979), []),
    2745193: ("图林根", "邦", "德意志", (11.029, 50.978), []),
    2692302: ("图林根", "邦", "德意志", (11.029, 50.978), []),
    2696236: ("萨克森", "邦", "德意志", (13.738, 51.051), []),
    2856631: ("萨克森", "邦", "德意志", (13.738, 51.051), []),
    2856885: ("萨克森", "邦", "德意志", (13.738, 51.051), []),
    2856884: ("萨克森", "邦", "德意志", (13.738, 51.051), []),
    2692301: ("萨克森", "邦", "德意志", (13.738, 51.051), []),
    2856581: ("安哈尔特", "邦", "德意志", (12.246, 51.831), []),
    2856580: ("安哈尔特", "邦", "德意志", (12.246, 51.831), []),
    2856579: ("安哈尔特", "邦", "德意志", (12.246, 51.831), []),
    2856586: ("萨克森-安哈尔特", "邦", "德意志", (11.627, 52.120), []),
    2856585: ("萨克森-安哈尔特", "邦", "德意志", (11.627, 52.120), []),
    2857111: ("汉堡", "邦", "德意志", (9.993, 53.551), []),
    2857112: ("汉堡", "邦", "德意志", (9.993, 53.551), []),
    2692825: ("不来梅", "邦", "德意志", (8.801, 53.079), []),
    2694812: ("斯洛伐克", "共和国", "捷克斯洛伐克", (17.107, 48.148), [(14.421, 50.087), (16.608, 49.195)]),
}
NOTE = (
    "OpenHistoricalMap 关系，数据库为 CC0。只收带起止日期、且没有另标非 CC0 许可的关系。"
    "1918 年以后的德意志各邦按关系上的起止日画。同名区划已经画到的那一天不重复。"
    "斯洛伐克是 1969-01-01 至 1992-12-31 的联邦共和国。捷克那一半没有对应关系，仍待考。"
)
GAP = (
    "OpenHistoricalMap 补了 1918 年至 1952 年前后的德意志各邦，巴登-符腾堡画到 1967-10-03，"
    "莱茵兰-普法尔茨画到 2003-12-31，黑森画到 2011-05-31，不来梅画到 2010-01-01。"
    "斯洛伐克共和国 1969-01-01 至 1992-12-31。同期的捷克共和国没有带起止日期的关系，待考。"
    "芬兰的省、挪威、葡萄牙、匈牙利、罗马尼亚、斯洛文尼亚和马其顿这一轮仍没有可商用再分发的历史一级区划。"
)


def clip_start(features, name: str, start: str, end: str) -> str | None:
    for feat in features:
        prop = feat["properties"]
        if prop.get("name") != name:
            continue
        if prop.get("from", "9999") < end and start < prop.get("until", ""):
            start = max(start, prop["until"])
    if not start < end:
        return None
    return start


def main():
    data = json.loads(OUT.read_text(encoding="utf-8"))
    drop = {f"ohm-{i}" for i in META}
    features = [feat for feat in data["features"] if feat["properties"].get("id") not in drop]
    elements = fetch(list(META))
    parsed = []
    for element in elements:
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
        zh, kind, nominal, must, banned = META[element["id"]]
        if not geom.covers(Point(*must)) or any(geom.covers(Point(lon, lat)) for lon, lat in banned):
            print("skip city", element["id"], tags.get("name"))
            continue
        parsed.append((span[0], element["id"], span, geom, tags.get("name") or zh, zh, kind, nominal))
    parsed.sort()
    added = []
    for _start, eid, span, geom, name_src, zh, kind, nominal in parsed:
        start = clip_start(features, zh, span[0], span[1])
        if start is None:
            print("skip overlap", eid, zh)
            continue
        feat = {
            "type": "Feature",
            "properties": {
                "id": f"ohm-{eid}",
                "name_src": name_src,
                "name": zh,
                "kind": kind,
                "nominal": nominal,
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
        ("1925-06-01", 11.575, 48.137, "巴伐利亚"),
        ("1925-06-01", 9.182, 48.775, "符腾堡"),
        ("1925-06-01", 8.404, 49.007, "巴登"),
        ("1925-06-01", 13.738, 51.051, "萨克森"),
        ("1925-06-01", 8.651, 49.872, "黑森"),
        ("1925-06-01", 8.247, 49.993, "黑森"),
        ("1948-06-01", 9.182, 48.775, "符腾堡-巴登"),
        ("1948-06-01", 9.057, 48.521, "符腾堡-霍亨索伦"),
        ("1948-06-01", 7.842, 47.999, "巴登"),
        ("1955-06-01", 9.182, 48.775, "巴登-符腾堡"),
        ("1950-06-01", 8.247, 49.993, "莱茵兰-普法尔茨"),
        ("1950-06-01", 8.682, 50.110, "黑森"),
        ("1970-06-01", 17.107, 48.148, "斯洛伐克"),
        ("1970-06-01", 14.421, 50.087, None),
        ("1910-06-01", 11.575, 48.137, None),
    ]
    failed = False
    for day, lon, lat, expect in checks:
        point = Point(lon, lat)
        hits = [prop["name"] for geom, prop in units if prop["from"] <= day < prop["until"] and geom.covers(point)]
        got = hits[0] if len(hits) == 1 else hits
        ok = got == expect or (expect is not None and got == [expect])
        # 1910 must not be drawn by this batch
        if expect is None:
            ok = got == [] or got is None
            got = None if got == [] else got
        print(("OK" if ok else "DIFF"), day, expect, got)
        failed = failed or not ok
    if failed:
        raise SystemExit(1)
    data["features"] = features
    gaps = [item for item in data.get("gaps") or [] if "OpenHistoricalMap 补了 1918 年" not in item]
    gaps.append(GAP)
    data["gaps"] = gaps
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("added", len(added))


if __name__ == "__main__":
    main()

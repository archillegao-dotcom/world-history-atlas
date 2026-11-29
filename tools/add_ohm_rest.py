"""补 OpenHistoricalMap 里已经对上城市的零散一级区划。

南斯拉夫四个共和国、荷兰五段省界、瑞士三个州。
关系上标了非 CC0 许可的不收。不成套的国家仍待考。
"""
from __future__ import annotations

import json
from pathlib import Path

from shapely.geometry import Point, shape

from add_ohm_admin import as_span, fetch, polygon_of
from build_europe_admin import clean_geom, dump_geom

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "curated" / "geom" / "europe_admin.geojson"
META = {
    2744519: ("波斯尼亚和黑塞哥维那", "共和国", "南斯拉夫"),
    2744684: ("克罗地亚", "共和国", "南斯拉夫"),
    2744855: ("塞尔维亚", "共和国", "南斯拉夫"),
    2877325: ("黑山", "共和国", "南斯拉夫"),
    2879796: ("克罗地亚", "共和国", "南斯拉夫"),
    2855625: ("塞尔维亚", "共和国", "南斯拉夫"),
    2694631: ("黑山", "共和国", "南斯拉夫"),
    2897135: ("弗里斯兰", "省", "荷兰"),
    2897551: ("北荷兰", "省", "荷兰"),
    2806746: ("林堡", "省", "荷兰"),
    2896804: ("上艾瑟尔", "省", "荷兰"),
    2976945: ("乌得勒支", "省", "荷兰"),
    2852085: ("格劳宾登", "州", "瑞士"),
    2852091: ("提契诺", "州", "瑞士"),
    2748492: ("纳沙泰尔", "州", "瑞士"),
}
NOTE = (
    "OpenHistoricalMap 关系，数据库为 CC0。只收带起止日期、且没有另标非 CC0 许可的关系。"
    "南斯拉夫只收了四个共和国。斯洛文尼亚、马其顿和南斯拉夫王国巴纳特省在 OHM 没有带起止日期的多边形，仍待考。"
    "荷兰另收乌得勒支 1819-10-01 至 1821-01-01。其余省和其余年份没有同时带起止日期的关系，仍待考。"
    "瑞士另收纳沙泰尔 1814-06-03 至 1848-03-01。没有终止日期的州不收。商用需权利人同意的官方边界不收。"
    "挪威、葡萄牙、匈牙利、罗马尼亚再查 OHM、HistoGIS、Zenodo 和 Harvard Dataverse，没有明确 CC 许可的历史一级区划，仍待考。"
)


def main():
    data = json.loads(OUT.read_text(encoding="utf-8"))
    drop = {f"ohm-{i}" for i in META}
    features = [feat for feat in data["features"] if feat["properties"].get("id") not in drop]
    for element in fetch(list(META)):
        tags = element.get("tags") or {}
        lic = (tags.get("license") or tags.get("licence") or "").lower()
        if lic and "cc0" not in lic:
            print("skip", element["id"], lic)
            continue
        span = as_span(tags.get("start_date") or "", tags.get("end_date") or "")
        geom = clean_geom(polygon_of(element), 0.03) if span else None
        if geom is None or not span:
            print("skip geom", element["id"], tags.get("name"))
            continue
        zh, kind, nominal = META[element["id"]]
        features.append({
            "type": "Feature",
            "properties": {
                "id": f"ohm-{element['id']}",
                "name_src": tags.get("name") or zh,
                "name": zh,
                "kind": kind,
                "nominal": nominal,
                "from": span[0],
                "until": span[1],
                "source_id": "ohm",
                "license": "CC0",
                "url": f"https://www.openhistoricalmap.org/relation/{element['id']}",
                "precision": NOTE,
            },
            "geometry": dump_geom(geom),
        })
    data["features"] = features
    gaps = [item for item in data.get("gaps") or [] if "挪威、葡萄牙、匈牙利、罗马尼亚" not in item]
    gaps.append(NOTE)
    data["gaps"] = gaps
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    units = [(shape(f["geometry"]), f["properties"]) for f in features if f["properties"]["id"] in drop]
    checks = [
        ("1970-06-01", 15.981, 45.815, "克罗地亚"),
        ("1970-06-01", 20.457, 44.787, "塞尔维亚"),
        ("1970-06-01", 18.414, 43.856, "波斯尼亚和黑塞哥维那"),
        ("1970-06-01", 19.263, 42.441, "黑山"),
        ("1970-06-01", 14.506, 46.056, None),
        ("1900-06-01", 5.799, 53.202, "弗里斯兰"),
        ("1900-06-01", 4.904, 52.368, None),
        ("1945-06-01", 4.904, 52.368, "北荷兰"),
        ("1920-06-01", 5.691, 50.851, "林堡"),
        ("1850-06-01", 9.533, 46.850, "格劳宾登"),
        ("1850-06-01", 8.541, 47.377, None),
        ("1830-06-01", 6.93, 46.99, "纳沙泰尔"),
        ("1850-06-01", 6.93, 46.99, None),
        ("1820-06-01", 5.12, 52.09, "乌得勒支"),
        ("1830-06-01", 5.12, 52.09, None),
    ]
    for day, lon, lat, expect in checks:
        point = Point(lon, lat)
        hits = [(g.area, p["name"]) for g, p in units if p["from"] <= day < p["until"] and g.covers(point)]
        hits.sort()
        got = hits[0][1] if hits else None
        print(("OK" if got == expect else "DIFF"), day, expect, got)


if __name__ == "__main__":
    main()

"""补 1920–1924 年王国时期的斯洛文尼亚省。

OpenHistoricalMap 关系 2858098、2858750，数据库为 CC0。
两段几何不同，分开画。后一段从 1922-10-02 起，不和前一段叠在 10 月 1 日。
"""
from __future__ import annotations

import json
from pathlib import Path

from shapely.geometry import Point, shape

from add_ohm_admin import as_span, fetch, polygon_of
from build_europe_admin import clean_geom, dump_geom

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "curated" / "geom" / "europe_admin.geojson"
IDS = (2858098, 2858750)
NOTE = (
    "OpenHistoricalMap 关系，数据库为 CC0。只收带起止日期、且没有另标非 CC0 许可的关系。"
    "这是 1920-11-12 至 1924-12-03 的斯洛文尼亚省，不是后来的共和国，也不画到 1924 年以后。"
)
GAP = (
    "OpenHistoricalMap 补了 1920-11-12 至 1924-12-03 的斯洛文尼亚省。卢布尔雅那和马里博尔在这两段里。"
    "1924 年以后的斯洛文尼亚、南斯拉夫的马其顿、王国巴纳特省仍待考。"
)


def main():
    data = json.loads(OUT.read_text(encoding="utf-8"))
    drop = {f"ohm-{i}" for i in IDS}
    features = [feat for feat in data["features"] if feat["properties"].get("id") not in drop]
    added = []
    for element in fetch(list(IDS)):
        tags = element.get("tags") or {}
        lic = (tags.get("license") or tags.get("licence") or "").lower()
        if lic and "cc0" not in lic:
            raise SystemExit(f"license {element['id']} {lic}")
        span = as_span(tags.get("start_date") or "", tags.get("end_date") or "")
        geom = clean_geom(polygon_of(element), 0.03) if span else None
        if geom is None or span is None:
            raise SystemExit(f"geom {element['id']}")
        start, end = span
        if element["id"] == 2858750:
            start = "1922-10-02"
        feat = {
            "type": "Feature",
            "properties": {
                "id": f"ohm-{element['id']}",
                "name_src": tags.get("name") or "Pokrajina Slovenija",
                "name": "斯洛文尼亚",
                "kind": "省",
                "nominal": "南斯拉夫",
                "from": start,
                "until": end,
                "source_id": "ohm",
                "license": "CC0",
                "url": f"https://www.openhistoricalmap.org/relation/{element['id']}",
                "precision": NOTE,
            },
            "geometry": dump_geom(geom),
        }
        features.append(feat)
        added.append(feat)
    units = [(shape(feat["geometry"]), feat["properties"]) for feat in added]
    checks = [
        ("1921-06-01", 14.506, 46.056, "斯洛文尼亚"),
        ("1923-06-01", 14.506, 46.056, "斯洛文尼亚"),
        ("1923-06-01", 15.646, 46.554, "斯洛文尼亚"),
        ("1923-06-01", 15.981, 45.815, None),
        ("1925-06-01", 14.506, 46.056, None),
        ("1970-06-01", 14.506, 46.056, None),
    ]
    failed = False
    for day, lon, lat, expect in checks:
        point = Point(lon, lat)
        hits = [prop["name"] for geom, prop in units if prop["from"] <= day < prop["until"] and geom.covers(point)]
        got = hits[0] if len(hits) == 1 else (None if not hits else hits)
        print(("OK" if got == expect else "DIFF"), day, expect, got)
        failed = failed or got != expect
    if failed:
        raise SystemExit(1)
    data["features"] = features
    gaps = [item for item in data.get("gaps") or [] if not item.startswith("OpenHistoricalMap 补了 1920-11-12")]
    gaps.append(GAP)
    data["gaps"] = gaps
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("added", len(added))


if __name__ == "__main__":
    main()

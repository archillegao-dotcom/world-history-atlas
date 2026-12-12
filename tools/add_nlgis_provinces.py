"""追加 NLGis 的荷兰省界快照。

Boonstra，DANS doi:10.17026/DANS-XB9-T677，CC0。
文件是 1830、1860、1890、1920、1940、1950、1980 七个年份，坐标是荷兰 RD 的十分之一。
只画该年 1 月 1 日到次年 1 月 1 日，不把快照延伸到两个年份之间。
文件里只有编号。省名按省会落点核对，对不上的圩田公团不画。
OpenHistoricalMap 已经盖住整年的弗里斯兰和林堡不重复叠。
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import shapefile
from pyproj import Transformer
from shapely.geometry import Point, shape
from shapely.validation import make_valid

from build_europe_admin import clean_geom, dump_geom

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "curated" / "geom" / "europe_admin.geojson"
RAW = Path("/tmp/euadm/nlgis")
DOI = "https://doi.org/10.17026/DANS-XB9-T677"
# 已核对能读出 11 或 12 个面的那一份。同名文件在 DANS 里有重复件。
FILES = {
    1830: {"DBF": 274736, "SHP": 274730, "SHX": 274633},
    1860: {"DBF": 274696, "SHP": 274674, "SHX": 274615},
    1890: {"DBF": 274620, "SHP": 274590, "SHX": 274624},
    1920: {"DBF": 274705, "SHP": 274728, "SHX": 274725},
    1940: {"DBF": 274649, "SHP": 274630, "SHX": 274631},
    1950: {"DBF": 274634, "SHP": 274651, "SHX": 274607},
    1980: {"DBF": 274681, "SHP": 274638, "SHX": 274745},
}
# 编号按省会落点。12 是圩田公团，不是省。
CAPITALS = {
    "1": (6.5665, 53.2194),
    "2": (5.7999, 53.2012),
    "3": (6.5625, 52.9928),
    "4": (6.0944, 52.5125),
    "5": (5.8987, 51.9851),
    "6": (5.1214, 52.0907),
    "7": (4.9041, 52.3676),
    "8": (4.3007, 52.0705),
    "9": (3.6109, 51.4988),
    "10": (5.3037, 51.6978),
    "11": (5.6909, 50.8514),
}
NAMES = {
    "1": ("格罗宁根", "Groningen"),
    "2": ("弗里斯兰", "Friesland"),
    "3": ("德伦特", "Drenthe"),
    "4": ("上艾瑟尔", "Overijssel"),
    "5": ("海尔德兰", "Gelderland"),
    "6": ("乌得勒支", "Utrecht"),
    "7": ("北荷兰", "Noord-Holland"),
    "8": ("南荷兰", "Zuid-Holland"),
    "9": ("泽兰", "Zeeland"),
    "10": ("北布拉班特", "Noord-Brabant"),
    "11": ("林堡", "Limburg"),
}
NOTE = (
    "NLGis 省界快照，Onno Boonstra，DANS doi:10.17026/DANS-XB9-T677，CC0。"
    "坐标按荷兰 RD（EPSG:28992）的十分之一还原。"
    "文件只有编号，省名按省会落点核对。"
    "只画该年 1 月 1 日到次年 1 月 1 日，不延伸到两个快照之间。"
    "1950 年和 1980 年多出来的圩田公团不是省，不画。"
)
GAP = (
    "NLGis（CC0）收了 1830、1860、1890、1920、1940、1950、1980 这七个年份的荷兰省。"
    "只画快照当年，两个年份之间仍待考。1950 和 1980 年的圩田公团不是省，不画。"
    "挪威、葡萄牙、匈牙利、罗马尼亚仍待考。"
    "南斯拉夫的斯洛文尼亚、马其顿和王国巴纳特省仍待考。"
    "瑞士其余州仍待考。联邦统计局 K4 门户标的是商用需权利人同意，不收。GISta Hungarorum 是 CC BY-NC，不收。"
)
TO_RD = Transformer.from_crs(28992, 4326, always_xy=True)


def download() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for year, parts in FILES.items():
        for ext, fid in parts.items():
            dest = RAW / f"PROV{year}.{ext}"
            if dest.exists() and dest.stat().st_size > 0:
                continue
            url = f"https://ssh.datastations.nl/api/access/datafile/{fid}"
            req = urllib.request.Request(url, headers={"User-Agent": "world-history-atlas/research"})
            with urllib.request.urlopen(req, timeout=90) as response:
                dest.write_bytes(response.read())


def scale_geom(obj):
    def rec(node):
        if isinstance(node[0], (int, float)):
            return TO_RD.transform(node[0] * 10, node[1] * 10)
        return [rec(child) for child in node]

    return {"type": obj["type"], "coordinates": rec(obj["coordinates"])}


def covered(features, name: str, start: str, end: str) -> bool:
    for feat in features:
        prop = feat["properties"]
        if prop.get("name") != name or prop.get("nominal") != "荷兰":
            continue
        if prop.get("from", "9999") <= start and end <= prop.get("until", ""):
            return True
    return False


def load_year(year: int):
    reader = shapefile.Reader(str(RAW / f"PROV{year}"))
    rows = []
    for index, shp in enumerate(reader.shapes()):
        code = str(reader.record(index)[0]).strip()
        if code not in NAMES:
            continue
        raw = make_valid(shape(scale_geom(shp.__geo_interface__)))
        geom = clean_geom(raw, 0.02)
        capital = Point(*CAPITALS[code])
        if geom is None or not geom.covers(capital):
            # 马斯特里赫特贴在省界上，简化 0.02 度会把它留在外面。
            geom = clean_geom(raw, 0)
        if geom is None or not geom.covers(capital):
            raise SystemExit(f"capital missed {year} {code}")
        rows.append((code, geom))
    return rows


def main():
    download()
    data = json.loads(OUT.read_text(encoding="utf-8"))
    features = [feat for feat in data["features"] if not str(feat["properties"].get("id", "")).startswith("nlgis-")]
    added = []
    for year in FILES:
        start, end = f"{year}-01-01", f"{year + 1}-01-01"
        for code, geom in load_year(year):
            zh, src = NAMES[code]
            if covered(features, zh, start, end):
                print("skip overlap", year, zh)
                continue
            feat = {
                "type": "Feature",
                "properties": {
                    "id": f"nlgis-{year}-{code}",
                    "name_src": src,
                    "name": zh,
                    "kind": "省",
                    "nominal": "荷兰",
                    "from": start,
                    "until": end,
                    "source_id": "nlgis",
                    "license": "CC0",
                    "url": DOI,
                    "precision": NOTE,
                },
                "geometry": dump_geom(geom),
            }
            features.append(feat)
            added.append(feat)
    units = [(shape(feat["geometry"]), feat["properties"]) for feat in added]
    checks = [
        (1830, 4.9041, 52.3676, "北荷兰"),
        (1830, 6.5665, 53.2194, "格罗宁根"),
        (1830, 5.7999, 53.2012, None),
        (1830, 5.6909, 50.8514, "林堡"),
        (1920, 4.4777, 51.9244, "南荷兰"),
        (1920, 5.6909, 50.8514, None),
        (1920, 5.3378, 50.9307, None),
        (1920, 4.3517, 50.8466, None),
        (1940, 4.9041, 52.3676, "北荷兰"),
        (1950, 5.7999, 53.2012, "弗里斯兰"),
        (1980, 6.5625, 52.9928, "德伦特"),
        (1980, 5.748, 52.710, "上艾瑟尔"),
        (1980, 5.477, 52.518, None),
        (1850, 4.9041, 52.3676, None),
    ]
    failed = False
    for year, lon, lat, expect in checks:
        day = f"{year}-06-01"
        point = Point(lon, lat)
        hits = [prop["name"] for geom, prop in units if prop["from"] <= day < prop["until"] and geom.covers(point)]
        got = hits[0] if hits else None
        print(("OK" if got == expect else "DIFF"), day, expect, got)
        failed = failed or got != expect
    if failed:
        raise SystemExit(1)
    data["features"] = features
    gaps = [item for item in data.get("gaps") or [] if "NLGis（CC0）收了" not in item]
    gaps.append(GAP)
    data["gaps"] = gaps
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("added", len(added))


if __name__ == "__main__":
    main()

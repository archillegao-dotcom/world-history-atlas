#!/usr/bin/env python3
"""把争议区用到的 Natural Earth 轮廓收成一份小几何。

只取已经在 data/basemaps_raw 里的 1:10m 行政界（公有领域）。
这是现代行政轮廓，不是当日控制线。没有对应单元的地区不在这里编一块多边形。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from shapely.geometry import box, mapping, shape
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from backend import config  # noqa: E402

RAW = config.DATA_DIR / "basemaps_raw"
OUT = config.DATA_DIR / "curated" / "geom" / "status_areas.geojson"

# id -> ("admin1", [iso]) 或 ("admin0", [a3])
# 这些是现代行政轮廓，调用处必须自己写明不能回贴到哪一年。
SPECS = {
    "crimea": ("admin1", ["UA-43", "UA-40"]),
    "donbas_oblasts": ("admin1", ["UA-14", "UA-09"]),
    "four_oblasts": ("admin1", ["UA-14", "UA-09", "UA-23", "UA-65"]),
    "abkhazia": ("admin1", ["GE-AB"]),
    "northern_cyprus": ("admin0", ["CYN"]),
    "kosovo": ("admin0", ["KOS"]),
    "western_sahara": ("admin0", ["SAH"]),
    # 查谟-克什米尔与拉达克合在一起，是今天的印度管治范围。锡亚琴在 KAS，阿克赛钦在新疆，都不在这里。
    "kashmir_india": ("admin1", ["IN-JK", "IN-LA"]),
    "kashmir_pakistan": ("admin1", ["PK-JK", "PK-GB"]),
    "siachen": ("admin0", ["KAS"]),
    "west_bank": ("admin1", ["PS-WBK"]),
    "gaza": ("admin1", ["PS-GZZ"]),
    # 含台湾本岛、澎湖、金门。马祖纬度超出这块国家轮廓，不在这里。
    "taiwan": ("admin0", ["TWN"]),
    "falklands": ("admin0", ["FLK"]),
    "gibraltar": ("admin0", ["GIB"]),
    "scarborough": ("admin0", ["SCR"]),
    "somaliland": ("admin0", ["SOL"]),
    "guantanamo": ("admin0", ["USG"]),
    "bir_tawil": ("admin0", ["BRT"]),
    "chagos": ("admin0", ["IOT"]),
    "patagonian_ice": ("admin0", ["SPI"]),
    "ceuta_melilla": ("admin1", ["ES-CE", "ES-ML"]),
    "bajo_nuevo": ("admin0", ["BJN"]),
    "serranilla": ("admin0", ["SER"]),
    "belize": ("admin0", ["BLZ"]),
    # 菲律宾主张的是沙巴这一州，不是马来西亚全国。
    "sabah": ("admin1", ["MY-12"]),
    # 瑙鲁委任统治和托管的范围就是这座岛。用今天的岛岸，不是把别的国家轮廓套过来。
    "nauru": ("admin0", ["NRU"]),
    # 克利珀顿是单独的国家多边形，不是法国本土。
    "clipperton": ("admin0", ["CLP"]),
    "paracel": ("admin1", ["CN-X01~"]),
    "spratly": ("admin0", ["PGA"]),
    # 今下莱茵、上莱茵、摩泽尔。贝尔福不在上莱茵省。孚日省被割的两个县不在这里。
    "alsace_lorraine": ("admin1", ["FR-67", "FR-68", "FR-57"]),
}


def _parts(geom):
    g = make_valid(geom)
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def matsu():
    """马祖。Natural Earth 国家多边形里没有这些小岛，取 1:10m 微型岛里落在连江县范围内的碎块。

    范围与已有控制区相同：东经 119.85–120.55、北纬 25.9–26.42，单块面积不超过 0.02。
    这是现代岸线，不是 1949 年的测绘。
    """
    bb = box(119.85, 25.9, 120.55, 26.42)
    parts = []
    for f in features("ne_10m_minor_islands.geojson"):
        for p in _parts(shape(f["geometry"])):
            if p.area <= 0.02 and bb.contains(p.representative_point()):
                parts.append(p)
    if len(parts) < 4:
        raise SystemExit(f"matsu too few parts: {len(parts)}")
    return make_valid(unary_union(parts))


def south_georgia():
    """南乔治亚。SGS 这一国同时含南桑威奇。

    南乔治亚碎块的代表点在西经 35° 以西，南桑威奇在西经 28° 附近，中间没有碎块。
    西经 32° 只用来分开这些现成碎块，不是勘界。
    """
    fs = [f for f in features("ne_10m_admin_0_countries.geojson") if f["properties"].get("ADM0_A3") == "SGS"]
    if len(fs) != 1:
        raise SystemExit(f"SGS count {len(fs)}")
    parts = [p for p in _parts(shape(fs[0]["geometry"])) if p.representative_point().x < -32]
    if not parts:
        raise SystemExit("south_georgia empty")
    return make_valid(unary_union(parts)).simplify(0.002, preserve_topology=True)


def habomai_shikotan():
    """齿舞、色丹。已有千岛岸线里，代表点在北纬 43.95° 以南的碎块。

    色丹代表点约 43.80°，国后约 44.10°，中间没有碎块。
    43.95° 只用来分开这些现成碎块，不是勘界。不含国后、择捉。
    """
    p = config.DATA_DIR / "curated" / "geom" / "kuril_islands.geojson"
    gj = json.loads(p.read_text(encoding="utf-8"))
    parts = [part for part in _parts(shape(gj["geometry"])) if part.representative_point().y < 43.95]
    if len(parts) < 4:
        raise SystemExit(f"habomai_shikotan too few parts: {len(parts)}")
    return make_valid(unary_union(parts)).simplify(0.0005, preserve_topology=True)


def kuril_south():
    """已有千岛岸线里，代表点在北纬 45.4° 以南的碎块。

    择捉代表点约 44.98°，得抚约 45.9°，中间没有碎块。
    45.4° 只用来分开这些现成碎块，不是勘界，也不是整条千岛。
    """
    p = config.DATA_DIR / "curated" / "geom" / "kuril_islands.geojson"
    gj = json.loads(p.read_text(encoding="utf-8"))
    g = make_valid(shape(gj["geometry"]))
    parts = [part for part in g.geoms if part.representative_point().y < 45.4]
    if len(parts) < 4:
        raise SystemExit(f"kuril_south too few parts: {len(parts)}")
    out = make_valid(unary_union(parts)).simplify(0.002, preserve_topology=True)
    return out


def minor_in(bb, min_parts):
    parts = []
    for f in features("ne_10m_minor_islands.geojson"):
        for p in _parts(shape(f["geometry"])):
            if bb.contains(p.representative_point()):
                parts.append(p)
    if len(parts) < min_parts:
        raise SystemExit(f"minor islands in {bb.bounds} : {len(parts)}")
    return make_valid(unary_union(parts))


def senkaku():
    """钓鱼台列岛。只取微型岛，不用冲绳县界。

    范围盖住鱼钓岛一带和赤尾屿：东经 123.45–124.70，北纬 25.70–25.98。
    现代岸线，不是 1895 年的测绘，也不画海域。
    """
    return minor_in(box(123.45, 25.70, 124.70, 25.98), 4)


def dokdo():
    """独岛／竹岛。只取这一处微型岛，不用韩国或日本的国界。"""
    return minor_in(box(131.80, 37.20, 131.95, 37.30), 1)


def country_parts(code, bb, min_parts):
    """某国多边形里，代表点落在框内、面积小于 0.2 的碎块。不用该国本土。"""
    fs = [f for f in features("ne_10m_admin_0_countries.geojson") if f["properties"].get("ADM0_A3") == code]
    parts = []
    for f in fs:
        for p in _parts(shape(f["geometry"])):
            if p.area < 0.2 and bb.contains(p.representative_point()):
                parts.append(p)
    if len(parts) < min_parts:
        raise SystemExit(f"{code} parts in {bb.bounds}: {len(parts)}")
    return make_valid(unary_union(parts))


def palmas():
    """帕尔马斯岛（米昂阿斯）。印度尼西亚多边形里这一块，不是苏拉威西或棉兰老。"""
    return country_parts("IDN", box(126.50, 5.50, 126.70, 5.62), 1)


def hawar():
    """哈瓦尔群岛。巴林多边形里这一簇，不含巴林主岛，也不含贾南。"""
    return country_parts("BHR", box(50.55, 25.45, 51.05, 25.95), 4)


def beagle_islands():
    """皮克顿、努埃瓦、伦诺克斯。智利多边形里这三块，不含纳瓦里诺。"""
    return country_parts("CHL", box(-67.15, -55.40, -66.40, -54.95), 3)


def hanish():
    """大哈尼什和祖盖尔。也门多边形里这两块。小哈尼什没有单独分开。"""
    return country_parts("YEM", box(42.50, 13.50, 43.00, 14.20), 2)


def abu_musa():
    """阿布穆萨。整岛岸线。1971 年备忘录只让伊朗进驻其中一块，分界不在这图上。"""
    return minor_in(box(55.00, 25.84, 55.07, 25.91), 1)


def greater_tunb():
    """大通布。微型岛里这一块，不含阿布穆萨。小通布没有轮廓。"""
    return minor_in(box(55.27, 26.23, 55.34, 26.30), 1)


def mayotte():
    """马约特。法国多边形里的大岛和小岛。不用科摩罗全国代替。"""
    return country_parts("FRA", box(44.90, -13.10, 45.40, -12.60), 2)


def mbanie():
    """姆巴涅。加蓬多边形里这一小块。科科蒂耶和孔加没有单独轮廓。"""
    return country_parts("GAB", box(9.37, 0.80, 9.39, 0.82), 1)


def hans():
    """汉斯岛。格陵兰多边形里这一块。2022 年协定的分界线不在这图上。"""
    return country_parts("GRL", box(-66.60, 80.70, -66.20, 80.95), 1)


def matthew_hunter():
    """马修岛和亨特岛。马修在新喀里多尼亚多边形里，亨特只在微型岛里。"""
    matthew = country_parts("NCL", box(171.32, -22.36, 171.36, -22.33), 1)
    hunter = minor_in(box(172.04, -22.41, 172.07, -22.38), 1)
    return make_valid(unary_union([matthew, hunter]))


def perejil():
    """佩雷希尔。西班牙多边形里这一小块。"""
    return country_parts("ESP", box(-5.43, 35.90, -5.41, 35.92), 1)


def navassa():
    """纳瓦萨。美国本土外小岛屿这一块。"""
    return country_parts("UMI", box(-75.05, 18.38, -74.99, 18.43), 1)


def isla_de_aves():
    """鸟岛。委内瑞拉多边形里这一小块。"""
    return country_parts("VEN", box(-63.66, 15.68, -63.62, 15.72), 1)


def canton_enderbury():
    """坎顿和恩德伯里。基里巴斯多边形里这两块，不含凤凰群岛其余岛屿。"""
    canton = country_parts("KIR", box(-171.75, -2.90, -171.60, -2.75), 1)
    enderbury = country_parts("KIR", box(-171.15, -3.20, -171.00, -3.05), 1)
    return make_valid(unary_union([canton, enderbury]))


def _wedge(lon0, lon1):
    """南纬 60 度到南极点的经度扇区。lon0 < lon1，不跨日期变更线。"""
    n = max(4, int(abs(lon1 - lon0)))
    arc = []
    for i in range(n + 1):
        lon = lon0 + (lon1 - lon0) * i / n
        arc.append((lon, -60.0))
    coords = [(lon0, -90.0), *arc, (lon1, -90.0), (lon0, -90.0)]
    return make_valid(Polygon(coords))


def _antarctic_land():
    fs = [f for f in features("ne_10m_admin_0_countries.geojson") if f["properties"].get("ADM0_A3") == "ATA"]
    if len(fs) != 1:
        raise SystemExit(f"ATA count {len(fs)}")
    return make_valid(shape(fs[0]["geometry"]))


def antarctic_sector(spans):
    """把主张的经度扇区切在 Natural Earth 的南极陆地（含冰架）上。海域不留。"""
    land = _antarctic_land()
    parts = []
    for lon0, lon1 in spans:
        parts.append(make_valid(_wedge(lon0, lon1).intersection(land)))
    g = make_valid(unary_union(parts))
    if g.is_empty:
        raise SystemExit(f"antarctic sector empty {spans}")
    return g.simplify(0.08, preserve_topology=True)


def features(name):
    return json.loads((RAW / name).read_text(encoding="utf-8"))["features"]


def main():
    a1 = features("ne_10m_admin_1_states_provinces.geojson")
    a0 = features("ne_10m_admin_0_countries.geojson")
    out = []
    for gid, (kind, codes) in SPECS.items():
        want = set(codes)
        if kind == "admin1":
            fs = [f for f in a1 if f["properties"].get("iso_3166_2") in want]
            got = {f["properties"]["iso_3166_2"] for f in fs}
        else:
            fs = [f for f in a0 if f["properties"].get("ADM0_A3") in want]
            got = {f["properties"]["ADM0_A3"] for f in fs}
        missing = want - got
        if missing:
            raise SystemExit(f"{gid} missing {missing}")
        g = make_valid(unary_union([make_valid(shape(f["geometry"])) for f in fs]))
        # 礁石和租借地很小，简化会把点移出多边形。
        if g.area >= 0.001:
            tol = 0.0001 if g.area < 0.02 else 0.002
            g = g.simplify(tol, preserve_topology=True)
        if g.is_empty:
            raise SystemExit(f"{gid} empty")
        p = g.representative_point()
        out.append({
            "type": "Feature",
            "properties": {
                "id": gid,
                "source": "Natural Earth 1:10m",
                "license": "public domain",
                "codes": codes,
                "probe": [round(p.x, 4), round(p.y, 4)],
            },
            "geometry": mapping(g),
        })
        print(f"{gid:20} area={g.area:.3f} probe={p.x:.3f},{p.y:.3f}")
    g = kuril_south()
    p = g.representative_point()
    out.append({
        "type": "Feature",
        "properties": {
            "id": "kuril_south",
            "source": "Natural Earth 1:10m shoreline, southern fragments of curated/geom/kuril_islands.geojson",
            "license": "public domain",
            "codes": ["lat<45.4"],
            "probe": [round(p.x, 4), round(p.y, 4)],
        },
        "geometry": mapping(g),
    })
    print(f"{'kuril_south':20} area={g.area:.3f} probe={p.x:.3f},{p.y:.3f}")
    for gid, geom, note in (
        ("matsu", matsu(), "Natural Earth 1:10m minor islands in the Matsu bbox"),
        ("south_georgia", south_georgia(), "Natural Earth 1:10m SGS fragments west of 32W"),
        ("habomai_shikotan", habomai_shikotan(), "Natural Earth 1:10m Kuril fragments south of 43.95N"),
        ("senkaku", senkaku(), "Natural Earth 1:10m minor islands, Senkaku/Diaoyu cluster"),
        ("dokdo", dokdo(), "Natural Earth 1:10m minor island, Liancourt Rocks"),
        ("palmas", palmas(), "Natural Earth 1:10m Indonesia fragment at Miangas"),
        ("hawar", hawar(), "Natural Earth 1:10m Bahrain fragments of the Hawar group"),
        ("beagle_islands", beagle_islands(), "Natural Earth 1:10m Chile fragments, Picton Nueva Lennox"),
        ("hanish", hanish(), "Natural Earth 1:10m Yemen fragments, Greater Hanish and Zuqar"),
        ("abu_musa", abu_musa(), "Natural Earth 1:10m minor island, Abu Musa"),
        ("greater_tunb", greater_tunb(), "Natural Earth 1:10m minor island, Greater Tunb"),
        ("mayotte", mayotte(), "Natural Earth 1:10m France fragments of Mayotte"),
        ("mbanie", mbanie(), "Natural Earth 1:10m Gabon fragment at Mbanie"),
        ("hans", hans(), "Natural Earth 1:10m Greenland fragment, Hans Island"),
        ("matthew_hunter", matthew_hunter(), "Natural Earth 1:10m Matthew and Hunter"),
        ("perejil", perejil(), "Natural Earth 1:10m Spain fragment, Perejil"),
        ("navassa", navassa(), "Natural Earth 1:10m US Minor Outlying Islands, Navassa"),
        ("isla_de_aves", isla_de_aves(), "Natural Earth 1:10m Venezuela fragment, Isla de Aves"),
        ("canton_enderbury", canton_enderbury(), "Natural Earth 1:10m Kiribati fragments, Canton and Enderbury"),
        ("ant_uk", antarctic_sector([(-80, -20)]), "NE Antarctica land inside 20W-80W"),
        ("ant_ar", antarctic_sector([(-74, -25)]), "NE Antarctica land inside 25W-74W"),
        ("ant_cl", antarctic_sector([(-90, -53)]), "NE Antarctica land inside 53W-90W"),
        ("ant_au", antarctic_sector([(45, 136), (142, 160)]), "NE Antarctica land inside the Australian sectors"),
        ("ant_fr", antarctic_sector([(136, 142)]), "NE Antarctica land inside 136E-142E"),
        ("ant_nz", antarctic_sector([(160, 180), (-180, -150)]), "NE Antarctica land inside 160E-150W"),
        ("ant_no", antarctic_sector([(-20, 45)]), "NE Antarctica land inside 20W-45E"),
    ):
        rp = geom.representative_point()
        out.append({
            "type": "Feature",
            "properties": {
                "id": gid,
                "source": note,
                "license": "public domain",
                "probe": [round(rp.x, 4), round(rp.y, 4)],
            },
            "geometry": mapping(geom),
        })
        print(f"{gid:20} area={geom.area:.3f} probe={rp.x:.3f},{rp.y:.3f}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"type": "FeatureCollection", "features": out}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("wrote", OUT, "bytes", OUT.stat().st_size)


if __name__ == "__main__":
    main()

"""
世界历史地图 (World History Atlas) — 本地 Web 服务 (FastAPI)。

API:
  GET /api/meta                         应用信息、快照列表、模块清单、数据来源
  GET /api/snapshot?date=1789-07-14     该日期使用哪个边界快照（及下一个快照年份）
  GET /api/basemap/{snap}               该快照的 GeoJSON（gzip）
  GET /api/polity?snap=1783&fid=12      政权属性
  GET /api/locate?date=..&lon=..&lat=.. 某点在该日期属于哪个政权
  GET /api/modules                      已注册内容模块清单（前端据此生成标签页）
  GET /api/modules/{id}?date=..&snap=..&fid=..[&span=&limit=]   某模块在该政权/日期的条目
      不传 fid 表示「全世界」
"""
from __future__ import annotations

import json
import os
import threading
import time

from fastapi import Request, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import config
from .geo import BasemapStore
from .live import scheduler
from .registry import Context, Registry
from .timeutil import parse_date

app = FastAPI(title="世界历史地图 World History Atlas", version=config.APP_VERSION)

basemaps: BasemapStore | None = None
ctx: Context | None = None
registry: Registry | None = None


def _on_news_update(years):
    m = registry.modules.get("news") if registry else None
    if m:
        m.invalidate(years)


def boot() -> None:
    """加载历史数据并启动每日新闻调度。导入本模块就会调用（服务进程如此）。"""
    global basemaps, ctx, registry
    basemaps = BasemapStore()
    ctx = Context(data_dir=config.DATA_DIR, basemaps=basemaps)
    registry = Registry()
    registry.discover("backend.modules")
    registry.load_all(ctx)
    scheduler.start(on_update=_on_news_update)


# PyInstaller 分析依赖时会导入本模块。那时不要把全部数据装进内存，也不要去写 data/live。
if os.environ.get("WHA_PYINSTALLER_ANALYZE") != "1":
    boot()

SOURCES = [
    {"name": "historical-basemaps (A. Ourednik)", "url": "https://github.com/aourednik/historical-basemaps",
     "license": "GPL-3.0", "use": "历史边界 / 政权多边形"},
    {"name": "Wikidata", "url": "https://www.wikidata.org/", "license": "CC0", "use": "事件、人物、生卒日期、坐标、政权、职位与任职者、阵营成员"},
    {"name": "Maddison Project Database 2023 (Bolt & van Zanden 2024)", "url": "https://doi.org/10.34894/INZBF2",
     "license": "CC BY 4.0", "use": "历史人均 GDP、人口（按现代国家）"},
    {"name": "World Bank World Development Indicators", "url": "https://data.worldbank.org/", "license": "CC BY 4.0",
     "use": "1960 年起的 GDP、人均 GDP、人口、预期寿命、产业结构等"},
    {"name": "维基百科 REST API（中文/英文）", "url": "https://zh.wikipedia.org/api/rest_v1/", "license": "CC BY-SA 4.0",
     "use": "人物/机构/阵营摘要、政权定义（条目首句），在线获取并缓存"},
    {"name": "English Wikipedia — Portal:Current events", "url": "https://en.wikipedia.org/wiki/Portal:Current_events",
     "license": "CC BY-SA 4.0", "use": "每日新闻（1995 年至今，自动更新）"},
    {"name": "Natural Earth", "url": "https://www.naturalearthdata.com/", "license": "Public domain",
     "use": "2011 年至今的现代国家边界，以及控制区和声索样本里已点名的现代地块轮廓。不再拿它的一级行政区线当作历史省界。"},
    {"name": "ENP-China / Virtual Shanghai — Provinces in Republican China",
     "url": "https://www.virtualshanghai.net/Data/Tables?ID=198", "license": "CC0 1.0",
     "use": "1912–1949 年中国省界轮廓。同一编号在各年份档里是同一条线，按建制日期决定画不画。不是今天的省界。"},
    {"name": "HistoGIS v3（ACDH）", "url": "https://doi.org/10.5281/zenodo.2650712", "license": "CC BY 4.0",
     "use": "1815–1919 年奥地利王冠领地、普鲁士省和德意志各邦。原说明写几何取自 Census Mosaic、属性取自 HGIS Germany。按 HistoGIS 的 CC BY 4.0 收录。"},
    {"name": "TRF-GIS（Victor Gay）", "url": "https://doi.org/10.7910/DVN/ULQYM5", "license": "CC BY 4.0",
     "use": "1870–1940 年法国省界。年档。不是占领区，也不是今天的大区。"},
    {"name": "ISTAT 历史统计区界", "url": "https://www.istat.it/notizia/confini-statistico-amministrativi-analisi-storica/",
     "license": "CC BY 3.0", "use": "1861–1981 年意大利省。由2011年市界按当年归属归并，有近似。"},
    {"name": "Transcultural Empire GIS（Sablin 等）", "url": "https://doi.org/10.11588/data/10064", "license": "CC BY 4.0",
     "use": "1897 年俄罗斯帝国省，以及 1926 年全苏普查区划。其他年份不用这套线。"},
    {"name": "Interwar Poland 1934（Paul Dziemiela）", "url": "https://dziemiela.com/personal/interwar_poland.html",
     "license": "PDDL 1.0", "use": "波兰第二共和国 1921 年和 1931–1938 年的省。"},
    {"name": "Historic County Borders Project", "url": "https://www.county-borders.co.uk/",
     "license": "允许商业使用，需注明出处", "use": "1801 年至 1889-04-01 的英国传统郡（定义A）。不是 1889 年以后的行政郡。"},
    {"name": "mapSpainHist（Pau Vall-Prat）", "url": "https://doi.org/10.5281/zenodo.23663208",
     "license": "CC BY 4.0", "use": "1900–2001 年西班牙普查省。由约 2000 年代初的市界按当年市镇归属归并，边界是近似。1833–1899 年不用。休达和梅利利亚不画成省。"},
    {"name": "GBHGIS Administrative Counties of England and Wales, 1911",
     "url": "https://purl.stanford.edu/wb643sv2814", "license": "CC BY-SA 4.0",
     "use": "1911-04-02 至 1921-06-19 的英格兰和威尔士行政郡。不是今天的郡，也不提前用到 1889 年。"},
    {"name": "swehist（Johan Junkka）", "url": "https://doi.org/10.5281/zenodo.23396621",
     "license": "CC BY 4.0", "use": "瑞典历史省，约 1686–1990。由下级单元归并。1991 年起不用。斯德哥尔摩城不在省多边形里。"},
    {"name": "NLGis（Onno Boonstra）", "url": "https://doi.org/10.17026/DANS-XB9-T677",
     "license": "CC0", "use": "荷兰省界快照：1830、1860、1890、1920、1940、1950、1980 各年。只画快照当年，不延伸到两个年份之间。圩田公团不画成省。"},
    {"name": "OpenHistoricalMap", "url": "https://www.openhistoricalmap.org/",
     "license": "CC0", "use": "带起止日期的欧洲一级区划。关系上另标了非 CC0 许可的不收。含 1871–1918 和 1918–1952 年前后的德意志各邦、1919–1945 年 HistoGIS 未覆盖的普鲁士各省、巴登-符腾堡至 1967、莱茵兰-普法尔茨至 2003、比利时省、丹麦县、奥地利部分州、1918–1938 年捷克斯洛伐克的地、1969–1992 年的斯洛伐克、1920–1924 年的斯洛文尼亚省、南斯拉夫四个共和国、荷兰若干省的各段，以及格劳宾登、提契诺和纳沙泰尔 1814–1848。"},
    {"name": "QLever (Univ. Freiburg) Wikidata SPARQL", "url": "https://qlever.dev/wikidata", "license": "—",
     "use": "构建数据时查询 Wikidata 的端点"},
    {"name": "ISW/CTP Russian Assessed Control of Terrain", "url": "https://www.arcgis.com/home/item.html?id=963c5626435e49b98ae1db399859d04e",
     "license": "© ISW & AEI Critical Threats Project（注明出处）", "use": "战争前线：俄乌战争 2022-02-24 至 04-02 的俄军控制区"},
    {"name": "DeepStateMap", "url": "https://deepstatemap.live/", "license": "© DeepStateMap（公开数据，注明出处）",
     "use": "战争前线：俄乌战争 2022-04-03 起逐日的占领区与灰色区；2014–2022 基线"},
    {"name": "Leaflet", "url": "https://leafletjs.com/", "license": "BSD-2-Clause", "use": "地图显示"},
]


def _date(s: str):
    try:
        return parse_date(s)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/meta")
def meta():
    return {"version": config.APP_VERSION, "snapshots": basemaps.index, "modules": registry.manifests(),
            "sources": SOURCES}


@app.get("/api/snapshot")
def snapshot(date: str):
    d = _date(date)
    s = basemaps.snapshot_at(d)
    base = basemaps.base_of(s)
    return {"date": date, "date_zh": d.label_zh(), "snapshot": s, "base": base, "next": basemaps.next_snapshot(base),
            "transitions": basemaps.notes(s)}


@app.get("/api/basemap/{snap}")
def basemap(snap: str):
    if not basemaps.valid(snap):
        raise HTTPException(404, "没有这个快照")
    return Response(basemaps.raw_bytes(snap), media_type="application/geo+json",
                    headers={"Content-Encoding": "gzip", "Cache-Control": "max-age=86400"})


@app.get("/api/polity")
def polity(snap: str, fid: int):
    p = basemaps.polity(snap, fid)
    if not p:
        raise HTTPException(404, "没有这个政权")
    return {"snapshot": snap, **p["props"]}


@app.get("/api/econ_hover")
def econ_hover(date: str, snap: str, fid: int):
    """悬停浮窗：只给所选年份在表里正好有的经济数字。不插值，不把邻年或更晚的现代值当成这一年。"""
    from .econ import FORMER, MEMBER_OF, MPD_URL
    from .modules._econ_common import store
    d = _date(date)
    if not basemaps.valid(snap):
        raise HTTPException(404, "没有这个快照")
    S = store(ctx)
    year = d.y
    overlaps = sorted(S.overlap_one(basemaps, snap, fid), key=lambda x: -x[1])
    countries = []
    for iso, share in overlaps:
        if share < 0.02:
            continue
        values = []
        for ind in ("mpd_gdppc", "mpd_pop"):
            meta = S.indicators[ind]
            r = S.exact_at(ind, iso, year)
            scope = "现代国家范围内的估计，不是当时政权的账"
            used = iso
            if r is None and ind == "mpd_gdppc" and iso in MEMBER_OF:
                agg = MEMBER_OF[iso]
                r = S.exact_at(ind, agg, year)
                if r:
                    used = agg
                    scope = f"这是{FORMER[agg][0]}的人均数字，不是该国单独的账；只在数据表正好有这一年时才显示"
            if not r:
                continue
            values.append({
                "id": ind, "zh": meta["zh"], "unit": meta["unit"], "v": r["v"], "year": r["year"],
                "iso": used, "source": "Maddison Project Database 2023", "url": MPD_URL,
                "license": "CC BY 4.0", "scope": scope,
            })
        countries.append({"iso": iso, "name": S.name(iso), "share": round(share, 3), "values": values})
        if len(countries) >= 3:
            break
    return {
        "date": date, "year": year, "annual": True, "fid": fid,
        "countries": countries,
        "empty": not any(c["values"] for c in countries),
        "note": "这是现代国家范围的序列，不是当时政权自己的账，也不是后来某个共和国的统计。来源只在这里写一次：Maddison Project Database 2023（CC BY 4.0）。只有表里正好有所选年份才给出全年数字。",
    }


@app.get("/api/admin1_ref")
def admin1_ref(west: float, south: float, east: float, north: float, zoom: float = 2):
    """不再返回今天的一级行政区。有来源的民国省界在民国省界图层里按日期另画。"""
    return {
        "type": "FeatureCollection",
        "features": [],
        "era": "none",
        "source": None,
        "license": None,
        "simplified": False,
        "loaded": False,
        "zoom": zoom,
        "note": "不画今天的省界。今天的一级行政区线不是历史省界。有可再分发的民国省界时，按所选日期另画。没有合法数据的年份和地区标省界待考。",
    }


@app.get("/api/locate")
def locate(date: str, lon: float, lat: float):
    d = _date(date)
    s = basemaps.snapshot_at(d)
    p = basemaps.locate(s, lon, lat)
    return {"snapshot": s, "polity": p["props"] if p else None}


@app.get("/api/polity_names")
def polity_names():
    """英文政权名 -> {qid, zh}（由 tools/build_polity_names.py 生成；没有可靠中文名时 zh 为 null）。"""
    f = config.DATA_DIR / "polity_names.json"
    out = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    # v0.6.1：补上底图/CShapes 原名的中文名（data/curated/zh_basemap_names.json）
    from .zh import basemap_names
    for n, z in basemap_names(config.DATA_DIR).items():
        if not (out.get(n) or {}).get("zh"):
            out[n] = {**(out.get(n) or {"qid": None}), "zh": z, "zh_src": "补译"}
    return out


@app.get("/api/live/status")
def live_status():
    """每日新闻自动更新状态（v0.6.2 起附带版本号：启动器据此判断已在运行的是不是同一版本）。"""
    return {**scheduler.STATUS, "version": config.APP_VERSION}


@app.get("/api/modules")
def modules():
    return registry.manifests()


@app.get("/api/layers/{mid}")
def layer_query(mid: str, date: str, request: Request, limit: int | None = Query(None, le=20000)):
    m = registry.modules.get(mid)
    if not m or m.kind != "layer":
        raise HTTPException(404, f"未知图层 {mid}")
    d = _date(date)
    # 其余查询参数（如经济图层的 ind=指标）原样交给图层模块
    params = {k: v for k, v in request.query_params.items() if k not in ("date", "limit")}
    params["limit"] = limit
    return JSONResponse({"layer": mid, "date": date, **m.layer_query(ctx, d, params)})


@app.get("/api/modules/{mid}")
def module_query(mid: str, date: str, snap: str | None = None, fid: int | None = None,
                 span: float | None = None, limit: int | None = Query(None, le=500), state: str | None = None,
                 lat: float | None = None, lon: float | None = None):
    m = registry.modules.get(mid)
    if not m or m.kind != "panel":
        raise HTTPException(404, f"未知模块 {mid}")
    d = _date(date)
    s = basemaps.snapshot_at(d) if snap is None else snap
    if not basemaps.valid(s):
        raise HTTPException(404, "没有这个快照")
    from .geo import norm_snap
    s = norm_snap(s)
    pol = None
    if fid is not None:
        pol = basemaps.polity(s, fid)
        if not pol:
            raise HTTPException(404, "没有这个政权")
    res = m.query(ctx, pol, d, {"span": span, "limit": limit, "snap": s, "state": state, "lat": lat, "lon": lon})
    return JSONResponse({"module": mid, "date": date, "date_zh": d.label_zh(), "snapshot": s,
                         "polity": pol["props"] if pol else None, **res})


from .details import router as details_router  # noqa: E402

app.include_router(details_router)


_shutdown_cb = None


def set_shutdown(fn) -> None:
    """launcher 把 uvicorn 的 should_exit 接进来。没接时（run.py）就直接结束进程。"""
    global _shutdown_cb
    _shutdown_cb = fn


_QUIT_HTML = """<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<title>退出世界历史地图</title>
<body style="font:16px/1.5 sans-serif;padding:32px;max-width:40em">
<h1>退出世界历史地图</h1>
<p>从「下载」文件夹直接打开时，macOS 经常不弹出终端窗口。软件仍在运行。点下面的按钮即可退出。</p>
<p>如果屏幕上有一个终端窗口，关掉那个窗口也会退出。</p>
<button id="q" style="font-size:16px;padding:8px 16px">退出软件</button>
<p id="m"></p>
<script>
document.getElementById("q").onclick = async () => {
  document.getElementById("m").textContent = "正在退出…";
  try {
    await fetch("/api/shutdown", {method: "POST", headers: {"X-WHA-Shutdown": "1"}});
  } catch (e) {}
  document.getElementById("m").textContent = "已退出。可以关闭这个标签页。";
};
</script>
</body>
</html>
"""


@app.get("/quit")
def quit_page():
    """没有终端窗口时的退出页。本身不结束进程，避免被别的网页用链接悄悄关掉。"""
    return HTMLResponse(_QUIT_HTML)


@app.post("/api/shutdown")
def shutdown(request: Request):
    """只接受本机、且带自定义头的请求。普通跨站表单发不出这个头，所以别的网站关不掉它。"""
    host = request.client.host if request.client else ""
    if host not in ("127.0.0.1", "::1"):
        raise HTTPException(403, "only localhost")
    if request.headers.get("x-wha-shutdown") != "1":
        raise HTTPException(403, "missing shutdown header")

    def _stop():
        time.sleep(0.3)
        if _shutdown_cb:
            _shutdown_cb()
        else:
            os._exit(0)

    threading.Thread(target=_stop, daemon=True).start()
    return {"ok": True, "message": "正在退出"}


@app.get("/")
def index():
    return FileResponse(config.FRONTEND_DIR / "index.html")


app.mount("/", StaticFiles(directory=config.FRONTEND_DIR), name="static")

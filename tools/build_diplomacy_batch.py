"""补外交面板的四份成员名单：常设仲裁法院、万国邮政联盟、万国电报联盟、欧洲协调。

仲裁法院的生效日来自荷兰保存机关两份缔约方表，并与法院缔约方页对过。
邮政联盟的加入日来自各会员法律地位页上的 “UPU member since”。
不写大会决议。
"""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "tools" / "curated_src"
CUR = ROOT / "data" / "curated"

UPU_SKIP = {
    "aut", "bel", "che", "deu", "dnk", "egy", "esp", "gbr", "grc", "hun",
    "ita", "lux", "nld", "nor", "prt", "rou", "rus", "srb", "swe", "tur",
    "usa", "fra",
}


def read_tsv(path: Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    header = lines[0].split("\t")
    out = []
    for line in lines[1:]:
        if not line.strip():
            continue
        cells = line.split("\t")
        if len(cells) < len(header):
            cells += [""] * (len(header) - len(cells))
        out.append(dict(zip(header, cells)))
    return out


def iso(dmy: str) -> str:
    dmy = (dmy or "").strip()
    if not dmy:
        return ""
    d, m, y = dmy.split("-")
    return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"


def prev_day(day: str) -> str:
    y, m, d = (int(x) for x in day.split("-"))
    return (date(y, m, d) - timedelta(days=1)).isoformat()


def norm(name: str) -> str:
    text = unicodedata.normalize("NFKD", name)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower().replace("’", "'").replace("'", "")
    text = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", " ", text).strip()
    aliases = {
        "austria hungary": "austria hungary",
        "kingdom of sweden and norway": "sweden norway",
        "czechoslovakia 01 01 1993": "czechoslovakia",
        "haiti": "haiti",
        "turkiye": "turkiye",
        "turkey": "turkiye",
        "czechia": "czech republic",
        "czech republic": "czech republic",
        "laos": "laos",
        "lao peoples democratic republic": "laos",
        "democratic republic of the congo": "dr congo",
        "congo democratic republic of the": "dr congo",
        "netherlands": "netherlands",
        "netherlands the kingdom of the": "netherlands",
        "united kingdom": "united kingdom",
        "united kingdom of great britain and northern ireland": "united kingdom",
        "korea republic of": "korea republic",
        "republic of korea the": "korea republic",
        "bahamas": "bahamas",
        "bahamas the": "bahamas",
        "the bahamas": "bahamas",
        "viet nam": "vietnam",
        "vietnam": "vietnam",
        "sao tome e principe": "sao tome",
        "sao tome and principe democratic republic of": "sao tome",
        "china peoples republic of": "china",
        "china": "china",
        "slovak republic": "slovakia",
        "slovakia": "slovakia",
        "eswatini": "eswatini",
        "swaziland": "eswatini",
        "russian federation": "russian federation",
        "bolivia": "bolivia",
        "plurinational state of bolivia": "bolivia",
    }
    return aliases.get(text, text)


def kind_of(rat: str) -> str:
    m = re.search(r"\(([A-Za-z]+)\)", rat or "")
    if not m:
        return ""
    word = {"R": "批准", "A": "加入", "Su": "继承", "S": "签署"}.get(m.group(1), m.group(1))
    return word


def build_pca() -> tuple[list[dict], dict]:
    rows: dict[str, dict] = {}

    def slot(name: str) -> dict:
        key = norm(name)
        row = rows.get(key)
        if row is None:
            row = {"key": key, "name": name, "c": {}}
            rows[key] = row
        return row

    for conv, path in (("1899", SRC / "pca_1899.tsv"), ("1907", SRC / "pca_1907.tsv")):
        for rec in read_tsv(path):
            row = slot(rec["name"])
            # 保存机关的历史名称优先于后来公约里的现用名称。
            if conv == "1899" or row["name"] == rec["name"]:
                if conv == "1899":
                    row["name"] = rec["name"]
            row["c"][conv] = rec
    page = {}
    for rec in read_tsv(SRC / "pca_page.tsv"):
        page[norm(rec["name"])] = rec

    members = []
    only_page = []
    only_dep = []
    signed_only = []
    conflicts = []
    for key, rec in page.items():
        if key not in rows:
            only_page.append(rec["name"])
    for key, row in rows.items():
        if key not in page and key not in {"austria hungary", "sweden norway", "czechoslovakia"}:
            only_dep.append(row["name"])
        for conv, rec in row["c"].items():
            if rec.get("signature") and not rec.get("eif"):
                signed_only.append(f"{row['name']}（{conv}）")

    for key, row in sorted(rows.items(), key=lambda kv: kv[1]["name"]):
        eifs = {}
        for conv, rec in row["c"].items():
            day = iso(rec.get("eif", ""))
            if day:
                eifs[conv] = day
        if not eifs:
            continue
        start_conv = min(eifs, key=lambda c: eifs[c])
        start = eifs[start_conv]
        pca = page.get(key)
        uncertain = None
        notes = []
        if pca:
            pca_day = iso(pca.get(start_conv, ""))
            # 法院页把瑞典、挪威的 1899 年栏写成联合的生效日，不拿来否定单独一行。
            union_shadow = key in {"sweden", "norway"} and start_conv == "1899" and pca_day == "1900-09-04" and start == "1905-06-17"
            if union_shadow:
                notes.append("法院页把这一国的1899年栏写成1900-09-04，与瑞典和挪威联合的生效日相同。单独这一行用保存机关的1905-06-17。")
            elif pca_day and pca_day != start:
                later = max(start, pca_day)
                earlier = min(start, pca_day)
                uncertain = (earlier, prev_day(later))
                start = later
                conflicts.append(f"{row['name']} {start_conv} {earlier}/{later}")
                notes.append(f"保存机关和法院页的{start_conv}年公约生效日不一致，加入日待考，不择一。从较晚的{later}起写成成员国。")
            elif not pca_day:
                notes.append(f"法院页没有{start_conv}年公约这一栏。生效日用保存机关。")
        else:
            notes.append("法院现行缔约方页没有这个名称。")

        if key == "montenegro":
            uncertain = ("2006-06-03", "2007-02-28")
            start = "2007-03-01"
            notes.append("保存机关声明写自2006年6月3日继承，生效栏是2007年3月1日，与法院页一致。两说不择一。")
        if key == "russian federation":
            notes.append("1955年3月7日的声明是苏联承认俄国已经批准的公约，不是生效栏里的另一个日期。表上名称是 Russian Federation。不另开苏联一行，也不改写成1899年的国名。")
        if key == "china":
            notes.append("法院页写 China, People’s Republic of，保存机关写 China。不把中华人民共和国写成1904年的成员名称。香港、澳门的适用延伸不单列。")
        if key == "united kingdom":
            notes.append("1907年公约的生效日不是会籍起算日。属地延伸不单列成员。")

        how = ""
        until = ""
        if key == "austria hungary":
            until = "1918-11-12"
            how = "gap"
            notes.append("终止栏是空的。法院现行缔约方页没有奥匈。奥地利从1918-11-12另有生效行。从那天起这一行标席位待考，不是退出文书。")
        elif key == "sweden norway":
            until = "1905-06-17"
            how = "gap"
            notes.append("终止栏是空的。瑞典和挪威从1905-06-17各有一行。从那天起这一行标席位待考，不是退出文书。")
        elif key == "czechoslovakia":
            until = "1993-01-01"
            how = "dissolved"
            notes.append("行名写 Czechoslovakia (<01-01-1993)。终止栏是空的。从1993-01-01起这一行不再算仍在的缔约方，会籍不自动传给后继。")
        if key == "czech republic":
            notes.append("前身行写到1993-01-01为止。这一行的生效日另计，中间不补成自动继承。")
        if key == "slovakia":
            notes.append("前身行写到1993-01-01为止。这一行的生效日另计，中间不补成自动继承。")

        bits = []
        for conv in ("1899", "1907"):
            rec = row["c"].get(conv)
            if not rec:
                bits.append(f"{conv}年公约：保存机关表无这一行")
                continue
            sig = iso(rec.get("signature", "")) or "无"
            rat = kind_of(rec.get("ratification", "")) or "无"
            eif = iso(rec.get("eif", "")) or "无"
            bits.append(f"{conv}年公约：签署{sig}，{rat}，生效{eif}")
        bits.append("退出栏空，终止栏空。暂停无记录。")
        if pca:
            bits.append(
                "法院页1899 "
                + (iso(pca.get("1899", "")) or "无")
                + "，1907 "
                + (iso(pca.get("1907", "")) or "无")
                + "。"
            )
        bits.extend(notes)
        member = {
            "name": row["name"] + "（表上名称）",
            "from": start,
            "track": "dated",
            "hide_before": True,
            "role": "成员国",
            "note": "".join(bits),
        }
        if uncertain:
            member["join_uncertain_from"] = uncertain[0]
            member["join_uncertain_until"] = uncertain[1]
        if until:
            member["until"] = until
            member["how"] = how
        members.append(member)

    stats = {
        "members": len(members),
        "only_page": only_page,
        "only_dep": only_dep,
        "signed_only": signed_only,
        "conflicts": conflicts,
    }
    return members, stats


def _dk(day: str) -> float:
    y, m, d = (int(x) for x in day.split("-"))
    return y + (m - 1) / 12 + d / 372


def _covers(rec: dict | None, day: str, start: bool) -> bool:
    if not rec or not rec.get("y"):
        return not start
    y, m, d = rec["y"], rec.get("m") or 0, rec.get("d") or 0
    p = rec.get("p") or 9
    yy, mm, dd = (int(x) for x in day.split("-"))
    if start:
        if p >= 11 and m and d:
            return (y, m, d) <= (yy, mm, dd)
        if p == 10 and m:
            return (y, m) < (yy, mm)
        return y < yy
    if p >= 11 and m and d:
        return (yy, mm, dd) < (y, m, d)
    if p == 10 and m:
        return (yy, mm) < (y, m)
    return yy < y


def _labels(state: dict) -> set[str]:
    raw = [state.get("en") or "", state.get("zh") or ""] + list(state.get("aliases") or [])
    return {norm(x) for x in raw if norm(x)}


def link_polities(members: list[dict], pred) -> dict:
    """只在加入日当天名称唯一、存续盖住这一天时挂编号。政权链当天只有一个非并立政权时，用那一行。"""
    import lzma
    states = json.loads(lzma.open(ROOT / "data" / "states.json.xz").read())
    chains = json.loads((CUR / "regime_chains.json").read_text(encoding="utf-8")).get("chains") or {}
    by_q = {}
    for cq, chain in chains.items():
        by_q.setdefault(cq, cq)
        for row in chain.get("rows") or []:
            if row.get("qid"):
                by_q.setdefault(row["qid"], cq)
    linked = skipped = 0
    for member in members:
        if not pred(member):
            continue
        official = member.get("name") or ""
        official = (
            official.replace("（页上现称）", "")
            .replace("（表上名称）", "")
            .replace("（名册现称）", "")
        )
        key = norm(official)
        day = member.get("from") or ""
        if not key or not day:
            continue
        hits = []
        for state in states:
            if key not in _labels(state):
                continue
            if _covers(state.get("from"), day, True) and _covers(state.get("to"), day, False):
                hits.append(state)
        qid = ""
        basis = ""
        if len(hits) == 1:
            state = hits[0]
            cq = by_q.get(state["id"])
            if cq:
                dk = _dk(day)
                now = []
                for row in chains[cq].get("rows") or []:
                    if row.get("parallel"):
                        continue
                    a = _dk(row["from"]) if row.get("from") else None
                    b = _dk(row["to"]) if row.get("to") else None
                    if (a is None or a <= dk) and (b is None or dk < b) and row.get("qid"):
                        now.append(row)
                if len(now) == 1:
                    qid = now[0]["qid"]
                    basis = f"加入日当天政权链只有{now[0].get('zh') or qid}。{now[0].get('src') or ''}"
            else:
                qid = state["id"]
                basis = f"加入日当天名称与这一行相同、而且存续盖住这一天的政权只有{state.get('zh') or state.get('en') or qid}。"
        if qid:
            member["qid"] = qid
            member["match"] = [qid]
            note = member.get("note") or ""
            tag = "编号："
            if tag not in note:
                member["note"] = note + tag + basis
            linked += 1
        else:
            member.pop("qid", None)
            member.pop("match", None)
            skipped += 1
    return {"linked": linked, "unlinked": skipped}


def build_upu(founding: list[dict]) -> tuple[list[dict], dict]:
    founding = [m for m in founding if "页上现称" not in (m.get("name") or "")]
    extra = []
    blank = []
    for rec in read_tsv(SRC / "upu_member_since.tsv"):
        if not rec["member_since"]:
            blank.append(rec["name"] or rec["code"])
            continue
        if rec["code"] in UPU_SKIP:
            continue
        if rec["member_since"] <= "1875-07-01":
            continue
        url = (
            "https://www.upu.int/UPU/media/upu/files/aboutUpu/acts/"
            f"10-memberCountriesLegalSituation/{rec['code']}En.pdf"
        )
        note = (
            f"万国邮政联盟法律地位页写 UPU member since {rec['member_since']}。"
            "页上用现在的国名，没有写当时政权，也没有写退出、暂停、继承。不配政权编号。"
            f" {url}"
        )
        if rec["code"] == "ssd":
            note += " 万国邮政联盟2011年10月6日的新闻稿写成员资格于2011年10月4日生效，与这一页相同。"
        extra.append({
            "name": rec["name"] + "（页上现称）",
            "from": rec["member_since"],
            "track": "dated",
            "hide_before": True,
            "role": "成员国",
            "note": note,
        })
    # 不覆盖 1874 年缔约方。
    names = {m.get("name") for m in founding}
    extra = [m for m in extra if m["name"] not in names]
    manual = (
        "万国邮政联盟《组织法与总规则》手册总名单，2017年3月31日的状况，印刷页 XLIII。"
        "法律地位页没有 member since。退出、暂停、继承仍无记录。"
        " https://www.upu.int/UPU/media/upu/files/UPU/aboutUpu/acts/manualsInThreeVolumes/actInThreeVolumesConstitutionAndGeneralRegulationsEn.pdf"
    )
    for name, day in (("Kazakstan", "1992-08-27"), ("Kiribati", "1984-08-14")):
        extra.append({
            "name": name + "（页上现称）",
            "from": day,
            "track": "dated",
            "hide_before": True,
            "role": "成员国",
            "note": f"{manual} 加入日 {day}。",
        })
    blank = [b for b in blank if "KAZAKHSTAN" not in b.upper() and "KIRIBATI" not in b.upper()]
    return founding + extra, {"added": len(extra), "blank": blank, "kept_founding": len(founding)}


def _loose_itu(name: str) -> str:
    name = (name or "").split(",")[0]
    key = norm(name)
    for prefix in (
        "republic of the ",
        "republic of ",
        "independent state of ",
        "principality of ",
        "commonwealth of the ",
        "commonwealth of ",
        "kingdom of the ",
        "kingdom of ",
        "state of ",
        "people s republic of ",
        "democratic people s republic of ",
        "the former yugoslav republic of ",
        "federal and islamic republic of the ",
        "federated states of ",
        "plurinational state of ",
    ):
        if key.startswith(prefix):
            key = key[len(prefix):]
    return key.strip()


def _tokens(name: str) -> set[str]:
    return {w for w in _loose_itu(name).split() if len(w) >= 4 or "\u4e00" <= w[:1] <= "\u9fff"}


def add_itu_directory(members: list[dict]) -> dict:
    """会员名册 Member Since。1866-01-01 那一组是名册给创始国的写法，不另开。已有同日同行的不重复。"""
    rows = read_tsv(SRC / "itu_directory_member_since.tsv")
    by_date: dict[str, list[dict]] = {}
    for member in members:
        if member.get("from"):
            by_date.setdefault(member["from"], []).append(member)
    dir_by_date: dict[str, list[dict]] = {}
    for rec in rows:
        dir_by_date.setdefault(rec["member_since"], []).append(rec)
    added = []
    skipped_1866 = []
    for rec in rows:
        day = rec["member_since"]
        if day == "1866-01-01":
            skipped_1866.append(rec["name"])
            continue
        same = by_date.get(day) or []
        tokens = _tokens(rec["name"])
        overlap = any(tokens & _tokens(m.get("name") or "") for m in same)
        same_translation = len(same) == 1 and len(dir_by_date.get(day) or []) == 1
        if overlap or same_translation:
            continue
        row = {
            "name": rec["name"] + "（名册现称）",
            "from": day,
            "track": "dated",
            "hide_before": True,
            "role": "成员国",
            "note": (
                f"国际电信联盟会员名册 Member Since 栏写 {day}。"
                "名册用现在的国名，不改写成当时政权。"
                "1992年日内瓦宪法的交存日不是这一栏，不拿来改会籍起算。"
                "退出、暂停无逐条记录。"
            ),
        }
        members.append(row)
        by_date.setdefault(day, []).append(row)
        added.append(rec["name"])
    return {"added": added, "skipped_1866": skipped_1866}


def _mem(name, start, note, role="成员国", **extra):
    row = {
        "name": name,
        "from": start,
        "track": "dated",
        "hide_before": True,
        "role": role,
        "note": note,
    }
    row.update(extra)
    return row


def _upsert(data, org, after_id):
    orgs = data["orgs"]
    for i, old in enumerate(orgs):
        if old["id"] == org["id"]:
            orgs[i] = org
            return
    idx = next(i for i, old in enumerate(orgs) if old["id"] == after_id)
    orgs.insert(idx + 1, org)


def early_orgs() -> list[tuple[dict, str]]:
    """只写入官网上有完整日子的成员。年而没有日的变化写在注里，不设停止日。"""
    ccnr_states = (
        "史页写1815年6月9日《维也纳会议最后议定书》附件16B设立委员会，总部美因茨，"
        "成员是沿岸的巴登、巴伐利亚、黑森、拿骚、普鲁士，以及法国和荷兰。"
        "1919年6月28日凡尔赛条约这一天起，史页写由德国取代各邦。"
    )
    ccnr = {
        "id": "ccnr",
        "zh": "莱茵河航运中央委员会",
        "en": "Central Commission for the Navigation of the Rhine",
        "type": "organization",
        "type_zh": "正式国际组织",
        "from": "1815-06-09",
        "until": None,
        "signed": None,
        "effective": "1815-06-09",
        "headquarters": [
            {"from": "1815-06-09", "until": "1919-06-28", "text": "美因茨。1860年迁到曼海姆，史页没有写日，不另设一行。"},
            {"from": "1919-06-28", "text": "斯特拉斯堡。史页写凡尔赛条约把总部改到这里。"},
        ],
        "summary": (
            "委员会史页写：1815年6月9日《维也纳会议最后议定书》附件16B设立中央委员会，总部在美因茨。"
            "1868年10月17日曼海姆文件改了航行规则，组织还是这一个。"
            "1871年《法兰克福条约》之后法国不再是会员，史页没有写日，不设停止日。"
            "1919年6月28日凡尔赛条约改组委员会，法国回到，瑞士、比利时、英国、意大利加入，德国取代各邦。"
            "德国和意大利退出的年份，史页写1936年，组织页写意大利是1935年，两说都没有日，不设停止日。"
            "1945年11月20日复会时的代表团是美国、比利时、英国、荷兰、法国、瑞士。美国1961年离开、英国1993年离开、德国1950年才回来，都只有年，不设停止日或恢复日。"
        ),
        "incomplete": True,
        "list_note": (
            "只写入史页给了完整日子的成员。没有日的退出、恢复和暂停不设日子，标无。"
            "各邦在1919年6月28日起由德国取代，这是史页把变化系在凡尔赛条约这一天，不是另一份退出文书。"
        ),
        "sources": [
            {"label": "莱茵河航运中央委员会史", "url": "https://www.ccr-zkr.org/en/history"},
            {"label": "委员会的成员说明", "url": "https://www.ccr-zkr.org/11030200-en.html"},
        ],
        "members": [
            _mem("Baden", "1815-06-09", ccnr_states, until="1919-06-28", how="replaced"),
            _mem("Bavaria", "1815-06-09", ccnr_states, until="1919-06-28", how="replaced"),
            _mem("Hesse（史页未写是哪一个）", "1815-06-09", ccnr_states + "史页只写 Hesse，没有写是哪一个黑森，不挂编号。", until="1919-06-28", how="replaced"),
            _mem("Nassau", "1815-06-09", ccnr_states, until="1919-06-28", how="replaced"),
            _mem("Prussia（史页未区分王国和总条目）", "1815-06-09", ccnr_states + "图里同时有普鲁士和普鲁士王国，史页只写 Prussia，不挂编号。", until="1919-06-28", how="replaced"),
            _mem("France", "1815-06-09", "1815年6月9日起是成员。史页写1871年《法兰克福条约》之后不再是会员，没有写日，不设停止日。1919年6月28日凡尔赛条约写法国回到，前一行没有断开，不另开一行。"),
            _mem("Netherlands", "1815-06-09", "1815年6月9日起是成员。1919年6月28日以后史页仍把它算在成员里。"),
            _mem("Germany", "1919-06-28", "史页写凡尔赛条约这一天起德国取代各邦。1936年德国正式退出、1950年才回来，都只有年，不设停止日，所以1936年以后这一行仍显示。"),
            _mem("Switzerland", "1919-06-28", "史页写凡尔赛条约这一天起瑞士加入。"),
            _mem("Belgium", "1919-06-28", "史页写凡尔赛条约这一天起比利时加入。"),
            _mem("United Kingdom", "1919-06-28", "史页写凡尔赛条约这一天起英国加入。组织页写1993年离开，没有写日，不设停止日。"),
            _mem("Italy", "1919-06-28", "史页写凡尔赛条约这一天起意大利加入。史页写1936年正式退出，组织页写1935年放弃参加。两说都没有日，不择一，不设停止日。"),
            _mem("United States", "1945-11-20", "史页写1945年11月20日复会时有美国代表团，并写美国在战后是成员、1961年离开。1961年没有写日，不设停止日。"),
        ],
    }
    sign = (
        "国际计量局米制公约页把这一国列为1875年的最初签署方。页上没有写批准日或生效日，"
        "所以这一行只是签署方，不写成已经生效的缔约方。"
    )
    bipm = {
        "id": "bipm",
        "zh": "国际计量局（米制公约）",
        "en": "International Bureau of Weights and Measures",
        "type": "organization",
        "type_zh": "正式国际组织",
        "from": "1875-05-20",
        "until": None,
        "signed": "1875-05-20",
        "effective": None,
        "headquarters": [{"from": "1875-05-20", "text": "塞夫尔，布雷特伊馆。"}],
        "summary": (
            "米制公约页写：公约1875年5月20日签署，1921年修订，并设立国际计量局。"
            "公约对各国生效的日子这一页没有写，所以不填生效日。"
            "最初签署方按该页名单写入，后来的会籍不从签署推断。"
            "有完整加入日或除名日的，另按国际计量局页面写入。只有年月、没有日的不编。"
        ),
        "incomplete": True,
        "list_note": (
            "签署方不是生效后的缔约方名单。加入日只采用写到日的官方记载。"
            "摩洛哥、厄瓜多尔、白俄罗斯、爱沙尼亚、哥斯达黎加等只有年月，不编。"
            "退出和暂停：除多米尼加的除名日外，这一批没有写到日的记录，标无。"
        ),
        "sources": [
            {"label": "米制公约与最初签署方", "url": "https://www.bipm.org/en/metre-convention"},
            {"label": "国际计量局会员国", "url": "https://www.bipm.org/en/member-states"},
            {"label": "多米尼加的批准、除名和再加入", "url": "https://www.bipm.org/en/countries/do"},
            {"label": "国际计量委员会主席2014年报告", "url": "https://www.bipm.org/documents/20126/17315032/25th-CGPM-Report-of-CIPM-President-EN.pdf/3cf45835-d939-7577-fc8f-cc3f2ae2310b"},
            {"label": "国际计量委员会主席2018年报告", "url": "https://www.bipm.org/documents/20126/44023306/26th-CGPM-Report-of-CIPM-President-EN.pdf/a1aa6cf7-03ef-64a8-d958-af5a97a773b3"},
        ],
        "members": [
            _mem(name, "1875-05-20", sign, role="签署方")
            for name in (
                "Germany", "Argentina", "Austria-Hungary", "Belgium", "Brazil", "Denmark",
                "Spain", "United States of America", "France", "Italy", "Peru", "Portugal",
                "Russia", "Sweden and Norway", "Switzerland", "Türkiye", "Venezuela",
            )
        ] + [
            _mem("Dominican Republic", "1954-02-24", "国家页写1954年2月24日首次批准成为会员，2015年1月1日起被除名。", until="2015-01-01", how="removed"),
            _mem("Dominican Republic", "2026-04-09", "国家页写2026年4月9日再次加入。", hide_before=True),
            _mem("Tunisia", "2012-02-01", "国际计量委员会主席2014年报告：2012年2月1日加入。原为联系成员。"),
            _mem("Colombia", "2013-02-06", "国际计量委员会主席2014年报告：2013年2月6日加入。"),
            _mem("Iraq", "2013-08-20", "国际计量委员会主席2014年报告：2013年8月20日加入。"),
            _mem("Lithuania", "2015-04-16", "国际计量委员会主席2018年报告：2015年4月16日由联系成员转为公约缔约方。"),
            _mem("United Arab Emirates", "2015-04-27", "国际计量委员会主席2018年报告：2015年4月27日加入。"),
            _mem("Slovenia", "2016-03-23", "国际计量委员会主席2018年报告：2016年3月23日由联系成员转为公约缔约方。"),
            _mem("Montenegro", "2018-01-24", "国际计量委员会主席2018年报告：2018年1月24日由联系成员转为公约缔约方。"),
            _mem("Ukraine", "2018-08-07", "国际计量委员会主席2018年报告：2018年8月7日由联系成员转为公约缔约方。"),
            _mem("Peru", "2026-08-11", "会员国页写：秘鲁2026年8月11日加入，成为会员。1875年的签署不写成一直是会员。"),
            _mem("Azerbaijan", "2026-08-17", "会员国页写：阿塞拜疆2026年8月17日加入米制公约，成为会员。"),
        ],
    }
    ilo_note = "国际劳工组织太平洋新闻（2018年12月，刊在劳工组织网站）写的加入日。"
    ilo = {
        "id": "ilo",
        "zh": "国际劳工组织",
        "en": "International Labour Organization",
        "type": "organization",
        "type_zh": "正式国际组织",
        "from": "1919-06-28",
        "until": None,
        "signed": "1919-06-28",
        "effective": None,
        "headquarters": [{"from": "1919-06-28", "text": "1920年起在日内瓦。史页没有写迁入的日子。"}],
        "summary": (
            "劳工组织关于页写1919年创立，是凡尔赛条约的一部分。图书馆史页写和约于1919年6月28日通过，劳动条款成为章程。"
            "章程何时单独生效，这两页没有写成另一个日子，所以不填生效日。"
            "1976年图书馆文件列出29个创始会员和另外13个也被称作创始会员的国家，没有逐国写日。"
            "史页写这29国是批准凡尔赛条约后同时成为国联和劳工组织会员。加入日因此用联合国条约集里该国的国联加入日，不把1919年6月28日写成已经是会员。"
            "中国在国联名册里写明没有批准凡尔赛条约，创始名单虽有中国，这里不编。"
            "罗马尼亚的国联加入日两种记载，不择一，不编。"
        ),
        "incomplete": True,
        "list_note": (
            "名单不完整。创始会员的日子不是劳工组织单独的批准书，是条约集的国联加入日，依据是史页写的同时成为两边会员。"
            "中国、罗马尼亚不编。后来的加入仍只收写到日的。"
            "章程写退出通知两年后生效。这一批没有打开逐国通知日，退出标无。"
        ),
        "sources": [
            {"label": "国际劳工组织关于页", "url": "https://www.ilo.org/about-ilo"},
            {"label": "1919年创立说明", "url": "https://webapps.ilo.org/static/english/lib/century/"},
            {"label": "法律顾问：库克群岛和汤加的加入日", "url": "https://www.ilo.org/about-ilo/organizational-structure-international-labour-office/office-legal-adviser/institutional-governance-and-official-meetings"},
            {"label": "总干事报告：汤加2016年2月24日成为会员", "url": "https://www.ilo.org/media/199156/download"},
            {"label": "太平洋新闻里的加入日", "url": "https://www.ilo.org/media/413336/download"},
            {"label": "乌克兰1954年5月12日成为会员", "url": "https://www.ilo.org/sites/default/files/wcmsp5/groups/public/@europe/@ro-geneva/@sro-budapest/documents/publication/wcms_712299.pdf"},
        ],
        "members": [
            _mem(name, day, "1976年劳工组织图书馆文件列为创始会员。加入日用联合国条约集的国联加入日，因为史页写批准凡尔赛条约就同时成为国联和劳工组织会员。")
            for name, day in (
                ("Belgium", "1920-01-10"),
                ("Bolivia", "1920-01-10"),
                ("Brazil", "1920-01-10"),
                ("Canada", "1920-01-10"),
                ("Australia", "1920-01-10"),
                ("South Africa", "1920-01-10"),
                ("New Zealand", "1920-01-10"),
                ("India", "1920-01-10"),
                ("Cuba", "1920-03-08"),
                ("Czechoslovakia", "1920-01-10"),
                ("France", "1920-01-10"),
                ("Greece", "1920-03-30"),
                ("Guatemala", "1920-01-10"),
                ("Haiti", "1920-06-30"),
                ("Honduras", "1920-11-03"),
                ("Italy", "1920-01-10"),
                ("Japan", "1920-01-10"),
                ("Liberia", "1920-06-30"),
                ("Nicaragua", "1920-11-03"),
                ("Panama", "1920-11-25"),
                ("Peru", "1920-01-10"),
                ("Poland", "1920-01-10"),
                ("Portugal", "1920-04-08"),
                ("Serbo-Croatian-Slovene State", "1920-02-10"),
                ("Siam", "1920-01-10"),
                ("Uruguay", "1920-01-10"),
                ("Argentina", "1920-01-10"),
                ("Chile", "1920-01-10"),
                ("Colombia", "1920-02-16"),
                ("Denmark", "1920-03-08"),
                ("Netherlands", "1920-03-09"),
                ("Norway", "1920-03-09"),
                ("Paraguay", "1920-01-10"),
                ("Persia", "1920-01-10"),
                ("Salvador", "1920-03-10"),
                ("Spain", "1920-01-10"),
                ("Sweden", "1920-03-09"),
                ("Switzerland", "1920-03-08"),
                ("Venezuela", "1920-03-03"),
            )
        ] + [
            _mem("United Kingdom", "1920-01-10", "创始名单写 British Empire。条约集把联合王国、各自治领和英属印度分成不同会员，这一行只对联合王国，日子是1920年1月10日。"),
        ] + [
            _mem("Ukraine", "1954-05-12", "劳工组织出版物写：乌克兰苏维埃社会主义共和国1954年5月12日按章程第1条第3款成为会员，总干事同日发电通知。"),
            _mem("Fiji", "1974-04-19", ilo_note),
            _mem("Papua New Guinea", "1976-05-01", ilo_note),
            _mem("Solomon Islands", "1984-05-28", ilo_note),
            _mem("Kiribati", "2000-02-03", ilo_note),
            _mem("Vanuatu", "2003-05-22", ilo_note),
            _mem("Samoa", "2005-03-07", ilo_note),
            _mem("Marshall Islands", "2007-07-03", ilo_note),
            _mem("Tuvalu", "2008-05-27", ilo_note),
            _mem("Palau", "2012-05-29", ilo_note),
            _mem("Cook Islands", "2015-06-12", "法律顾问页写库克群岛2015年6月12日加入。太平洋新闻写同一天。"),
            _mem("Tonga", "2016-02-24", "总干事2016年2月报告写：接受书2016年2月24日收到，汤加同日成为第187个会员。法律顾问页写同一天。"),
        ],
    }
    for member in ilo["members"]:
        if member["name"] == "India":
            member["note"] += "国联名册写这一席是英属印度，不是1947年以后的印度共和国。对不上后来的印度就不挂。"
        if member["name"] == "South Africa":
            member["note"] += "国联名册写南非联邦。后来的南非共和国不回填。"
        if member["name"] == "Siam":
            member["note"] += "国联名册写暹罗。后来称泰国，改名日不在会员表上，不改名。"
        if member["name"] == "Persia":
            member["note"] += "国联名册写波斯。1935年起对外称伊朗，改名日不在会员表上，不改名。"
    return [(ccnr, "concert"), (bipm, "upu"), (ilo, "pca")]


def apply_pca_admin(members: list[dict]) -> dict:
    """表上名称对上两个政权时，只在能指出这一天的行政权时才挂。其余写明不挂的理由。"""
    fixes = {
        "Georgia（表上名称）": (
            "Q230",
            "表上的 Georgia 在2015-03-22对上格鲁吉亚和美国的佐治亚州。缔约方是国家，挂格鲁吉亚。",
        ),
        "Mexico（表上名称）": (
            "Q96",
            "表上的 Mexico 同时对上国家和墨西哥州。缔约方是国家，挂墨西哥。",
        ),
        "Spain（表上名称）": (
            "Q1044536",
            "西班牙政权链在1900-09-04只有复辟这一行，1874-12-29至1931-04-14。",
        ),
        "Netherlands, the Kingdom of the（表上名称）": (
            "Q29999",
            "表上写的是王国。荷兰王国从1815-03-16起盖住1900-09-04。长时段的荷兰条目也叫荷兰，不挂那一条。",
        ),
        "Bulgaria（表上名称）": (
            "Q815731",
            "1900-09-04保加利亚公国还在，1878-03-03至1908-09-22。王国从1908-09-22才起。表上只写 Bulgaria。",
        ),
        "São Tomé e Principe（表上名称）": (
            "Q1039",
            "表上写法是 e Principe，图上是 and Príncipe。2014-11-04只有圣多美和普林西比盖住这一天。",
        ),
        "Cuba（表上名称）": (
            "Q14905932",
            "1907-06-15古巴共和国（1902-05-20至1959-01-01）和长时段的古巴都叫 Cuba。挂有起止的共和国。",
        ),
        "Mauritius（表上名称）": (
            "Q14759030",
            "1970-08-03毛里求斯还是英联邦王国，1968-03-12至1992-03-12。长时段条目也叫毛里求斯，挂这一天的王国。",
        ),
        "Venezuela（表上名称）": (
            "Q5848651",
            "1907年委内瑞拉合众国还在。图上的起止只写到年，1864至1953。长时段的委内瑞拉也叫这个名字，挂合众国。",
        ),
        "Democratic Republic of the Congo（表上名称）": (
            "Q618399",
            "表上用现在的国名。1961-03-25盖住这一天的具体政权是刚果共和国（利奥波德维尔），结束只写到1971年。",
        ),
        "Hungary（表上名称）": (
            "Q171150",
            "1918-11-16图上的匈牙利王国还在，写到1946-02-01。长时段的匈牙利也叫这个名字，挂王国。1918年11月的政权变化这套图没有另开一行。",
        ),
    }
    refuses = {
        "Denmark（表上名称）": "丹麦和丹麦王国都盖住1900-09-04，而且都没有结束日，不择一。",
        "Serbia（表上名称）": "塞尔维亚这一条的起始只写到2006年，按年起始盖不住2006-06-05，不挂。",
        "Sri Lanka（表上名称）": "1955-02-09的政权是锡兰自治领。表上写的是后来的国名 Sri Lanka，不回填。",
        "Türkiye（表上名称）": "1907-06-12的政权是奥斯曼帝国。表上写 Türkiye，不把现称挂到帝国上。",
        "Ukraine（表上名称）": "1962-04-04乌克兰苏维埃社会主义共和国的名称不是 Ukraine，不挂。",
        "China（表上名称）": "1904年的清朝没有以表上的 China 作为唯一名称，不挂。",
    }
    linked = 0
    for member in members:
        name = member.get("name") or ""
        if member.get("qid"):
            continue
        if name in fixes:
            qid, why = fixes[name]
            member["qid"] = qid
            member["match"] = [qid]
            note = member.get("note") or ""
            if "编号：" not in note:
                member["note"] = note + "编号：" + why
            linked += 1
        elif name in refuses and refuses[name] not in (member.get("note") or ""):
            member["note"] = (member.get("note") or "") + refuses[name]
    return {"linked": linked}


def _dated_members(path: Path, note_fn, role_col: bool = False) -> list[dict]:
    members = []
    for rec in read_tsv(path):
        role = rec.get("role") or "成员国"
        members.append({
            "name": rec["name"] + "（表上名称）",
            "from": rec["member_since"],
            "track": "dated",
            "hide_before": True,
            "role": role,
            "note": note_fn(rec),
        })
    return members


def _drop_wrong_qid(members: list[dict], name: str, qid: str, why: str) -> None:
    for member in members:
        if member.get("name") == name and member.get("qid") == qid:
            member.pop("qid", None)
            member.pop("match", None)
            note = member.get("note") or ""
            if "编号：" in note:
                note = note.split("编号：", 1)[0]
            member["note"] = note + why


def who_org() -> dict:
    url = "https://apps.who.int/gb/bd/PDF/Members_WHO_updates_as_at_31May2018.pdf"
    members = _dated_members(
        SRC / "who_members.tsv",
        lambda rec: (
            f"世界卫生组织基本文件会员表（截至2018年5月31日）写 {rec['name']} 于 {rec['member_since']} 成为《组织法》缔约方"
            + ("，身份是准会员。" if rec.get("role") == "准会员" else "。")
            + "退出、暂停这一表没有写。"
            f" {url}"
        ),
        role_col=True,
    )
    linked = link_polities(members, lambda m: True)
    _drop_wrong_qid(
        members,
        "China（表上名称）",
        "Q148",
        "1946年成为缔约方的名称是 China，不是后来的中华人民共和国，不挂。",
    )
    if any(m.get("name") == "China（表上名称）" and not m.get("qid") for m in members):
        linked["linked"] = sum(1 for m in members if m.get("qid"))
        linked["unlinked"] = sum(1 for m in members if not m.get("qid"))
    return {
        "id": "who",
        "zh": "世界卫生组织",
        "en": "World Health Organization",
        "type": "organization",
        "type_zh": "正式国际组织",
        "from": "1948-04-07",
        "until": None,
        "signed": None,
        "effective": None,
        "headquarters": [{
            "from": "1948-04-07",
            "text": "基本文件这一份没有写总部启用日。",
        }],
        "summary": (
            "会员按基本文件里成为《组织法》缔约方的日子写入，表截至2018年5月31日。"
            "1948年4月7日已有会员在这一天成为缔约方，名册从这一天起显示。"
            "更早成为缔约方的国家不把组织提前到1946年。"
            "这一表没有写退出和暂停。"
        ),
        "incomplete": True,
        "list_note": (
            f"写入{len(members)}行，其中准会员2行。2018年5月31日以后的新会员这一份没有，不补。"
            f"加入日当天能唯一对上政权编号的有{linked['linked']}行，对不上的{linked['unlinked']}行不挂。"
        ),
        "sources": [{"label": "世界卫生组织基本文件会员表（2018-05-31）", "url": url}],
        "members": members,
    }


def wto_org() -> dict:
    url = "https://www.wto.org/english/res_e/booksp_e/sli_e/4WTOMembers.pdf"
    members = _dated_members(
        SRC / "wto_members.tsv",
        lambda rec: (
            f"《WTO法律文件状况》2021年版会员表写 {rec['name']} 的会籍日是 {rec['member_since']}。"
            "关贸总协定1947年的加入日这一表没有，不另编。"
            "脚注写2009年12月1日欧洲联盟接替欧洲共同体，会籍日仍是1995年1月1日，不另开一行。"
            f" {url}"
        ),
    )
    linked = link_polities(members, lambda m: True)
    for name, why in (
        ("Hong Kong, China（表上名称）", "香港是单独关税区，不挂到中国的政权编号上。"),
        ("Macao, China（表上名称）", "澳门是单独关税区，不挂到中国的政权编号上。"),
        ("Separate Customs Territory of Taiwan, Penghu, Kinmen and Matsu（表上名称）", "表上是单独关税区，不挂到中国或中华民国的政权编号上。"),
        ("China, People's Republic of（表上名称）", ""),
    ):
        if name.startswith("China, People's Republic of"):
            for member in members:
                if member.get("name") == name and not member.get("qid"):
                    member["qid"] = "Q148"
                    member["match"] = ["Q148"]
                    member["note"] += "表上写明 People's Republic of China，2001-12-11挂中华人民共和国。"
            continue
        if why:
            for member in members:
                if member.get("name") == name and member.get("qid"):
                    member.pop("qid", None)
                    member.pop("match", None)
                    note = member.get("note") or ""
                    if "编号：" in note:
                        note = note.split("编号：", 1)[0]
                    member["note"] = note + why
    linked = {"linked": sum(1 for m in members if m.get("qid")), "unlinked": sum(1 for m in members if not m.get("qid"))}
    return {
        "id": "wto",
        "zh": "世界贸易组织",
        "en": "World Trade Organization",
        "type": "organization",
        "type_zh": "正式国际组织",
        "from": "1995-01-01",
        "until": None,
        "signed": "1994-04-15",
        "effective": "1995-01-01",
        "headquarters": [{
            "from": "1995-01-01",
            "text": "这一份会员表没有写总部启用日。",
        }],
        "summary": (
            "《WTO法律文件状况》写《建立世界贸易组织协定》1995年1月1日生效。"
            "166个会员按该表的会籍日写入。"
            "关贸总协定1947年缔约方的加入日这一表没有，不编。"
            "退出和暂停这一表没有写。"
        ),
        "incomplete": True,
        "list_note": (
            "166行与该表的会员数一致。单独关税区不挂国家编号。"
            "欧洲联盟一行的会籍日是1995年1月1日，脚注写2009年12月1日接替欧洲共同体。"
            f"加入日当天能唯一对上政权编号的有{linked['linked']}行，对不上的{linked['unlinked']}行不挂。"
            "关贸总协定的逐日名单仍缺。"
        ),
        "sources": [{"label": "WTO法律文件状况（2021）会员表", "url": url}],
        "members": members,
    }


def nato_org() -> dict:
    page = "https://www.nato.int/cps/en/natohq/topics_52044.htm"
    founders = (
        "Belgium", "Canada", "Denmark", "France", "Iceland", "Italy",
        "Luxembourg", "Netherlands", "Norway", "Portugal", "United Kingdom", "United States",
    )
    later = (
        ("Greece", "1952-02-18", "页面写希腊1952年2月18日加入。"),
        ("Türkiye", "1952-02-18", "页面写土耳其1952年2月18日加入。"),
        ("Germany", "1955-05-06", "页面写德意志联邦共和国1955年5月6日成为第15个会员。同一页写1990年10月3日德国统一后，原民主德国各州加入联邦德国的这一会籍，不另开民主德国一行。"),
        ("Spain", "1982-05-30", "页面写西班牙1982年5月30日加入。"),
        ("Czechia", "1999-03-12", "页面写捷克1999年3月12日加入。"),
        ("Hungary", "1999-03-12", "页面写匈牙利1999年3月12日加入。"),
        ("Poland", "1999-03-12", "页面写波兰1999年3月12日加入。"),
        ("Bulgaria", "2004-03-29", "页面写保加利亚2004年3月29日加入。"),
        ("Estonia", "2004-03-29", "页面写爱沙尼亚2004年3月29日加入。"),
        ("Latvia", "2004-03-29", "页面写拉脱维亚2004年3月29日加入。"),
        ("Lithuania", "2004-03-29", "页面写立陶宛2004年3月29日加入。"),
        ("Romania", "2004-03-29", "页面写罗马尼亚2004年3月29日加入。"),
        ("Slovakia", "2004-03-29", "页面写斯洛伐克2004年3月29日加入。"),
        ("Slovenia", "2004-03-29", "页面写斯洛文尼亚2004年3月29日加入。"),
        ("Albania", "2009-04-01", "页面写阿尔巴尼亚2009年4月1日加入。"),
        ("Croatia", "2009-04-01", "页面写克罗地亚2009年4月1日加入。"),
        ("Montenegro", "2017-06-05", "页面写黑山2017年6月5日加入。"),
        ("North Macedonia", "2020-03-27", "页面写北马其顿2020年3月27日加入。"),
        ("Finland", "2023-04-04", "页面写芬兰2023年4月4日交存加入书，成为第31个会员。"),
        ("Sweden", "2024-03-07", "页面写瑞典2024年3月7日交存加入书，成为第32个会员。"),
    )
    members = []
    for name in founders:
        note = f"北约会员国页写1949年4月4日十二国在华盛顿签署北大西洋条约，组织在这一天成立。批准书在随后五个月内交存，逐国批准日这一页没有写。 {page}"
        if name == "France":
            note += "1966年退出统一军事结构，这一页没有写到日，不是退出组织。2009年4月斯特拉斯堡和凯尔峰会宣布全面参加，没有写到日。"
        members.append({
            "name": name,
            "from": "1949-04-04",
            "track": "dated",
            "hide_before": True,
            "role": "成员国",
            "note": note,
        })
    for name, day, why in later:
        members.append({
            "name": name,
            "from": day,
            "track": "dated",
            "hide_before": True,
            "role": "成员国",
            "note": why + " " + page,
        })
    linked = link_polities(members, lambda m: True)
    return {
        "id": "nato",
        "zh": "北大西洋公约组织",
        "en": "North Atlantic Treaty Organization",
        "type": "organization",
        "type_zh": "正式国际组织",
        "from": "1949-04-04",
        "until": None,
        "signed": "1949-04-04",
        "effective": None,
        "headquarters": [{
            "from": "1949-04-04",
            "text": "1949年4月4日在华盛顿签署。政治总部后来在巴黎，1966年后迁到比利时。迁址的日子这一页没有写到日。",
        }],
        "summary": (
            "北约会员国页写：1949年4月4日十二国签署北大西洋条约，组织在这一天成立。"
            "十二国的批准日没有逐国写出。后来的二十国按该页写明的加入日列入。"
            "法国1966年退出的是统一军事结构，不是会籍。退出日没有写到日。"
        ),
        "incomplete": False,
        "list_note": (
            "32个会员都在北约会员国页上。"
            "十二个创始国用签署日1949-04-04，逐国批准日这一页没有，不另编。"
            f"加入日当天能唯一对上政权编号的有{linked['linked']}行，对不上的{linked['unlinked']}行不挂。"
        ),
        "sources": [{"label": "北约会员国页", "url": page}],
        "members": members,
    }


def _linked_org(oid, zh, en, start, signed, summary, note, sources, members, until=None):
    linked = link_polities(members, lambda m: True)
    return {
        "id": oid,
        "zh": zh,
        "en": en,
        "type": "organization",
        "type_zh": "正式国际组织",
        "from": start,
        "until": until,
        "signed": signed,
        "effective": start,
        "headquarters": [{"from": start, "text": "这一份来源没有写总部启用日。"}],
        "summary": summary,
        "incomplete": True,
        "list_note": note + f"加入日当天能唯一对上政权编号的有{linked['linked']}行，对不上的{linked['unlinked']}行不挂。",
        "sources": sources,
        "members": members,
    }


def _rows(pairs, note):
    return [{
        "name": name,
        "from": day,
        "track": "dated",
        "hide_before": True,
        "role": "成员国",
        "note": note(name, day),
    } for name, day in pairs]


def au_org() -> dict:
    url = "https://au.int/en/member_states/countryprofiles2"
    members = []
    for rec in read_tsv(SRC / "au_members.tsv"):
        members.append({
            "name": rec["name"] + "（页上现称）",
            "from": rec["member_since"],
            "track": "dated",
            "hide_before": True,
            "role": "成员国",
            "note": f"非洲联盟会员页写加入非统或非盟的日子是 {rec['member_since']}。页上用现在的国名，不改写成当时政权。 {url}",
        })
    return _linked_org(
        "au", "非洲统一组织／非洲联盟", "African Union",
        "1963-05-25", "1963-05-25",
        "非洲联盟会员页写：下列日期是加入非盟或其前身非统的日子。页上写非盟现有55个会员国，这一页列出52个有日子的。非盟接替非统的日子这一页没有写。退出和暂停没有写到日。",
        "写入52行。页上说55个会员，缺的3个这一页没有列出日子，不补。名称用页上的现称。",
        [{"label": "非洲联盟会员国及加入非统或非盟的日子", "url": url}],
        members,
    )


def asean_org() -> dict:
    guide = "https://asean.org/wp-content/uploads/2021/11/Model-ASEAN-Meeting-a-Guidebook-understanding-ASEAN-Processes-and-mechanisms.pdf"
    decl = "https://treaties.un.org/doc/Publication/UNTS/Volume%201331/volume-1331-I-22341-English.pdf"
    pairs = (
        ("Indonesia", "1967-08-08"),
        ("Malaysia", "1967-08-08"),
        ("The Philippines", "1967-08-08"),
        ("Singapore", "1967-08-08"),
        ("Thailand", "1967-08-08"),
        ("Brunei Darussalam", "1984-01-07"),
        ("Viet Nam", "1995-07-28"),
        ("Lao PDR", "1997-07-23"),
        ("Myanmar", "1997-07-23"),
        ("Cambodia", "1999-04-30"),
    )
    members = _rows(pairs, lambda name, day: (
        f"东盟秘书处《模拟东盟会议指南》第2章表2.1写 {name} 的加入日是 {day}。"
        "联合国条约集第1331卷脚注写《曼谷宣言》1967年8月8日因五国确定签署而生效。"
        "文莱加入宣言写1984年1月7日在雅加达签署，文莱成为第六个会员。"
        f" {guide}"
    ))
    return _linked_org(
        "asean", "东南亚国家联盟", "Association of Southeast Asian Nations",
        "1967-08-08", "1967-08-08",
        "《曼谷宣言》1967年8月8日在曼谷签署，条约集脚注写当天因五国确定签署而生效。后来五个会员的加入日用东盟秘书处指南表2.1。东帝汶的加入日各份文件不一致，不写入。",
        "写入10行。东帝汶不写入：入约文书写2025年10月20日签署，秘书处收到戳是10月25日，秘书长讲话写10月26日至28日峰会正式欢迎。日子不择一。",
        [
            {"label": "东盟秘书处指南表2.1：会员加入日", "url": guide},
            {"label": "联合国条约集：东盟宣言1967年8月8日生效", "url": decl},
            {"label": "文莱加入东盟宣言", "url": "https://asean.org/wp-content/uploads/2021/09/D-0089-OCRWatermark.pdf"},
        ],
        members,
    )


def warsaw_org() -> dict:
    url = "https://treaties.un.org/doc/Publication/UNTS/Volume%20219/volume-219-I-2962-English.pdf"
    deposits = {
        "Polish People's Republic": "1955-05-19",
        "German Democratic Republic": "1955-05-24",
        "Czechoslovak Republic": "1955-05-27",
        "People's Republic of Bulgaria": "1955-05-31",
        "Union of Soviet Socialist Republics": "1955-06-01",
        "Hungarian People's Republic": "1955-06-02",
        "Romanian People's Republic": "1955-06-03",
        "People's Republic of Albania": "1955-06-06",
    }
    members = _rows(tuple(deposits.items()), lambda name, day: (
        f"联合国条约集第219卷第2962号脚注：条约1955年6月6日生效，这一天是最后一份批准书交存日。"
        f"{name} 的批准书交存日是 {deposits[name]}。会籍从生效日算，不从交存日提前。"
        f" {url}"
    ))
    for m in members:
        m["from"] = "1955-06-06"
    return _linked_org(
        "warsaw", "华沙条约组织", "Warsaw Treaty Organization",
        "1955-06-06", "1955-05-14",
        "友好合作互助条约1955年5月14日在华沙签署。条约集脚注写1955年6月6日生效。八个签署国从生效日起列入。终止议定书的生效日这一批没有核到，不写停止日。",
        "写入8行。阿尔巴尼亚后来停止参加的日子、组织解散的日子，这一份条约集文本没有写，标待考。",
        [{"label": "联合国条约集第219卷：华沙条约及生效脚注", "url": url}],
        members,
    )


def oas_org() -> dict:
    url = "https://treaties.un.org/doc/Publication/UNTS/Volume%20119/volume-119-I-1609-English.pdf"
    early = (
        "Bolivia", "Brazil", "Colombia", "Costa Rica", "Dominican Republic", "Ecuador",
        "El Salvador", "Haiti", "Honduras", "Mexico", "Nicaragua", "Panama", "Paraguay",
        "United States of America",
    )
    members = _rows(tuple((n, "1951-12-13") for n in early), lambda name, day: (
        f"联合国条约集第119卷第1609号脚注：宪章1951年12月13日对已交存批准书的国家生效。{name} 在这一批名单里。 {url}"
    ))
    members += _rows((("Venezuela", "1951-12-29"),), lambda name, day: (
        f"同一脚注写宪章对委内瑞拉从1951年12月29日交存批准书之日起生效。 {url}"
    ))
    org = _linked_org(
        "oas", "美洲国家组织", "Organization of American States",
        "1951-12-13", "1948-04-30",
        "美洲国家组织宪章1948年4月30日在波哥大签署。条约集脚注写1951年12月13日生效。这一卷只列出当时已经生效的国家。后来批准的国家这一份没有日子，不补。",
        "写入15行。后来交存批准书的国家见美洲国家间人权委员会转载的交存表。",
        [{"label": "联合国条约集第119卷：美洲国家组织宪章生效脚注", "url": url}],
        members,
    )
    # 宪章第140条：对其余国家，按交存批准书的先后生效。交存日用美洲国家间人权委员会页。
    later_url = "https://cidh.oas.org/Basicos/English/Basic22b.CharterOAS_ratif.htm"
    charter = "https://www.oas.org/en/sla/dil/inter_american_treaties_A-41_charter_OAS.asp"
    later = (
        ("Cuba", "1952-07-16"),
        ("Chile", "1953-06-05"),
        ("Peru", "1954-02-12"),
        ("Guatemala", "1955-04-06"),
        ("Uruguay", "1955-09-01"),
        ("Argentina", "1956-04-10"),
        ("Trinidad and Tobago", "1967-03-17"),
        ("Barbados", "1967-11-15"),
        ("Jamaica", "1969-08-20"),
        ("Grenada", "1975-05-13"),
        ("Suriname", "1977-06-08"),
        ("Dominica", "1979-05-22"),
        ("Saint Lucia", "1979-05-22"),
        ("Antigua and Barbuda", "1981-12-03"),
        ("Saint Vincent and the Grenadines", "1981-12-03"),
        ("Bahamas", "1982-03-03"),
        ("Saint Kitts and Nevis", "1984-03-12"),
        ("Canada", "1990-01-08"),
        ("Belize", "1991-01-08"),
        ("Guyana", "1991-01-08"),
    )
    extra = _rows(later, lambda name, day: (
        f"美洲国家间人权委员会转载的宪章交存表写 {name} 的批准书交存日是 {day}。"
        f"宪章第140条：宪章对其余国家按交存批准书的先后生效。 {later_url} {charter}"
    ))
    org["members"].extend(extra)
    linked = link_polities(org["members"], lambda m: True)
    org["list_note"] = (
        "条约集第119卷写入生效时已交存的15国。后来20国用交存表的交存日，共35行。"
        "古巴1962年被停止参加的日子、委内瑞拉和尼加拉瓜退出的生效日，这一批没有在交存表上核到，不写停止日。"
        f"加入日当天能唯一对上政权编号的有{linked['linked']}行，对不上的{linked['unlinked']}行不挂。"
    )
    org["sources"].append({"label": "美洲国家间人权委员会：宪章签署与批准交存表", "url": later_url})
    org["sources"].append({"label": "美洲国家组织：宪章第140条", "url": charter})
    org["summary"] = (
        "美洲国家组织宪章1948年4月30日在波哥大签署。条约集脚注写1951年12月13日生效。"
        "后来国家按第140条从交存批准书之日起算。古巴、委内瑞拉、尼加拉瓜的停止日这一批未核。"
    )
    return org


def arab_org() -> dict:
    url = "https://treaties.un.org/doc/Publication/UNTS/Volume%2070/v70.pdf"
    pairs = (
        ("Transjordan", "1945-05-10"),
        ("Egypt", "1945-05-10"),
        ("Saudi Arabia", "1945-05-10"),
        ("Iraq", "1945-05-10"),
        ("Lebanon", "1945-06-01"),
        ("Syria", "1945-06-04"),
        ("Yemen", "1946-02-24"),
    )
    members = _rows(pairs, lambda name, day: (
        f"联合国条约集第70卷第248页：阿拉伯国家联盟公约对 {name} 从 {day} 起生效。名称用这一页的写法。 {url}"
    ))
    org = _linked_org(
        "arab", "阿拉伯国家联盟", "League of Arab States",
        "1945-05-10", "1945-03-22",
        "公约1945年3月22日在开罗签署。条约集第248页写1945年5月10日生效。也门1945年5月5日才签署，1946年2月24日生效。后来加入的国家这一页没有，不补。",
        "写入7个创始缔约方。后来加入的国家用联盟史页。",
        [{"label": "联合国条约集第70卷：阿拉伯国家联盟公约生效表", "url": url}],
        members,
    )
    hist = "http://www.leagueofarabstates.net/en/aboutlas/Pages/HistoricalOverView.aspx"
    hist_ar = "http://www.leagueofarabstates.net/ar/aboutlas/Pages/HistoricalOverView.aspx"
    country = "http://www.leagueofarabstates.net/en/aboutlas/Pages/CountryDataDetails.aspx"
    later = (
        ("Libya", "1953-03-28"),
        ("Tunisia", "1958-10-01"),
        ("Morocco", "1958-10-01"),
        ("Kuwait", "1961-07-20"),
        ("Algeria", "1962-08-16"),
        ("People's Democratic Republic of Yemen", "1967-12-12"),
        ("Bahrain", "1971-09-11"),
        ("Qatar", "1971-09-11"),
        ("Oman", "1971-09-29"),
        ("Mauritania", "1973-11-26"),
        ("Somalia", "1974-02-14"),
        ("Palestine", "1976-09-09"),
        ("Djibouti", "1977-09-04"),
        ("Comoros", "1993-11-20"),
    )
    extra = _rows(later, lambda name, day: (
        f"阿拉伯国家联盟史页写 {name} 加入的日子是 {day}。英文史页和阿拉伯文史页一致。 {hist}"
    ))
    for row in extra:
        if row["name"] == "People's Democratic Republic of Yemen":
            row["note"] += "史页写它后来在1990年5月22日与阿拉伯也门共和国统一。单独席位哪一天结束，史页没有写成会籍停止日，不设停止日。"
        if row["name"] == "Palestine":
            row["note"] += "史页写巴勒斯坦由巴勒斯坦解放组织代表，取得完全会员资格。不挂国家政权编号。"
    sudan = {
        "name": "Sudan",
        "from": "1957-01-19",
        "track": "dated",
        "hide_before": True,
        "role": "成员国",
        "join_uncertain_from": "1956-01-19",
        "join_uncertain_until": "1957-01-18",
        "note": (
            "会员国页写苏丹加入日是1956年1月19日。史页写1957年1月19日加入。"
            f"两说不择一。会籍从较晚的一天起算，较早的一天到前一天标加入日待考。 {country} {hist}"
        ),
    }
    uae = {
        "name": "United Arab Emirates",
        "from": "1971-12-06",
        "track": "dated",
        "hide_before": True,
        "role": "成员国",
        "join_uncertain_from": "1971-06-12",
        "join_uncertain_until": "1971-12-05",
        "note": (
            "会员国页写阿联酋加入日是1971年6月12日。史页写1971年12月6日。"
            f"两说不择一。会籍从较晚的一天起算，较早的一天到前一天标加入日待考。 {country} {hist}"
        ),
    }
    org["members"].extend(extra)
    org["members"].extend([sudan, uae])
    # 巴勒斯坦不是国家政权，不参与挂编号。
    linked = link_polities([m for m in org["members"] if m["name"] != "Palestine"], lambda m: True)
    org["list_note"] = (
        "创始7国仍用条约集生效日。后来16行用联盟史页；苏丹和阿联酋的会员国页与史页日子不一致，标加入日待考。"
        "创始国页上的加入日写成1945年3月22日签署日，与条约集生效日不同，创始行不改。"
        "埃及1979年暂停、利比亚2011年暂停，这一批没有核到官方决议日，不写。"
        f"除巴勒斯坦外，加入日当天能唯一对上政权编号的有{linked['linked']}行，对不上的{linked['unlinked']}行不挂。"
    )
    org["sources"].extend([
        {"label": "阿拉伯国家联盟史页：后来会员加入日", "url": hist},
        {"label": "阿拉伯国家联盟阿拉伯文史页", "url": hist_ar},
        {"label": "阿拉伯国家联盟会员国页", "url": country},
    ])
    org["summary"] = (
        "公约1945年3月22日在开罗签署。条约集写1945年5月10日生效。"
        "后来会员的加入日用联盟史页。苏丹和阿联酋两说不择一。"
    )
    return org


def oecd_org() -> dict:
    url = "https://www.oecd.org/en/about/legal.html"
    pairs = (
        ("Australia", "1971-06-07"), ("Austria", "1961-09-30"), ("Belgium", "1961-09-30"),
        ("Canada", "1961-09-30"), ("Chile", "2010-05-07"), ("Colombia", "2020-04-28"),
        ("Costa Rica", "2021-05-25"), ("Czech Republic", "1995-12-21"), ("Denmark", "1961-09-30"),
        ("Estonia", "2010-12-09"), ("Finland", "1969-01-28"), ("France", "1961-09-30"),
        ("Germany", "1961-09-30"), ("Greece", "1961-09-30"), ("Hungary", "1996-05-07"),
        ("Iceland", "1961-09-30"), ("Ireland", "1961-09-30"), ("Israel", "2010-09-07"),
        ("Italy", "1962-03-29"), ("Japan", "1964-04-28"), ("Korea", "1996-12-12"),
        ("Latvia", "2016-07-01"), ("Lithuania", "2018-07-05"), ("Luxembourg", "1961-12-07"),
        ("Mexico", "1994-05-18"), ("Netherlands", "1961-11-13"), ("New Zealand", "1973-05-29"),
        ("Norway", "1961-09-30"), ("Poland", "1996-11-22"), ("Portugal", "1961-09-30"),
        ("Slovak Republic", "2000-12-14"), ("Slovenia", "2010-07-21"), ("Spain", "1961-09-30"),
        ("Sweden", "1961-09-30"), ("Switzerland", "1961-09-30"), ("Türkiye", "1961-09-30"),
        ("United Kingdom", "1961-09-30"), ("United States", "1961-09-30"),
    )
    members = _rows(pairs, lambda name, day: (
        f"经合组织法律框架页写 {name} 的公约生效日是 {day}。页上写这一天是经合组织公约对该国生效的日子。 {url}"
    ))
    return _linked_org(
        "oecd", "经济合作与发展组织", "Organisation for Economic Co-operation and Development",
        "1961-09-30", "1960-12-14",
        "经合组织公约1960年12月14日在巴黎签署，1961年9月30日生效。页上列出38个会员，括号里是公约对该国生效的日子。退出和暂停这一页没有写。",
        "写入38行，与页上的会员数一致。",
        [{"label": "经合组织法律框架：会员及公约生效日", "url": url}],
        members,
    )


def coe_org() -> dict:
    url = "https://www.echr.coe.int/documents/d/echr/2010_Expo_50years_02_ENG"
    res = "https://rm.coe.int/0900001680a5da51"
    members = []
    for rec in read_tsv(SRC / "coe_members.tsv"):
        note = f"欧洲人权法院2010年展览页写 {rec['name']} 加入欧洲委员会的日子是 {rec['member_since']}。 {url}"
        row = {
            "name": rec["name"],
            "from": rec["member_since"],
            "track": "dated",
            "hide_before": True,
            "role": "成员国",
            "note": note,
        }
        if rec["name"] == "Greece":
            row["note"] += "议会大会史页写希腊1970年被迫退出，为期四年，没有写到日，不设停止日。"
        if rec["name"] == "Russian Federation":
            row["until"] = "2022-03-16"
            row["how"] = "expel"
            row["special_from"] = "2022-02-25"
            row["special_status"] = "代表权已暂停"
            row["note"] += (
                "部长委员会2022年3月16日第CM/Res(2022)2号决议：俄罗斯联邦从2022年3月16日起不再是会员。"
                "决议回顾2022年2月25日已暂停其代表权。 "
                + res
            )
        members.append(row)
    org = _linked_org(
        "coe", "欧洲委员会", "Council of Europe",
        "1949-05-05", "1949-05-05",
        "议会大会史页写1949年5月5日十国在伦敦签署欧洲委员会规约。会员加入日用欧洲人权法院2010年展览页。俄罗斯从2022年3月16日起不再是会员。",
        "写入47行，是展览页上的47国。希腊1970年退出只有年，不设停止日，所以这一行仍会显示为会员。",
        [
            {"label": "欧洲人权法院展览：会员加入日", "url": url},
            {"label": "部长委员会第CM/Res(2022)2号决议", "url": res},
            {"label": "议会大会：欧洲委员会起源", "url": "https://pace.coe.int/en/pages/brief-origins"},
        ],
        members,
    )
    return org


def seato_org() -> dict:
    url = "https://treaties.un.org/doc/publication/unts/volume%20209/volume-209-i-2819-english.pdf"
    pairs = (
        ("Thailand", "1955-02-19"),
        ("Australia", "1955-02-19"),
        ("France", "1955-02-19"),
        ("New Zealand", "1955-02-19"),
        ("Philippines", "1955-02-19"),
        ("United States of America", "1955-02-19"),
        ("United Kingdom of Great Britain and Northern Ireland", "1955-02-19"),
    )
    members = _rows(pairs, lambda name, day: (
        f"联合国条约集第209卷第2819号脚注：条约1955年2月19日生效。{name} 在这一天的生效名单里。"
        "泰国批准书交存日是1954年12月2日，会籍从生效日算。 "
        + url
    ))
    return _linked_org(
        "seato", "东南亚条约组织", "Southeast Asia Treaty Organization",
        "1955-02-19", "1954-09-08",
        "东南亚集体防务条约1954年9月8日在马尼拉签署。条约集脚注写1955年2月19日对七国生效。英国条约集第63号（1957）批准表写巴基斯坦批准书1955年2月19日交存，条约集生效名单没有巴基斯坦。两说不择一，巴基斯坦仍不写入。解散日这一批没有核到条约集或官方公报原文。",
        "写入7行。巴基斯坦不写入：英国条约集写1955年2月19日交存批准书，联合国条约集生效名单没有它。解散日待考。",
        [
            {"label": "联合国条约集第209卷：东南亚集体防务条约生效脚注", "url": url},
            {"label": "英国条约集第63号（1957）：批准书交存表", "url": "https://treaties.fcdo.gov.uk/data/Library2/pdf/1957-TS0063.pdf"},
        ],
        members,
    )


def cento_org() -> dict:
    url = "https://treaties.un.org/doc/Publication/UNTS/Volume%20233/v233.pdf"
    members = _rows(
        (("Iraq", "1955-04-15"), ("Turkey", "1955-04-15")),
        lambda name, day: f"联合国条约集第233卷第3264号脚注：巴格达条约1955年4月15日因互换批准书而生效。{name} 是缔约双方之一。 {url}",
    )
    members += _rows(
        (
            ("United Kingdom of Great Britain and Northern Ireland", "1955-04-15"),
            ("Pakistan", "1955-09-23"),
            ("Iran", "1955-11-03"),
        ),
        lambda name, day: (
            f"同一脚注写加入书交存日：英国1955年4月5日，巴基斯坦1955年9月23日，伊朗1955年11月3日。"
            f"{name} 这一行从 {day} 起。英国交存在条约生效之前，会籍不早于1955年4月15日。 {url}"
        ),
    )
    end = "https://treaties.un.org/doc/publication/unts/volume%201254/volume-1254-i-20550-english.pdf"
    status = "https://treaties.un.org/Pages/showDetails.aspx?objid=08000002801471cf"
    for row in members:
        if row["name"] in ("Iran", "Pakistan"):
            row["until"] = "1979-03-12"
            row["how"] = "withdraw"
            row["note"] += (
                " 联合国条约集第1254卷第20550号脚注：伊朗和巴基斯坦1979年3月12日退出公约和地位协定。"
                "脚注写这一情况由英国提供。 "
                + end
            )
        else:
            row["note"] += (
                " 同一卷照会写：代表理事会1979年4月30日决定解散中央条约组织，公约条文从这一决定日起在清算所需范围内终止。"
                "终止照会1979年10月9日生效。联合国条约现状表把伊拉克和土耳其的终止日写成1979年10月9日。"
                "两说不择一，不设停止日。 "
                + end + " " + status
            )
    org = _linked_org(
        "cento", "中央条约组织", "Central Treaty Organization",
        "1955-04-15", "1955-02-24",
        "伊拉克和土耳其1955年2月24日在巴格达签署互助合作公约。条约集脚注写1955年4月15日生效。伊朗和巴基斯坦按第1254卷脚注从1979年3月12日起退出。解散决定日和终止照会生效日不一致，组织不设停止日。",
        "写入5行。伊朗、巴基斯坦1979年3月12日退出。其余三国不设停止日：照会写1979年4月30日决定解散，现状表写1979年10月9日终止。",
        [
            {"label": "联合国条约集第233卷：巴格达条约生效与加入脚注", "url": url},
            {"label": "联合国条约集第1254卷：终止巴格达条约的照会", "url": end},
            {"label": "联合国条约现状：巴格达条约", "url": status},
        ],
        members,
    )
    return org


def sco_org() -> dict:
    about = "https://eng.sectsco.org/20170109/192193.html"
    astana = "https://eng.sectsco.org/files/297146/297146"
    iran = "https://eng.sectsco.org/20230704/Regular-SCO-Heads-of-State-Council-Meeting-948760.html"
    belarus = "https://eng.sectsco.org/20240704/1445827.html"
    founders = (
        "Republic of Kazakhstan",
        "People's Republic of China",
        "Kyrgyz Republic",
        "Russian Federation",
        "Republic of Tajikistan",
        "Republic of Uzbekistan",
    )
    members = _rows(tuple((n, "2001-06-15") for n in founders), lambda name, day: (
        f"上海合作组织介绍页写：2001年6月15日，六国元首在上海决定成立本组织。{name} 是这六国之一。"
        f"宪章2002年6月7日签署，2003年9月19日生效。会籍从成立决定日写，不从宪章生效日另起。 {about}"
    ))
    members += _rows(
        (("Republic of India", "2017-06-09"), ("Islamic Republic of Pakistan", "2017-06-09")),
        lambda name, day: (
            f"阿斯塔纳宣言写：国家元首理事会2017年6月9日在阿斯塔纳开会，并强调给予 {name} 正式会员资格。 {astana}"
        ),
    )
    members += _rows(
        (("Islamic Republic of Iran", "2023-07-04"),),
        lambda name, day: f"秘书处2023年7月4日消息：这次峰会完成了接纳伊朗为成员国的程序。 {iran}",
    )
    members += _rows(
        (("Republic of Belarus", "2024-07-04"),),
        lambda name, day: f"秘书处2024年7月4日消息：这次会议完成了白俄罗斯的加入程序，成员国增至十个。 {belarus}",
    )
    return _linked_org(
        "sco", "上海合作组织", "Shanghai Cooperation Organisation",
        "2001-06-15", "2001-06-15",
        "介绍页写组织史从2001年6月15日六国决定成立开始。宪章2002年6月7日签署，2003年9月19日生效。印度、巴基斯坦、伊朗、白俄罗斯按秘书处宣言和峰会消息的日子写入。宪章第21条写加入国在交存后第三十日生效，交存日这一批没有核到。",
        "写入10行。观察员和对话伙伴不写入。",
        [
            {"label": "上海合作组织介绍页", "url": about},
            {"label": "2017年6月9日阿斯塔纳宣言", "url": astana},
            {"label": "2023年7月4日元首理事会会议", "url": iran},
            {"label": "2024年7月4日元首理事会会议", "url": belarus},
        ],
        members,
    )


def eu_org() -> dict:
    rome = "https://european-union.europa.eu/principles-countries-history/principles-and-values/founding-agreements_en"
    hist = "https://enlargement.ec.europa.eu/enlargement-policy/history-enlargement-6-27-members_en"
    d1973 = "https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX%3A31973D0101%2801%29"
    gr = "https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX%3A11979H%2FTXT"
    es = "https://eur-lex.europa.eu/eli/treaty/acc_1985/sign/eng"
    d1995 = "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A31995D0001"
    n2004 = "https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX%3A52004XG0430%2802%29"
    n2007 = "https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX%3A52006XG1229%2801%29"
    hr = "https://eur-lex.europa.eu/eli/treaty/acc_2012/sign/eng"
    leave = "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=LEGISSUM%3Aenlargement"
    founders = ("Belgium", "France", "Germany", "Italy", "Luxembourg", "Netherlands")
    members = _rows(tuple((n, "1958-01-01") for n in founders), lambda name, day: (
        f"欧盟创始条约页写罗马条约1957年3月25日签署，1958年1月1日生效。委员会扩员史页写这一天的创始会员包括 {name}。 {rome} {hist}"
    ))
    waves = (
        (("Denmark", "Ireland", "United Kingdom"), "1973-01-01",
         f"委员会扩员史页写丹麦、爱尔兰、英国1973年1月1日加入。理事会1973年1月1日决定写挪威没有按期交存，因此没有成为会员。 {hist} {d1973}"),
        (("Greece",), "1981-01-01",
         f"希腊加入条约第2条写条约在1981年1月1日生效。 {gr}"),
        (("Spain", "Portugal"), "1986-01-01",
         f"西班牙和葡萄牙加入条约第2条第2款写条约在1986年1月1日生效。 {es}"),
        (("Austria", "Finland", "Sweden"), "1995-01-01",
         f"1994年加入条约写在1995年1月1日生效。理事会1995年1月1日决定写挪威没有按期交存，因此没有在这一天成为会员。 {d1995}"),
        (("Czech Republic", "Estonia", "Cyprus", "Latvia", "Lithuania", "Hungary", "Malta", "Poland", "Slovenia", "Slovakia"), "2004-05-01",
         f"官方公报2004年4月30日通知：2003年加入条约在2004年5月1日生效。 {n2004}"),
        (("Bulgaria", "Romania"), "2007-01-01",
         f"官方公报2006年12月29日通知：2005年加入条约在2007年1月1日生效。 {n2007}"),
        (("Croatia",), "2013-07-01",
         f"克罗地亚加入条约第3条第3款写条约在2013年7月1日生效。 {hr}"),
    )
    for names, day, note in waves:
        for name in names:
            members.append({
                "name": name,
                "from": day,
                "track": "dated",
                "hide_before": True,
                "role": "成员国",
                "note": note,
            })
    uk = next(m for m in members if m["name"] == "United Kingdom")
    uk["until"] = "2020-02-01"
    uk["how"] = "withdraw"
    uk["note"] += f" EUR-Lex扩员摘要写英国从2020年2月1日起不再是欧盟成员国。 {leave}"
    return _linked_org(
        "eu", "欧洲共同体／欧洲联盟", "European Communities / European Union",
        "1958-01-01", "1957-03-25",
        "罗马条约1958年1月1日生效，六个创始会员从这一天写入。后来扩员用加入条约生效日或官方公报的生效通知。英国从2020年2月1日起不再是会员。挪威两次都没有加入。",
        "写入28行。挪威不写入。德国统一没有另开一行。",
        [
            {"label": "欧盟创始条约页：罗马条约1958年1月1日生效", "url": rome},
            {"label": "委员会扩员史页", "url": hist},
            {"label": "理事会1973年1月1日决定：挪威未加入", "url": d1973},
            {"label": "希腊加入条约", "url": gr},
            {"label": "西班牙和葡萄牙加入条约", "url": es},
            {"label": "理事会1995年1月1日决定：挪威未加入", "url": d1995},
            {"label": "2004年加入条约生效通知", "url": n2004},
            {"label": "2007年加入条约生效通知", "url": n2007},
            {"label": "克罗地亚加入条约", "url": hr},
            {"label": "EUR-Lex扩员摘要：英国从2020年2月1日起不再是会员", "url": leave},
        ],
        members,
    )


def main():
    dip_path = CUR / "diplomacy.json"
    data = json.loads(dip_path.read_text(encoding="utf-8"))
    by_id = {org["id"]: org for org in data["orgs"]}

    members, stats = build_pca()
    pca_link = link_polities(members, lambda m: True)
    admin = apply_pca_admin(members)
    pca_link["linked"] += admin["linked"]
    pca_link["unlinked"] -= admin["linked"]
    (CUR / "pca_members.json").write_text(
        json.dumps({"members": members}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    pca = by_id["pca"]
    pca["members"] = []
    pca["members_file"] = "pca_members.json"
    pca["incomplete"] = True
    pca["summary"] = (
        "1899年7月29日《和平解决国际争端公约》在海牙签署，第20条起规定设立常设仲裁法院。"
        "保存机关是荷兰政府。公约对已经交存批准书的国家从1900年9月4日起生效。"
        "缔约方按保存机关表的生效日写入。只有签署、生效栏空白的，不写成缔约方。"
        "法院网页和保存机关的生效日不一致时标加入日待考，不择一。"
        "读到的退出栏和终止栏都是空的，不编退出。表上没有暂停栏，标无。"
        "名称用表上的写法，不改成当时的国名。只有这一天能对上唯一行政权时才挂编号。"
    )
    pca["list_note"] = (
        f"这一批写入{stats['members']}行，仍标名单不完整。"
        "奥匈、瑞典和挪威联合的终止栏是空的，后继行出现后标席位待考，不是退出文书。"
        "捷克斯洛伐克的行名写到1993-01-01为止，会籍不自动传给后继。"
        "已签署而生效栏空白、因而不写入的有："
        + "、".join(stats["signed_only"])
        + "。"
        "法院页有、保存机关这两张表没有对上的，不写入："
        + ("、".join(stats["only_page"]) if stats["only_page"] else "无")
        + "。"
        "生效日两说、标了加入日待考的有："
        + ("、".join(stats["conflicts"]) if stats["conflicts"] else "无")
        + "。属地延伸不单列。暂停无记录。"
        f"加入日当天能唯一对上政权编号的有{pca_link['linked']}行，对不上的{pca_link['unlinked']}行不挂。"
    )
    pca["sources"] = [
        {"label": "1899年公约缔约方（荷兰保存机关）", "url": "https://verdragenbank.overheid.nl/en/Treaty/Details/002330_p.html"},
        {"label": "1907年公约缔约方（荷兰保存机关）", "url": "https://verdragenbank.overheid.nl/en/Treaty/Details/003316_p.html"},
        {"label": "常设仲裁法院缔约方页", "url": "https://pca-cpa.org/en/about/introduction/contracting-parties/"},
        {"label": "1899年公约，美国国务院历史文件", "url": "https://history.state.gov/historicaldocuments/frus1902app2/d20"},
    ]

    upu = by_id["upu"]
    merged, ustats = build_upu(upu.get("members") or [])
    upu_link = link_polities(merged, lambda m: "页上现称" in (m.get("name") or ""))
    upu["members"] = merged
    upu["incomplete"] = True
    upu["summary"] = (
        "1874年10月9日在伯尔尼签署《邮政总联盟条约》，1875年7月1日生效。"
        "1878年6月1日的公约取代1874年文本，名称改为万国邮政联盟。组织没有另起一个。"
        "1875年7月1日及以前的法律地位页用的是现在的国名，不另开一行，1874年的缔约方仍写签署方、后来的会籍未核。"
        "比这晚的 member since 另列，名称仍是页上的现称，不改写成当时政权，不配政权编号。"
        "这些页没有写退出、暂停、继承，标无。"
    )
    upu["list_note"] = (
        "1874年条约标题上的缔约方仍在。奥匈帝国不拆。"
        f"另按法律地位页写入{ustats['added']}行，member since 都晚于1875年7月1日。"
        "法国页上写1876年1月1日，与缔约日不同，不另开一行，也不改缔约方原行。"
        "法律地位页没有 member since 的哈萨克斯坦、基里巴斯，改用手册总名单印刷页 XLIII：1992-08-27、1984-08-14。"
        "其余没有写入的："
        + ("、".join(ustats["blank"]) if ustats["blank"] else "无")
        + "。退出、暂停、继承：这些页没有写，标无。名单仍不完整。"
        f"加入日当天能唯一对上政权编号的有{upu_link['linked']}行，对不上的{upu_link['unlinked']}行不挂。"
    )
    sources = list(upu.get("sources") or [])
    extra_src = [
        {"label": "万国邮政联盟会员法律地位页（按国家）", "url": "https://www.upu.int/UPU/media/upu/files/aboutUpu/acts/10-memberCountriesLegalSituation/ssdEn.pdf"},
        {"label": "南苏丹于2011年10月4日成为会员", "url": "https://www.upu.int/en/news/2011/10/south-sudan-becomes-192nd-member-country"},
        {"label": "万国邮政联盟组织法与总规则手册总名单（2017-03-31）", "url": "https://www.upu.int/UPU/media/upu/files/UPU/aboutUpu/acts/manualsInThreeVolumes/actInThreeVolumesConstitutionAndGeneralRegulationsEn.pdf"},
    ]
    have = {s["url"] for s in sources}
    for src in extra_src:
        if src["url"] not in have:
            sources.append(src)
    upu["sources"] = sources

    itu = by_id["itu"]
    extra_itu = [
        {
            "name": "南苏丹",
            "from": "2011-10-03",
            "track": "dated",
            "hide_before": True,
            "role": "成员国",
            "note": "国际电信联盟全权代表大会页面写：最近加入的会员是南苏丹，2011年10月3日加入。没有另写退出或暂停。",
        },
        {
            "name": "Kyrgyz Republic",
            "from": "1994-01-20",
            "track": "dated",
            "hide_before": True,
            "role": "成员国",
            "note": "1994年活动报告第2.1节（报告第1页）：吉尔吉斯共和国于1994年1月20日交存《内罗毕公约》加入书后成为会员。退出、暂停无记录。",
        },
        {
            "name": "Republic of Tajikistan",
            "from": "1994-04-28",
            "track": "dated",
            "hide_before": True,
            "role": "成员国",
            "note": "1994年活动报告第2.1节（报告第1页）：塔吉克斯坦共和国于1994年4月28日交存《内罗毕公约》加入书后成为会员。退出、暂停无记录。",
        },
        {"name": "Azerbaijani Republic", "from": "1992-04-10", "track": "dated", "hide_before": True, "role": "成员国", "note": "1992年活动报告第2.1节（报告第1页）：阿塞拜疆共和国1992年4月10日交存《内罗毕公约》加入书后成为会员。"},
        {"name": "Republic of Estonia", "from": "1992-04-22", "track": "dated", "hide_before": True, "role": "成员国", "note": "1992年活动报告第2.1节（报告第1页）：爱沙尼亚共和国1992年4月22日成为会员。会员名册脚注另写1922年5月19日入会，并从1940年到这一天不能行使会籍，1940年没有写到日。1948年活动报告第13页脚注写：爱沙尼亚苏维埃社会主义共和国称自1947年1月1日恢复会籍（通知第527号）。两说不择一，不把1947-01-01写成恢复日，也不编1940年的停止日。"},
        {"name": "Republic of Croatia", "from": "1992-06-03", "track": "dated", "hide_before": True, "role": "成员国", "note": "1992年活动报告第2.1节（报告第1页）：克罗地亚共和国1992年6月3日成为会员。"},
        {"name": "Republic of Slovenia", "from": "1992-06-16", "track": "dated", "hide_before": True, "role": "成员国", "note": "1992年活动报告第2.1节（报告第1页）：斯洛文尼亚共和国1992年6月16日成为会员。"},
        {"name": "Republic of Armenia", "from": "1992-06-30", "track": "dated", "hide_before": True, "role": "成员国", "note": "1992年活动报告第2.1节（报告第1页）：亚美尼亚共和国1992年6月30日成为会员。"},
        {"name": "Republic of Uzbekistan", "from": "1992-07-10", "track": "dated", "hide_before": True, "role": "成员国", "note": "1992年活动报告第2.1节（报告第1页）：乌兹别克斯坦共和国1992年7月10日成为会员。"},
        {"name": "Republic of Moldova", "from": "1992-10-20", "track": "dated", "hide_before": True, "role": "成员国", "note": "1992年活动报告第2.1节（报告第1页）：摩尔多瓦共和国1992年10月20日成为会员。"},
        {"name": "Republic of Bosnia and Herzegovina", "from": "1992-10-20", "track": "dated", "hide_before": True, "role": "成员国", "note": "1992年活动报告第2.1节（报告第1页）：波斯尼亚和黑塞哥维那共和国1992年10月20日成为会员。"},
        {"name": "Republic of Georgia", "from": "1993-01-07", "track": "dated", "hide_before": True, "role": "成员国", "note": "1993年活动报告第2.1节（报告第1页）：格鲁吉亚共和国1993年1月7日成为会员。"},
        {"name": "Republic of Kazakhstan", "from": "1993-02-23", "track": "dated", "hide_before": True, "role": "成员国", "note": "1993年活动报告第2.1节（报告第1页）：哈萨克斯坦共和国1993年2月23日成为会员。"},
        {"name": "The Former Yugoslav Republic of Macedonia", "from": "1993-05-04", "track": "dated", "hide_before": True, "role": "成员国", "note": "1993年活动报告第2.1节（报告第1页）：前南斯拉夫的马其顿共和国1993年5月4日成为会员。报告用的是当时的名称。"},
        {"name": "Turkmenistan", "from": "1993-05-07", "track": "dated", "hide_before": True, "role": "成员国", "note": "1993年活动报告第2.1节（报告第1页）：土库曼斯坦1993年5月7日成为会员。"},
        {"name": "Republic of the Gambia", "from": "1974-05-27", "track": "dated", "hide_before": True, "role": "成员国", "note": "1980年活动报告第2节（报告第3页）：冈比亚共和国交存1965年蒙特勒公约加入书后，于1974年5月27日成为会员。1983年活动报告第1页复述同一天。"},
        {"name": "Commonwealth of the Bahamas", "from": "1974-08-19", "track": "dated", "hide_before": True, "role": "成员国", "note": "1980年活动报告第2节（报告第3页）：巴哈马联邦1974年8月19日成为会员。1983年活动报告第1页复述同一天。"},
        {"name": "State of Bahrain", "from": "1975-01-01", "track": "dated", "hide_before": True, "role": "成员国", "note": "1980年活动报告第2节（报告第3页）与1983年活动报告第1页都写：巴林国交存1973年马拉加-托雷莫利诺斯公约加入书后，于1975年1月1日成为会员。这是报告写明的日子，不是把年份补成1月1日。"},
        {"name": "Democratic People's Republic of Korea", "from": "1975-09-24", "track": "dated", "hide_before": True, "role": "成员国", "note": "1980年活动报告第2节（报告第3页）：朝鲜民主主义人民共和国1975年9月24日成为会员。1983年活动报告第1页复述同一天。"},
        {"name": "Papua New Guinea", "from": "1975-10-31", "track": "dated", "hide_before": True, "role": "成员国", "note": "1980年活动报告第2节（报告第3页）：巴布亚新几内亚1975年10月31日成为会员。1983年活动报告第1页复述同一天。"},
        {"name": "People's Republic of Mozambique", "from": "1975-11-04", "track": "dated", "hide_before": True, "role": "成员国", "note": "1983年活动报告第1页写1975年11月4日。1980年报告第3页同一行的日期被扫描粘成4.1 t. 75，与4.11.75相符，采用1983年这一页。"},
        {"name": "Federal and Islamic Republic of the Comoros", "from": "1976-01-05", "track": "dated", "hide_before": True, "role": "成员国", "note": "1980年活动报告第3页写 Federal and Islamic Republic of the Comoros，1976年1月5日成为会员。1983年报告第1页同一天写成 Islamic Federal Republic of the Comoros。日期相同，名称用1980年这一页。"},
        {"name": "Republic of Guinea-Bissau", "from": "1976-01-15", "track": "dated", "hide_before": True, "role": "成员国", "note": "1980年活动报告第2节（报告第3页）：几内亚比绍共和国1976年1月15日成为会员。1983年活动报告第1页复述同一天。"},
        {"name": "Republic of Suriname", "from": "1976-07-15", "track": "dated", "hide_before": True, "role": "成员国", "note": "1980年活动报告第2节（报告第3页）：苏里南共和国1976年7月15日成为会员。1983年活动报告第1页复述同一天。"},
        {"name": "Democratic Republic of Sao Tome and Principe", "from": "1976-09-01", "track": "dated", "hide_before": True, "role": "成员国", "note": "1980年活动报告第3页与1983年活动报告第1页都写：圣多美和普林西比民主共和国1976年9月1日成为会员。"},
        {"name": "Republic of Cape Verde", "from": "1976-09-10", "track": "dated", "hide_before": True, "role": "成员国", "note": "1980年活动报告第2节（报告第3页）：佛得角共和国1976年9月10日成为会员。1983年活动报告第1页复述同一天。"},
        {"name": "People's Republic of Angola", "from": "1976-10-13", "track": "dated", "hide_before": True, "role": "成员国", "note": "1980年活动报告第2节（报告第3页）：安哥拉人民共和国1976年10月13日成为会员。1983年活动报告第1页复述同一天。"},
        {"name": "Republic of San Marino", "from": "1977-03-25", "track": "dated", "hide_before": True, "role": "成员国", "note": "1980年活动报告第2节（报告第3页）：圣马力诺共和国1977年3月25日成为会员。1983年活动报告第1页复述同一天。"},
        {"name": "Republic of Djibouti", "from": "1977-11-22", "track": "dated", "hide_before": True, "role": "成员国", "note": "1980年活动报告第2节（报告第3页）：吉布提共和国1977年11月22日成为会员。1983年活动报告第1页复述同一天。"},
        {"name": "Republic of Zimbabwe", "from": "1981-02-10", "track": "dated", "hide_before": True, "role": "成员国", "note": "1983年活动报告第1页：津巴布韦共和国交存1973年公约加入书后，于1981年2月10日成为会员。"},
        {"name": "Grenada", "from": "1981-11-17", "track": "dated", "hide_before": True, "role": "成员国", "note": "1983年活动报告第1页：格林纳达1981年11月17日成为会员。"},
        {"name": "Belize", "from": "1981-12-16", "track": "dated", "hide_before": True, "role": "成员国", "note": "1983年活动报告第1页：伯利兹1981年12月16日成为会员。"},
        {"name": "Saint Vincent and the Grenadines", "from": "1983-03-25", "track": "dated", "hide_before": True, "role": "成员国", "note": "1983年活动报告第1页：圣文森特和格林纳丁斯1983年3月25日成为会员。"},
        {"name": "Namibia, represented by the United Nations Council for Namibia", "from": "1984-01-25", "track": "dated", "hide_before": True, "role": "成员国", "note": "1984年活动报告第2.1节（报告第1页）：纳米比亚由联合国纳米比亚理事会代表，1984年1月25日成为会员。同报告第8.2.18节写，从这一天起免缴会费，直到独立。没有写独立后席位哪一天移交。会员名册 Member Since 仍是1984-01-25。转交日待考。不改名，不挂后来的共和国。"},
        {"name": "Brunei Darussalam", "from": "1984-11-19", "track": "dated", "hide_before": True, "role": "成员国", "note": "1984年活动报告第2.1节（报告第1页）：文莱达鲁萨兰国1984年11月19日成为会员。"},
        {"name": "Republic of Kiribati", "from": "1986-11-03", "track": "dated", "hide_before": True, "role": "成员国", "note": "1986年活动报告第2.1节（报告第1页）：基里巴斯共和国1986年11月3日交存《内罗毕公约》加入书，当天成为会员。1984年报告只写申请还在征询，不是加入日。"},
        {"name": "Antigua and Barbuda", "from": "1987-02-04", "track": "dated", "hide_before": True, "role": "成员国", "note": "1987年活动报告第2.1节（报告第1页）：安提瓜和巴布达1987年2月4日成为会员。"},
        {"name": "Solomon Islands", "from": "1987-07-27", "track": "dated", "hide_before": True, "role": "成员国", "note": "1987年活动报告第2.1节（报告第1页）：所罗门群岛1987年7月27日成为会员。"},
        {"name": "Republic of Vanuatu", "from": "1988-03-30", "track": "dated", "hide_before": True, "role": "成员国", "note": "1988年活动报告第2.1节（报告第1页）：瓦努阿图共和国1988年3月30日成为会员。"},
        {"name": "Kingdom of Bhutan", "from": "1988-09-15", "track": "dated", "hide_before": True, "role": "成员国", "note": "1988年活动报告第2.1节（报告第1页）：不丹王国1988年9月15日成为会员。"},
        {"name": "Independent State of Western Samoa", "from": "1988-10-07", "track": "dated", "hide_before": True, "role": "成员国", "note": "1988年活动报告第2.1节（报告第1页）：西萨摩亚独立国1988年10月7日成为会员。不改成后来的萨摩亚。"},
        {"name": "Republic of Lithuania", "from": "1991-10-12", "track": "dated", "hide_before": True, "role": "成员国", "note": "1991年活动报告第2.1节（报告第1页）：立陶宛共和国1991年10月12日交存《内罗毕公约》加入书后成为会员。会员名册脚注另写1923年7月1日入会，并从1940年到这一天不能行使会籍，1940年没有写到日。1948年活动报告第13页脚注写：立陶宛苏维埃社会主义共和国称自1947年1月1日恢复会籍（通知第527号）。两说不择一，不把1947-01-01写成恢复日，也不编1940年的停止日。"},
        {"name": "Republic of Latvia", "from": "1991-11-11", "track": "dated", "hide_before": True, "role": "成员国", "note": "1991年活动报告第2.1节（报告第1页）：拉脱维亚共和国1991年11月11日成为会员。会员名册脚注另写1921年12月11日入会，并从1940年到这一天不能行使会籍，1940年没有写到日。1948年活动报告第13页脚注写：拉脱维亚苏维埃社会主义共和国称自1947年1月1日恢复会籍（通知第527号）。两说不择一，不把1947-01-01写成恢复日，也不编1940年的停止日。"},
        {"name": "Russian Federation", "from": "1991-12-24", "track": "dated", "hide_before": True, "role": "成员国", "note": "1991年活动报告第2.2节（报告第1页）：1991年12月24日，前苏维埃社会主义共和国联盟作为会员的权利和义务由俄罗斯联邦承接。这不是新加入。1865年俄罗斯帝国签署方一行不因此结束。报告没有写苏联自己的加入日，不另开苏联一行。"},
        {"name": "Czech Republic", "from": "1993-01-01", "track": "dated", "hide_before": True, "role": "成员国", "note": "1993年活动报告第2.1节（报告第1页）：捷克共和国1993年1月1日成为会员。会员名册脚注只说捷克斯洛伐克1920年加入，没有写到日，不另开一行。1993年6月21日秘书长在理事会开幕式说，捷克和斯洛伐克联邦解体后这届理事会只到了42个代表团，不是43个。没有写会籍终止日，不编结束日。"},
        {"name": "Slovak Republic", "from": "1993-02-23", "track": "dated", "hide_before": True, "role": "成员国", "note": "1993年活动报告第2.1节（报告第1页）：斯洛伐克共和国1993年2月23日成为会员。"},
        {"name": "Federated States of Micronesia", "from": "1993-03-18", "track": "dated", "hide_before": True, "role": "成员国", "note": "1993年活动报告第2.1节（报告第1页）：密克罗尼西亚联邦1993年3月18日成为会员。"},
        {"name": "Eritrea", "from": "1993-08-06", "track": "dated", "hide_before": True, "role": "成员国", "note": "1993年活动报告第2.1节（报告第1页）：厄立特里亚1993年8月6日成为会员。"},
        {"name": "Principality of Andorra", "from": "1993-11-12", "track": "dated", "hide_before": True, "role": "成员国", "note": "1993年活动报告第2.1节（报告第1页）：安道尔公国1993年11月12日成为会员。"},
        {"name": "Republic of the Marshall Islands", "from": "1996-02-22", "track": "dated", "hide_before": True, "role": "成员国", "note": "1996年活动报告第2.1节（报告第1页）：马绍尔群岛共和国1996年2月22日交存日内瓦宪法和公约后成为会员。"},
        {"name": "Tuvalu", "from": "1996-08-15", "track": "dated", "hide_before": True, "role": "成员国", "note": "1996年活动报告第2.1节（报告第1页）：图瓦卢1996年8月15日成为会员。"},
        {"name": "Commonwealth of Dominica", "from": "1996-10-28", "track": "dated", "hide_before": True, "role": "成员国", "note": "1996年活动报告第2.1节（报告第1页）：多米尼克国1996年10月28日成为会员。"},
        {"name": "Saint Lucia", "from": "1997-09-04", "track": "dated", "hide_before": True, "role": "成员国", "note": "1997年活动报告第2.1节（报告第1页）：圣卢西亚1997年9月4日交存日内瓦宪法和公约后成为会员国。"},
    ]
    by_key = {(m.get("name"), m.get("from")): m for m in itu.get("members") or []}
    for row in extra_itu:
        key = (row["name"], row["from"])
        if key not in by_key:
            itu.setdefault("members", []).append(row)
            by_key[key] = row
        else:
            by_key[key]["note"] = row["note"]
            by_key[key]["hide_before"] = True
            by_key[key]["track"] = "dated"
    itu_dir = add_itu_directory(itu.setdefault("members", []))
    itu["incomplete"] = True
    itu_link = link_polities(
        itu.get("members") or [],
        lambda m: m.get("track") == "dated",
    )
    for member in itu.get("members") or []:
        # 1991-12-24 报告写的是俄罗斯联邦承接苏联。政权链这一天仍是苏联，挂过去会把两个名称写成同一个。
        if member.get("name") == "Russian Federation" and member.get("qid") == "Q15180":
            member.pop("qid", None)
            member.pop("match", None)
            note = member.get("note") or ""
            if "编号：" in note:
                note = note.split("编号：", 1)[0]
            member["note"] = note + "加入日当天政权链仍写成苏联，和报告里的俄罗斯联邦不是同一个名称，不挂编号。"
            itu_link["linked"] -= 1
            itu_link["unlinked"] += 1
    itu["list_note"] = (
        "名单不完整。20个签署方仍是签署方，后来的会籍未核，编号是1865年5月17日当时的政权。"
        "1973年马拉加-托雷莫利诺斯公约附件一的140国，活动报告只按组点名，没有逐国加入日，不写入。"
        "有日子的后来会员来自活动报告里「成为会员」那一段，不用附件里扫坏的表。"
        "1980年报告第3页和1983年报告第1页写了1974至1983年交存加入书的日子。"
        "1984、1986、1987、1988、1991至1994、1996、1997年报告第1页写了当年的新会员。"
        "1991年报告第2.2节写俄罗斯联邦在1991年12月24日承接苏联的权利义务，不是新加入。乌克兰、白俄罗斯这两年的成为会员段落里没有，不编。"
        "1985、1989、1995、1998年报告写没有新入会。2000年、2001年报告第1页会员数仍是189，没有新会员。"
        "1973年活动报告写民主德国1973-04-03、也门民主人民共和国1968-08-15成为会员。"
        "1990年报告第1页只说年内也门两国合并、民主德国加入联邦德国，会员从166减到164，没有写到日。"
        "停止日待考，不把这两行画成现在还在，所以不入库。"
        "纳米比亚席位转交日待考。"
        "1999年活动报告第1页只说塞舌尔成为新会员，没有写到日。会员名册 Member Since 写1999-09-17，用这一天。日内瓦宪法交存日是1999-09-16，不写成另一个会籍日。"
        f"会员名册另补了{len(itu_dir['added'])}个活动报告没有逐条写日的会员，名称是名册现称。"
        "名册把奥地利、比利时、丹麦、法国、德国、希腊、匈牙利、意大利、荷兰、挪威、葡萄牙、俄罗斯联邦、西班牙、瑞典、瑞士、土耳其写成1866-01-01，这不是1865年5月17日的签署日，不另开。"
        "爱沙尼亚、拉脱维亚、立陶宛的名册脚注有更早的入会日，又写从1940年起不能行使会籍，1940年没有写到日，不另开早先那一行。"
        "1993年报告新列9国、年末182个会员，没有写捷克斯洛伐克会籍何时结束，不编结束日。"
        "纳米比亚1984年这一行是联合国纳米比亚理事会代表的席位，不挂后来的共和国。"
        "退出、暂停仍无逐条日期。1932年改名生效日没有写到日。"
        f"有加入日的行里挂上编号{itu_link['linked']}行，对不上的不挂。"
    )
    itu["summary"] = (
        "1865年5月17日，20个国家在巴黎签署国际电报公约，成立万国电报联盟。"
        "1932年马德里会议另订国际电信公约。改名生效日没有写到日，名称仍用万国电报联盟。"
        "活动报告写明日子的后来会员已经按日写入，包括1991年12月24日俄罗斯联邦承接苏联会籍。"
        "附件一的140国、1990年的也门和德国、1999年的塞舌尔没有写到日，不编。退出和暂停无逐条记录。"
    )
    itu_sources = list(itu.get("sources") or [])
    for label, url in (
        ("国际电信联盟：南苏丹2011年10月3日加入", "https://www.itu.int/web/pp-18/en/article/itus-evolving-membership"),
        ("1994年活动报告：吉尔吉斯和塔吉克斯坦的加入日", "https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/2.145.62.en.100.pdf"),
        ("1992年活动报告：新会员", "https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/2.143.62.en.100.pdf"),
        ("1993年活动报告：新会员", "https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/2.144.62.en.100.pdf"),
        ("1980年活动报告：1974至1977年的加入日", "https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/2.131.62.en.100.pdf"),
        ("1983年活动报告：1974至1983年的加入日", "https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/2.134.62.en.100.pdf"),
        ("1984年活动报告：纳米比亚与文莱", "https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/2.135.62.en.100.pdf"),
        ("1986年活动报告：基里巴斯", "https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/2.137.62.en.100.pdf"),
        ("1987年活动报告：安提瓜和巴布达、所罗门群岛", "https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/2.138.62.en.100.pdf"),
        ("1988年活动报告：瓦努阿图、不丹、西萨摩亚", "https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/2.139.62.en.100.pdf"),
        ("1991年活动报告：立陶宛、拉脱维亚与俄罗斯联邦承接", "https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/2.142.62.en.100.pdf"),
        ("1996年活动报告：马绍尔群岛、图瓦卢、多米尼克", "https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/2.147.62.en.100.pdf"),
        ("1997年活动报告：圣卢西亚", "https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/2.148.62.en.100.pdf"),
        ("1948年活动报告：波罗的海三国苏维埃共和国称1947年1月1日恢复会籍", "https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/2.99.62.en.100.pdf"),
        ("1993年6月21日秘书长开幕式讲话", "https://www.itu.int/itudoc/osg/ptspeech/chron/1993/c93op.txt"),
        ("1973年活动报告：民主德国与也门民主人民共和国的加入日", "https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/2.124.62.en.100.pdf"),
        ("国际电信联盟会员名册 Member Since", "https://www.itu.int/hub/membership/our-members/directory/?myitu-members-states=true&request=countries"),
    ):
        if url not in {s["url"] for s in itu_sources}:
            itu_sources.append({"label": label, "url": url})
    itu["sources"] = itu_sources

    early_stats = {}
    for org, after in early_orgs():
        linked = link_polities(org["members"], lambda m: True)
        org["list_note"] += f"加入日或签署日当天能唯一对上政权编号的有{linked['linked']}行，对不上的{linked['unlinked']}行不挂。"
        _upsert(data, org, after)
        early_stats[org["id"]] = linked

    concert = by_id["concert"]
    concert["list_note"] = (
        "名单不完整。下面只列同盟条款里的四个主导国，以及1818年加入会商的法国。"
        "维也纳会议还有许多别的与会国，没有写成会员。"
        "加入只多了法国这一条。退出、暂停、继承：无记录。"
        "不把1822年维罗纳会议之后英国不再参加对别国内部的干涉写成退出。"
    )

    _upsert(data, nato_org(), "un")
    _upsert(data, who_org(), "nato")
    _upsert(data, wto_org(), "who")
    _upsert(data, au_org(), "wto")
    _upsert(data, asean_org(), "au")
    _upsert(data, warsaw_org(), "asean")
    _upsert(data, oas_org(), "warsaw")
    _upsert(data, arab_org(), "oas")
    _upsert(data, oecd_org(), "arab")
    _upsert(data, coe_org(), "oecd")
    _upsert(data, seato_org(), "coe")
    _upsert(data, cento_org(), "seato")
    _upsert(data, eu_org(), "cento")
    _upsert(data, sco_org(), "eu")

    dip_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("pca", stats["members"], "conflicts", stats["conflicts"])
    print("only_page", stats["only_page"])
    print("only_dep", stats["only_dep"])
    print("signed_only", stats["signed_only"])
    print("upu added", ustats, "link", upu_link)
    print("pca link", pca_link, "itu link", itu_link)
    print("early", early_stats)


if __name__ == "__main__":
    main()

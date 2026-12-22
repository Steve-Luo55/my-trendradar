"""Immutable, credential-free projections of the recorded AI selection of each run."""

import argparse
import gzip
import hashlib
import json
import re
import sqlite3
import tempfile
import zipfile
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

CN = ZoneInfo("Asia/Shanghai")
CATEGORIES = ("AI 与计算", "经济金融", "前沿科技", "产业政策")
PRIMARY = {"fed", "fed-speech", "bea", "sec", "ecb", "bis", "nbs", "nasa", "cisa",
           "openai", "deepmind", "github-blog", "huggingface"}


def topic(tag):
    if re.search("经济|宏观|金融|市场|债|货币|利率|美联储|央行|财政|监管与资本|财务|财报|并购|股票|大宗|汇市|外汇|数字资产|银行|通胀|资本|贸易", tag):
        return CATEGORIES[1]
    if re.search("芯片|半导体|算力|软件|云|编程|模型|智能体|安全|隐私|开源|AI|工具|开发|数据中心", tag, re.I):
        return CATEGORIES[0]
    if re.search("科研|科学|量子|生命|脑机|航天|太空|机器人|智能汽车|自动驾驶|出行|能源|电池|汽车|生物|前沿", tag):
        return CATEGORIES[2]
    return CATEGORIES[3]


def safe_url(url):
    try:
        p = urlsplit(url)
        return url if p.scheme in ("https", "http") and p.hostname and not p.username and not p.password else ""
    except (ValueError, TypeError):
        return ""


def pack(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def stable_id(sid, url, title):
    return hashlib.sha256(pack([sid, url or title])).hexdigest()[:24]


def table_rows(path, sql, params=()):
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    try:
        db.execute("PRAGMA trusted_schema=OFF")
        return db.execute(sql, params).fetchall()
    finally:
        db.close()


def project(directory, attempt=1, min_score=.6):
    manifest = json.loads((directory / "collection.json").read_text())
    return project_manifest(directory, manifest, attempt, min_score)


def project_manifest(directory, manifest, attempt=1, min_score=.6):
    run = str(manifest["run_id"])
    if not re.fullmatch(r"\d{1,20}", run) or not 1 <= int(attempt) <= 999:
        raise ValueError("Invalid run identity")
    stamp = datetime.fromisoformat(manifest["generated_at_utc"]).astimezone(CN)
    sources, raw, titles = [], {}, {}
    for source in manifest["sources"]:
        if source["status"] == "disabled":
            continue
        sid = source["id"]
        sources.append(dict(id=sid, name=source["name"], status=source["status"],
                            count=len(source["items"]), fresh=source["fresh_count"]))
        for entry in source["items"]:
            title, url = entry["title"], safe_url(entry["url"])
            uid = stable_id(sid, url, title)
            raw[uid] = dict(key=uid, sid=sid, src=source["name"], title=" ".join(title.split()),
                            url=url, rank=entry.get("rank"), published=entry.get("published_at") or "",
                            fresh=bool(entry["fresh"]), tag="", score=None, checked=False)
            titles[sid, title, url] = uid
    news = sorted((directory / "news").glob("*.db"))
    rss = sorted((directory / "rss").glob("*.db"))
    if news:
        scores = {(kind, key): (tag, score) for kind, key, tag, score in table_rows(news[-1], """
            SELECT r.source_type,r.news_item_id,t.tag,r.relevance_score
            FROM ai_filter_results r JOIN ai_filter_tags t ON t.id=r.tag_id
            WHERE r.status='active' AND t.status='active'""")}
        checked = set(table_rows(news[-1], "SELECT source_type,news_item_id FROM ai_filter_analyzed_news"))
        for kind, files, sql in [
            ("hotlist", news, "SELECT id,platform_id,title,url FROM news_items"),
            ("rss", rss, "SELECT id,feed_id,title,url FROM rss_items"),
        ]:
            if not files:
                continue
            for key, sid, title, url in table_rows(files[-1], sql):
                uid = titles.get((sid, title, safe_url(url or "")))
                if not uid:
                    continue
                item = raw[uid]
                item["checked"] = (kind, key) in checked
                if (kind, key) in scores:
                    tag, score = scores[kind, key]
                    item.update(tag=tag, score=round(float(score), 4))
    for item in raw.values():
        item["selected"] = bool(item["fresh"] and item["tag"] and item["score"] >= min_score)
    if not raw:
        raise ValueError("No collected data; keep the last working site")
    return dict(schema=1, run=run, attempt=int(attempt), at=stamp.isoformat(timespec="seconds"),
                sources=sources, items=list(raw.values()), threshold=min_score)


def store(root, obj):
    stamp = datetime.fromisoformat(obj["at"]).astimezone(CN)
    name = f"{stamp:%Y-%m-%dT%H%M%S}-{obj['run']}-{obj['attempt']}.json.gz"
    dst = root / "runs" / stamp.strftime("%Y-%m") / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    data = pack(obj)
    if dst.exists():
        if gzip.decompress(dst.read_bytes()) != data:
            raise ValueError("Refusing to overwrite a previous collection")
    else:
        dst.write_bytes(gzip.compress(data, compresslevel=6, mtime=0))
    return dst


def backfill(folder, root):
    totals = Counter()
    for path in sorted(folder.glob("collection-*-*.zip")):
        with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(path) as z:
            dest = Path(td)
            for name in z.namelist():
                if re.fullmatch(r"collection\.json|(?:news|rss)/\d{4}-\d{2}-\d{2}\.db", name):
                    (dest / name).parent.mkdir(exist_ok=True)
                    (dest / name).write_bytes(z.read(name))
            obj = project(dest, path.stem.split("-")[-1])
            if path.stem != f"collection-{obj['run']}-{obj['attempt']}":
                raise ValueError("Manifest mismatch")
            store(root, obj)
            totals.update(runs=1, raw=len(obj["items"]), selected=sum(i["selected"] for i in obj["items"]))
    print("Backfill", dict(totals))


def read_runs(root, since=None):
    ids = set()
    for path in sorted((root / "runs").glob("*/*.json.gz")):
        if since and path.name[:10] < since.date().isoformat():
            continue
        row = json.loads(gzip.decompress(path.read_bytes()))
        if row["schema"] != 1:
            raise ValueError("Unsupported history schema")
        key = row["run"], row["attempt"]
        if key in ids:
            continue
        ids.add(key)
        if not since or datetime.fromisoformat(row["at"]) >= since:
            yield row


def summarize(runs, previous=()):
    """Use source + original URL, never merge different reports by fuzzy titles."""
    records, entries, seen = [], {}, {x["key"] for r in previous for x in r["items"] if x["selected"]}
    last_raw = {v["key"] for v in runs[-1]["items"]} if runs else set()
    for n, row in enumerate(runs):
        time = datetime.fromisoformat(row["at"]).astimezone(CN)
        chosen = [i for i in row["items"] if i["selected"]]
        records.append(dict(id=row["run"], attempt=row["attempt"], date=time.strftime("%m/%d"),
                            time=time.strftime("%H:%M"), at=row["at"], n=len(chosen),
                            raw=len(row["items"]), first=sum(x["key"] not in entries for x in chosen),
                            sources=sum(s["status"] == "success" for s in row["sources"]),
                            configured=len(row["sources"])))
        for item in chosen:
            k = item["key"]
            obj = entries.setdefault(k, dict(key=k, id=len(entries), src=item["src"], sid=item["sid"],
                times=[], ranks=[], tags=[], titleChanges=[], url=item["url"], published=item["published"],
                primary=item["sid"] in PRIMARY, lastRaw=k in last_raw, previous=k in seen))
            obj["times"].append(n)
            obj["ranks"].append(item["rank"])
            obj.update(title=item["title"], score=item["score"], group=topic(item["tag"]), last=n == len(runs)-1)
            for field, value in (("tags", item["tag"]), ("titleChanges", item["title"])):
                if value not in obj[field]:
                    obj[field].append(value)
    items = list(entries.values())
    stats = dict(unique=len(items), last=sum(i["last"] for i in items),
                 absent=sum(not i["lastRaw"] for i in items), hits=sum(r["n"] for r in records),
                 raw=sum(r["raw"] for r in records), previous=sum(i["previous"] for i in items))
    return dict(runs=records, items=items, stats=stats, stories=[])


def window(runs, end):
    start = end - timedelta(days=1)
    latest = [r for r in runs if start <= datetime.fromisoformat(r["at"]) < end]
    prior = [r for r in runs if start - timedelta(days=1) <= datetime.fromisoformat(r["at"]) < start]
    data = summarize(latest, prior)
    data.update(start=start.isoformat(), end=end.isoformat(), hasPrior=bool(prior))
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Import verified TrendRadar collection artifacts")
    parser.add_argument("snapshots", type=Path)
    parser.add_argument("history", type=Path)
    args = parser.parse_args()
    backfill(args.snapshots, args.history)

"""Build the rolling reader, daily replays, search index and immutable mail editions."""
import gzip
import json
import os
import shutil
from datetime import datetime, timedelta
from html import escape
from pathlib import Path

from scripts.brief_intelligence import curate
from scripts.radar_history import CN, pack, project, read_runs, store, summarize, window

PUBLIC = "https://steve-luo55.github.io/my-trendradar/brief/"
ASSETS = Path(__file__).parent / "brief"


def mail_due(at, event, requested, exists):
    # The first successful scheduled build from noon onward also catches missed noon triggers.
    return not exists and at.hour >= 12 and (
        event == "schedule" or (event == "workflow_dispatch" and requested)
    )


def save_edition(root, key, data):
    path = root / "editions" / (key + ".json.gz")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(gzip.compress(pack(dict(data, kind="mail")), mtime=0))


def search_rows(rows):
    items = summarize(rows)["items"]
    def display(n):
        return rows[n]["at"][:16].replace("T", " ")
    for x in sorted(items, key=lambda i: -i["times"][-1]):
        yield dict(key=x["key"], title=x["title"], url=x["url"], src=x["src"], tags=x["tags"],
                   group=x["group"], count=len(x["times"]), first=display(x["times"][0]),
                   last=display(x["times"][-1]))


def render_site(root, dest, rows, live):
    dest.mkdir(exist_ok=True, parents=True)
    for asset in ("reader.js", "reader.css"):
        shutil.copyfile(ASSETS / asset, dest / asset)
    template = (ASSETS / "reader.html").read_text()
    end = datetime.fromisoformat(live["end"])
    noon = end.replace(hour=12, minute=0, second=0, microsecond=0)
    if noon > end:
        noon -= timedelta(days=1)
    cutoff = end - timedelta(days=90)
    recent = [r for r in rows if datetime.fromisoformat(r["at"]) >= cutoff]
    (dest / "archive.json").write_bytes(pack(list(search_rows(recent))))
    pages = {"index.html": live}
    for number in range(90):
        stop = noon - timedelta(days=number)
        key = stop.date().isoformat()
        path = root / "editions" / (key + ".json.gz")
        if path.exists():
            report = json.loads(gzip.decompress(path.read_bytes()))
        else:
            report = window(rows, stop)
            if not report["runs"]:
                continue
            report.update(kind="replay")
            curate(report, None)
        pages[key + ".html"] = report
    for filename, data in pages.items():
        options = []
        for name, d in pages.items():
            caption = ("最新 · 滚动 24 小时" if d["kind"] == "live" else
                       name[:10] + (" · 午报存档" if d["kind"] == "mail" else " · 回放"))
            selected = " selected" if name == filename else ""
            options.append(f'<option value="{name}"{selected}>{escape(caption)} · {len(d["runs"])} 轮</option>')
        url = PUBLIC + (filename if filename != "index.html" else "")
        payload = pack(data).decode().replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
        html = template.replace("__URL__", url).replace("__OPTIONS__", "".join(options))
        (dest / filename).write_text(html.replace("__DATA__", payload))
    print(f"[简报] {len(pages)-1} 份历史，{len(recent)} 轮，最新 {live['stats']['unique']} 条")


def build(root, dest, snapshot, config, event="", requested=False, attempt=1):
    obj = project(snapshot, attempt, config["AI_FILTER"]["MIN_SCORE"])
    store(root, obj)
    at = datetime.fromisoformat(obj["at"])
    rows = list(read_runs(root, at - timedelta(days=93)))
    if rows[-1]["run"] != obj["run"] or rows[-1]["attempt"] != attempt:
        raise ValueError("A newer observation exists. Refusing an out-of-order publication.")
    data = window(rows, at + timedelta(seconds=1))
    data["kind"] = "live"
    curate(data, config)
    day = at.date().isoformat()
    exists = (root / "editions" / (day + ".json.gz")).exists()
    target = mail_due(at, event, requested, exists)
    if target and data["stories"]:
        save_edition(root, day, data)
    else:
        if target:
            print("[简报] 没有可引用的条目，保留下一轮补发机会")
        day = ""
    render_site(root, dest, rows, data)
    return day


if __name__ == "__main__":
    from trendradar.core.loader import load_config
    day = build(Path(".radar-history"), Path("pages_dist/brief"), Path("snapshot_dist"), load_config(),
                os.getenv("GITHUB_EVENT_NAME") if os.getenv("GITHUB_REF") == "refs/heads/master" else "",
                os.getenv("REQUEST_MAIL") == "true", int(os.getenv("GITHUB_RUN_ATTEMPT", "1")))
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            out.write(f"mail_day={day}\n")

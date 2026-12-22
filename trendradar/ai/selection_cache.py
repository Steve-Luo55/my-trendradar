"""Seven-day classification reuse. Only hashes, tag definitions and validated scores go in the cache."""
import hashlib
import json
import os
import time
from pathlib import Path


def fingerprint(*value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


class SelectionCache:
    def __init__(self, engine, interests):
        folder = os.getenv("RADAR_CACHE_DIR")
        self.path = None
        self.entries, self.tags = {}, []
        self.hits = self.misses = 0
        self.now = int(time.time())
        if not folder:
            return
        key = fingerprint("v1", engine.client.model, engine.client.api_base, interests,
                          engine.classify_system, engine.classify_user, engine.extract_system, engine.extract_user)
        self.path = Path(folder) / (key + ".json")
        try:
            obj = json.loads(self.path.read_text())
            self.tags = obj["tags"]
            self.entries = {k: v for k, v in obj["entries"].items() if self.now - 604800 < v[0] <= self.now}
        except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError):
            self.tags, self.entries = [], {}

    def extract(self, engine, interests):
        if self.tags:
            return self.tags
        self.tags = engine.extract_tags(interests)
        return self.tags

    def partition(self, kind, articles, tags):
        by_name = {t["tag"]: t["id"] for t in tags}
        hits, matched, todo = [], [], []
        for a in articles:
            entry = self.entries.get(self.key(kind, a))
            if not entry or (entry[1] and entry[1] not in by_name):
                todo.append(a)
                continue
            hits.append(a["id"])
            if entry[1]:
                matched.append(dict(news_item_id=a["id"], tag_id=by_name[entry[1]],
                                    relevance_score=entry[2], source_type=kind))
        self.hits += len(hits)
        self.misses += len(todo)
        return hits, matched, todo

    @staticmethod
    def key(kind, article):
        return fingerprint(kind, article.get("source_id"), article.get("source_name"),
                           article.get("url") or "", article["title"])

    def record(self, kind, batch, results, tags):
        if not self.path or results is None:
            return
        names = {t["id"]:t["tag"] for t in tags}
        selected = {r["news_item_id"]: (names[r["tag_id"]], r["relevance_score"]) for r in results}
        for a in batch:
            name, score = selected.get(a["id"], ("", 0))
            self.entries[self.key(kind, a)] = [self.now, name, score]

    def save(self):
        if self.path and self.tags:
            self.path.parent.mkdir(exist_ok=True, parents=True)
            self.path.write_text(json.dumps({"tags": self.tags, "entries": self.entries}, ensure_ascii=False))
            print(f"[AI筛选] 跨轮复用 {self.hits} 条，本轮待分类 {self.misses} 条")

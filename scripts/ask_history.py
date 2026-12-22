"""Owner-triggered, citation-constrained Q&A. Answers are public workflow summaries."""
import os
from datetime import datetime, timedelta
from html import escape
from pathlib import Path

from scripts.brief_intelligence import ask_history
from scripts.radar_history import CN, read_runs, safe_url, summarize


def answer(question, root, config):
    if not question or len(question) > 180 or "\n" in question:
        raise ValueError("Use a short, single-line question")
    if not config["AI"]["API_KEY"] or not config["AI_ANALYSIS"]["ENABLED"]:
        raise ValueError("AI is disabled")
    rows = list(read_runs(root, datetime.now(CN) - timedelta(days=30)))
    items = summarize(rows)["items"]
    for item in items:
        item["seen"] = rows[item["times"][-1]]["at"][:16].replace("T", " ")
    response = ask_history(question, items, config)
    def fmt(s):
        return escape(" ".join(s.split())).replace("[", "&#91;").replace("]", "&#93;").replace("\x60","&#96;")
    lines = ["<h2>TrendRadar · 历史问答</h2>", f"<p>{fmt(question)}</p>",
             f"<p>最近 30 天，{len(rows)} 轮采集，共 {len(items)} 条去重后的入选标题。以下为模型归纳，请核对原始来源。</p>"]
    for group in response[:5]:
        lines.append(f'<h3>{fmt(group["title"])}</h3><p>{fmt(group["note"])}</p><ul>')
        for idx in group["ids"]:
            row = items[idx]
            lines.append(f'<li>{row["seen"]} 入选 · {fmt(row["src"])} · '
                         f'<a href="{escape(safe_url(row["url"]))}">{fmt(row["title"])}</a></li>')
        lines.append("</ul>")
    if not response:
        lines.append("<p>未找到有可靠引用的回答。可改用机构名称、产品名或具体事件关键词。</p>")
    return "\n".join(lines)


if __name__ == "__main__":
    from trendradar.core.loader import load_config
    try:
        result = answer(os.getenv("QUESTION", "").strip(), Path(".radar-history"), load_config())
        Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text(result)
    except Exception as err:
        raise SystemExit(f"历史问答未完成，请检查配置或模型状态。{type(err).__name__}") from None

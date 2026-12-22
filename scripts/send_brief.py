"""Send one archived edition after publication. Only this step receives the SMTP secrets."""
import gzip
import json
import os
import smtplib
import ssl
from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from html import escape
from pathlib import Path
from scripts.radar_history import CN, safe_url

SITE = "https://steve-luo55.github.io/my-trendradar/brief/"


def content(data, date):
    stats = data["stats"]
    address = SITE + date + ".html"
    time = lambda stamp: stamp[5:16].replace("T", " ")
    period = f"{time(data['start'])} 至 {time(data['end'])} · 北京时间"
    counts = f"{len(data['runs'])} 轮采集，去重后入选 {stats['unique']} 条，其中 {stats['unique']-stats['last']} 条仅在早前入选。"
    if data["hasPrior"]:
        counts += f"与前一个 24 小时窗口相比，有 {stats['unique']-stats['previous']} 条此前未入选。"
    label = "AI 选读" if data["mode"] == "ai" else "标题选读 · 本期未做 AI 归纳"
    text = [date + " 科技与财经午报", period, counts, label]
    html = [f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"></head>
    <body style="margin:0;background:#f5f7f4;color:#173832"><main style="background:white;max-width:620px;margin:auto;padding:24px;font:16px/1.7 sans-serif">
    <b style="color:#006457">TrendRadar　/　{label}</b><h1 style="font-size:26px;margin-bottom:0">科技与财经午报</h1>
    <div style="color:#526962;font-size:14px">{period}</div><p>{counts}</p>"""]
    for n, story in enumerate(data["stories"], 1):
        title, note = story["title"], story["note"]
        text += [f"{n}. {title}", note]
        links = []
        for i in story["ids"]:
            item = data["items"][i]
            url = safe_url(item["url"])
            if url:
                links.append(f'<a style="color:#006457" href="{escape(url)}">{escape(item["src"])} ↗</a>')
                text.append(item["src"] + " " + url)
        html.append(f"""<div style="border-top:1px solid #dce6e2;padding:18px 0">
        <small style="color:#006457">{n:02d}　{escape(story["category"])}</small>
        <h2 style="font-size:19px;margin:5px 0">{escape(title)}</h2><p style="margin:6px 0">{escape(note)}</p>
        <small>{'　'.join(links)}</small></div>""")
    html.append(f'<a href="{address}" style="background:#12483e;color:white;padding:12px 20px;display:inline-block;border-radius:6px">打开本期完整午报 →</a>'
                '<p style="font-size:13px;color:#526962">选读主要依据标题及部分正文片段，请核对原始出处。网页仅展示实际归档的轮次。</p></main></body></html>')
    return "\n\n".join(text + [address]), "".join(html)


def send(day, data):
    now = datetime.now(CN)
    last = data["runs"][-1]
    if (day != now.date().isoformat() or now.hour < 12 or last["id"] != os.environ["GITHUB_RUN_ID"]
            or last["attempt"] != int(os.environ["GITHUB_RUN_ATTEMPT"])):
        raise RuntimeError("Stale or repeated mail attempt. No email sent.")
    sender = os.environ["EMAIL_FROM"].strip()
    recipient = os.getenv("EMAIL_TO", "").strip() or sender
    password = os.environ["EMAIL_PASSWORD"]
    if not sender or not password or not recipient:
        raise RuntimeError("Email settings are incomplete")
    message = EmailMessage()
    message["Subject"] = f"TrendRadar 科技与财经午报 · {day}"
    message["From"] = formataddr(("TrendRadar", sender))
    message["To"] = recipient
    message["Date"] = formatdate(localtime=True)
    message["Message-ID"] = make_msgid()
    plain, html = content(data, day)
    message.set_content(plain)
    message.add_alternative(html, subtype="html")
    server = os.getenv("EMAIL_SMTP_SERVER") or "smtp.qq.com"
    port = int(os.getenv("EMAIL_SMTP_PORT") or 465)
    secure = ssl.create_default_context()
    connection = (smtplib.SMTP(server, port, timeout=30) if port == 587 else
                  smtplib.SMTP_SSL(server, port, timeout=30, context=secure))
    with connection as smtp:
        if port == 587:
            smtp.starttls(context=secure)
        smtp.login(sender, password)
        if smtp.send_message(message):
            raise RuntimeError("Some recipients were rejected")
    print("QQ SMTP 已接受本次午报")


if __name__ == "__main__":
    day = os.environ["MAIL_DAY"]
    path = Path(".radar-history/editions") / (day + ".json.gz")
    try:
        send(day, json.loads(gzip.decompress(path.read_bytes())))
    except Exception as exc:
        raise SystemExit(f"午报投递未确认，未自动重发。请检查配置与收件记录。{type(exc).__name__}") from None

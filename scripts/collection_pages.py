"""Public title/link projection of the latest collection, before keyword filtering."""

from datetime import datetime, timedelta, timezone
from html import escape
import json
import os
import sqlite3
import shutil
from zoneinfo import ZoneInfo

if __package__:
    from .radar_history import project_manifest, stable_id, safe_url
else:
    from radar_history import project_manifest, stable_id, safe_url

from trendradar.core.frequency import load_frequency_words, matches_word_groups
from trendradar.utils.time import is_within_days


def collection_data(root, config):
    groups, filters, global_filters = load_frequency_words(str(root / 'config/frequency_words.txt'))
    sources = []
    today = datetime.now(ZoneInfo(config.get('app', {}).get('timezone', 'Asia/Shanghai'))).date()
    # A run may cross midnight. Older tracked upstream demo DBs are not this run.
    earliest = (today - timedelta(days=1)).isoformat()
    for kind, cfg, section in [('hotlist', config.get('platforms', {}), 'news'), ('rss', config.get('rss', {}), 'rss')]:
        source_key = 'platform_id' if section == 'news' else 'feed_id'
        files = sorted(path for path in (root / 'output' / section).glob('*.db') if earliest <= path.stem <= today.isoformat())
        statuses, rows, collected_at = {}, [], ''
        if files:
            database = sqlite3.connect(f'file:{files[-1]}?mode=ro', uri=True)
            database.row_factory = sqlite3.Row
            records = 'crawl_records' if section == 'news' else 'rss_crawl_records'
            status_table = 'crawl_source_status' if section == 'news' else 'rss_crawl_status'
            item_table = 'news_items' if section == 'news' else 'rss_items'
            try:
                record = database.execute(f'SELECT id, crawl_time FROM {records} ORDER BY id DESC LIMIT 1').fetchone()
                if record:
                    collected_at = f'{files[-1].stem} {record["crawl_time"]}'
                    statuses = dict(database.execute(f'SELECT {source_key}, status FROM {status_table} WHERE crawl_record_id = ?', (record['id'],)))
                    rows = list(database.execute(f'SELECT * FROM {item_table} WHERE last_crawl_time = ?', (record['crawl_time'],)))
            finally:
                database.close()
        for source in cfg.get('sources' if section == 'news' else 'feeds', []):
            enabled = cfg.get('enabled', True) and source.get('enabled', True)
            status = statuses.get(source['id'], 'unavailable') if enabled else 'disabled'
            age_cfg = cfg.get('freshness_filter', {})
            max_age = source.get('max_age_days')
            if max_age is None:
                max_age = age_cfg.get('max_age_days', 3)
            try:
                max_age = max(0, int(max_age)) if age_cfg.get('enabled', True) else 0
            except (TypeError, ValueError):
                max_age = 3
            items = []
            for row in rows if enabled else []:
                if row[source_key] != source['id']:
                    continue
                published = row['published_at'] if section == 'rss' else ''
                fresh = not (published and max_age > 0 and not is_within_days(published, max_age, config.get('app', {}).get('timezone', 'Asia/Shanghai')))
                url = row['url'] or ''
                items.append({
                    'title': row['title'],
                    'url': safe_url(url),
                    'rank': row['rank'] if section == 'news' else None,
                    'published_at': published,
                    'fresh': bool(fresh),
                    'keyword_match': matches_word_groups(row['title'], groups, filters, global_filters),
                })
            if section == 'news':
                items.sort(key=lambda item: item['rank'])
            sources.append({'id': source['id'], 'name': source['name'], 'type': kind, 'status': status,
                            'collected_at': collected_at, 'max_age_days': max_age if kind == 'rss' else None,
                            'raw_count': len(items), 'fresh_count': sum(item['fresh'] for item in items),
                            'matched_count': sum(item['fresh'] and item['keyword_match'] for item in items), 'items': items})
    return {'schema_version': 1, 'run_id': os.getenv('GITHUB_RUN_ID', ''),
            'generated_at_utc': datetime.now(timezone.utc).isoformat(),
            'filter_method': config.get('filter', {}).get('method', 'keyword'), 'sources': sources}


def archive_collection(root, output, data):
    """Stage only this collection's databases and explicitly selected reports."""
    destination = root / 'snapshot_dist'
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir()
    dates = {(source['type'], source['collected_at'][:10]) for source in data['sources'] if source['collected_at'] and source['status'] != 'disabled'}
    for kind, date in dates:
        folder = 'news' if kind == 'hotlist' else 'rss'
        source = root / 'output' / folder / f'{date}.db'
        if source.is_file():
            target = destination / folder / source.name
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(source, target)
    for source, name in [(root / 'output/index.html', 'report.html'), (output / 'collection.json', 'collection.json')]:
        if source.is_file():
            shutil.copyfile(source, destination / name)
    return destination


def publish_collection(root, output, config, navigation, canonical):
    data = collection_data(root, config)
    lookup = {}
    if data['filter_method'] == 'ai' and any(s["items"] for s in data["sources"]):
        projected = project_manifest(root / "output", dict(data, run_id=data["run_id"] or "0"),
                                     min_score=config.get("ai_filter", {}).get("min_score", 0.6))
        lookup = {x["key"]: x for x in projected["items"]}
    for source in data["sources"]:
        for item in source["items"]:
            row = lookup.get(stable_id(source["id"], item["url"], item["title"]), {})
            item.update(ai_selected=row.get("selected", False), ai_checked=row.get("checked", False),
                        ai_tag=row.get("tag", ""), ai_score=row.get("score"))
        source["selected_count"] = sum(i["ai_selected"] for i in source["items"])
    (output / 'collection.json').write_text(json.dumps(data, ensure_ascii=False, indent=2))
    body = '''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>本轮全部抓取 · TrendRadar</title><style>
*{box-sizing:border-box}body{margin:0;background:#f5f7f8;color:#17262b;font:16px/1.7 system-ui,sans-serif}main,nav{max-width:1120px;margin:auto;padding:24px}nav{display:flex;flex-wrap:wrap;gap:8px}a{color:#126b63;overflow-wrap:anywhere}nav a{padding:10px 14px;border:1px solid #d4dfe1;border-radius:8px;text-decoration:none;background:white}h1{margin:12px 0}p{color:#435960}.controls{display:flex;flex-wrap:wrap;gap:12px;padding:20px 0}.controls label{display:flex;flex-direction:column;gap:6px;flex:1;min-width:180px}input,select{font:inherit;padding:10px;border:1px solid #aabbbf;border-radius:7px;background:white;min-height:44px;max-width:100%}:focus-visible{outline:3px solid #137a71;outline-offset:3px}details{margin:16px 0;padding:18px;border:1px solid #d4dfe1;border-radius:12px;background:white}summary{cursor:pointer;min-height:44px;font-weight:700;overflow-wrap:anywhere}.meta,.label{font-size:13px;color:#435960}.label{display:inline-block;padding:2px 8px;border:1px solid #d4dfe1;border-radius:6px;margin:4px 5px 4px 0}li{padding:12px 0;border-bottom:1px solid #e8edef}li:last-child{border:0}ol{padding-left:24px}[hidden]{display:none!important}.note{padding:16px;border-left:3px solid #137a71;background:#eaf1f0}footer{padding:24px 0;color:#435960;font-size:13px}@media(max-width:480px){main,nav{padding:16px}details{padding:14px}.controls label{min-width:100%}h1{font-size:28px}}</style></head><body>'''
    body += navigation + '<main><h1>本轮全部抓取</h1><p>这里展示抓取到的标题与原始链接，不要求命中关键词，也不隐藏超出 RSS 时间窗口的条目。正文仍需到原站阅读。</p>'
    body += '<p class="note">“抓取成功”说明来源返回了数据；“命中关键词”说明标题符合当前规则。两者不是同一件事。关键词按标题匹配；AI 分析不会自动扩大抓取范围。</p>'
    if data['filter_method'] != 'keyword':
        body += '<p class="note">AI 入选需在时间窗口内并达到相关度门槛。未记录分类可能因超期、未运行或批次失败。查看<a href="../brief/">多轮简报</a>或<a href="../report/">本轮热点报告</a>。</p>'
    body += '<div class="controls"><label>搜索标题<input id="query" type="search" placeholder="输入关键词" autocomplete="off"></label><label>选择来源<select id="source"><option value="">所有来源</option>'
    body += ''.join(f'<option value="{escape(s["id"], quote=True)}">{escape(s["name"])}</option>' for s in data['sources'])
    body += '</select></label><label>查看状态<select id="state"><option value="">全部条目</option><option value="picked">AI 入选</option><option value="skipped">已筛未入选</option><option value="unchecked">窗口内无分类记录</option><option value="matched">命中关键词</option><option value="unmatched">未命中关键词</option><option value="expired">超出 RSS 时间窗口</option></select></label></div><p id="result-count" role="status" aria-live="polite"></p>'
    status_names = {'success': '抓取成功', 'failed': '本轮抓取失败', 'disabled': '配置已关闭', 'unavailable': '本轮没有采集记录'}
    for source in data['sources']:
        sid = escape(source['id'], quote=True)
        body += f'<details id="{sid}" data-source="{sid}"><summary>{escape(source["name"])} · {status_names.get(source["status"], "状态未知")} · {source["raw_count"]} 条</summary>'
        body += f'<p class="meta">实际抓取：{escape(source["collected_at"] or "无记录")}（北京时间） · 时间窗口内 {source["fresh_count"]} 条 · AI 入选 {source["selected_count"]} 条 · 窗口内关键词命中 {source["matched_count"]} 条</p>'
        if not source['items']:
            message = {'disabled': '此来源在配置中关闭，本轮没有请求。', 'failed': '本轮请求失败，请查看运行记录；不是关键词没有命中。', 'unavailable': '没有本轮数据库记录，无法判断是否抓取成功。'}.get(source['status'], '来源响应成功，本轮返回 0 条标题。')
            body += f'<p>{message}</p>'
        body += '<ol>'
        for item in source['items']:
            title = escape(item['title'])
            title = f'<a href="{escape(item["url"], quote=True)}" target="_blank" rel="noopener noreferrer">{title}</a>' if item['url'] else title
            state = "expired" if not item["fresh"] else "picked" if item["ai_selected"] else "skipped" if item["ai_checked"] else "unchecked"
            why = {"expired": "窗口外", "picked": "AI 入选", "skipped": "已筛未入选", "unchecked": "未记录 AI 分类"}[state]
            if item["ai_tag"]:
                why += f' · {escape(item["ai_tag"])} {item["ai_score"]:.2f}'
            body += f'<li data-ai="{state}" data-title="{escape(item["title"].lower(), quote=True)}" data-matched="{str(item["keyword_match"]).lower()}" data-fresh="{str(item["fresh"]).lower()}">{title}<br><span class="label">{why}</span><span class="label">{"命中关键词" if item["keyword_match"] else "未命中关键词"}</span>'
            if not item['fresh']:
                body += f'<span class="label">超过 {source["max_age_days"]} 天显示窗口</span>'
            if item['published_at']:
                body += f'<span class="meta">来源发布时间 {escape(item["published_at"])}</span>'
            body += '</li>'
        body += '</ol></details>'
    body += '''<footer><a href="../brief/">回放多轮简报</a> · 公开标题与标签追加至独立历史分支，完整数据库和报告快照保留 30 天。<a href="https://github.com/Steve-Luo55/my-trendradar/actions">查看运行与下载快照</a></footer></main>
<script>
const query=document.querySelector('#query'), source=document.querySelector('#source'), state=document.querySelector('#state');
function applyFilters(save){let total=0;document.querySelectorAll('details[data-source]').forEach(group=>{let count=0;group.querySelectorAll('li').forEach(item=>{const ok=(!query.value||item.dataset.title.includes(query.value.toLowerCase()))&&(!source.value||group.dataset.source===source.value)&&(!state.value||state.value===item.dataset.ai||(state.value==='matched'&&item.dataset.matched==='true')||(state.value==='unmatched'&&item.dataset.matched==='false')||(state.value==='expired'&&item.dataset.fresh==='false'));item.hidden=!ok;if(ok)count++;});group.hidden=(!count&&(query.value||state.value))||Boolean(source.value&&group.dataset.source!==source.value);if(query.value||source.value||state.value)group.open=!group.hidden;total+=count;});document.querySelector('#result-count').textContent=`显示 ${total} 条标题`;if(save){const p=new URLSearchParams();if(query.value)p.set('q',query.value);if(source.value)p.set('source',source.value);if(state.value)p.set('state',state.value);history.replaceState(null,'',location.pathname+(p.size?'?'+p:'')+location.hash);}}
function restore(){const p=new URLSearchParams(location.search);query.value=p.get('q')||'';source.value=p.get('source')||'';state.value=p.get('state')||'';applyFilters(false);}query.addEventListener('input',()=>applyFilters(true));source.addEventListener('change',()=>applyFilters(true));state.addEventListener('change',()=>applyFilters(true));addEventListener('popstate',restore);restore();if(location.hash){const target=document.getElementById(decodeURIComponent(location.hash.slice(1)));if(target&&target.tagName==='DETAILS')target.open=true;}
</script></body></html>'''
    (output / 'all').mkdir()
    (output / 'all/index.html').write_text(canonical(body))
    return data

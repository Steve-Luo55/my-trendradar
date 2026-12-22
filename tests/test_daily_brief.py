import gzip
import json
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from scripts import brief_intelligence, daily_brief, radar_history, send_brief
from scripts.prepare_pages import public_config
from trendradar.ai.selection_cache import SelectionCache

NOON = datetime(2026, 12, 22, 12, tzinfo=radar_history.CN)


def observation(number, ago, keys):
    items = [dict(key=k, id=i, sid="fed", src="公告", url="https://www.federalreserve.gov/" + k,
                  title=k, score=.8, tag="宏观经济", selected=True, published="", rank=None)
             for i, k in enumerate(keys)]
    return dict(schema=1, run=str(number), attempt=1, at=(NOON - timedelta(hours=ago)).isoformat(),
                items=items, sources=[{"status":"success"}])


def sample():
    return radar_history.window([observation(1, 25, ["a"]), observation(2, 24, ["a", "b"]),
                                 observation(3, 1, ["a", "c"]), observation(4, 0, ["x"])], NOON)


def test_window_boundary_dedupe_and_prior():
    data = sample()
    assert data["stats"] == dict(unique=3, last=2, absent=1, hits=4, raw=4, previous=1)
    assert data["items"][0]["times"] == [0, 1]
    assert data["items"][0]["previous"] and data["items"][1]["lastRaw"] is False
    assert data["items"][0]["group"] == "经济金融"


def test_no_mutation_or_duplicate_mail(tmp_path):
    row = observation(1, 3, ["a"])
    radar_history.store(tmp_path, row)
    radar_history.store(tmp_path, row)
    assert list(radar_history.read_runs(tmp_path)) == [row]
    with pytest.raises(ValueError):
        radar_history.store(tmp_path, dict(row, items=[]))
    daily_brief.save_edition(tmp_path, "2026-12-22", sample())
    with pytest.raises(FileExistsError):
        daily_brief.save_edition(tmp_path, "2026-12-22", sample())
    saved = json.loads(gzip.decompress((tmp_path/"editions/2026-12-22.json.gz").read_bytes()))
    assert saved["kind"] == "mail" and saved["stats"]["unique"] == 3


@pytest.mark.parametrize("hour,event,requested,exists,allowed", [
    (11, "schedule", False, False, False), (12, "schedule", False, False, True),
    (14, "schedule", False, False, True), (14, "schedule", False, True, False),
    (13, "workflow_dispatch", False, False, False), (12, "workflow_dispatch", True, False, True),
    (13, "workflow_dispatch", True, True, False), (12, "", True, False, False)])
def test_mail_policy(hour,event,requested,exists,allowed):
    assert daily_brief.mail_due(NOON.replace(hour=hour), event, requested, exists) == allowed


def test_untrusted_input_and_unsupported_refs(tmp_path):
    d = sample()
    assert not radar_history.safe_url("javascript:alert()")
    assert not radar_history.safe_url("https://user:pass@example.org/")
    d["items"][0]["title"] = "</script><script>bad()</script>"
    stories = [dict(title="归纳",note="参考原文",ids=ids) for ids in [[100],[True],[],[0,1],[1],[2]]]
    stories += [dict(title="new",note="https://fake.org/",ids=[2])]
    assert [s["ids"] for s in brief_intelligence.checked_stories(stories,d["items"])] == [[0,1],[2]]
    d["kind"] = "live"
    brief_intelligence.curate(d, None)
    daily_brief.render_site(tmp_path, tmp_path/"pages", [observation(1, 1, ["a"])], d)
    assert "<script>bad" not in (tmp_path/"pages/index.html").read_text()
    text, html = send_brief.content(d, "2026-12-22")
    assert "brief/2026-12-22.html" in text and "brief/2026-12-22.html" in html
    assert "<script>" not in html
    with patch("requests.get") as request:
        for u in ["http://localhost", "https://www.federalreserve.gov.evil.org", "https://www.federalreserve.gov:8899/"]:
            assert brief_intelligence.read_passage(dict(url=u, sid="fed")) == ""
        request.assert_not_called()


def test_ai_fallback_and_actual_citations():
    d = sample()
    cfg = {"AI_ANALYSIS":{"ENABLED":True}, "AI":{"API_KEY":"fake"}}
    with patch.object(brief_intelligence, "read_passage",return_value="verified fragment"), \
         patch.object(brief_intelligence, "run_model", return_value=[dict(title="公告",note="摘要",ids=[0])]):
        brief_intelligence.curate(d,cfg)
        assert d["mode"] == "ai" and d["stories"][0]["ids"] == [0] and 0 in d["readIds"]
    with patch.object(brief_intelligence, "read_passage",return_value=""), \
         patch.object(brief_intelligence,"run_model",side_effect=TimeoutError):
        brief_intelligence.curate(d,cfg)
        assert d["mode"] == "ranked" and all(s["ids"] for s in d["stories"])


def test_cache_reassigns_ids_and_skips_failures(monkeypatch,tmp_path):
    monkeypatch.setenv("RADAR_CACHE_DIR",str(tmp_path))
    model=SimpleNamespace(client=SimpleNamespace(model="model", api_base=""),
                          classify_system="a", classify_user="b", extract_system="c", extract_user="d")
    batch=[dict(id=i,source_id="fed",title=str(i),url=str(i)) for i in [1,2,3]]
    first=SelectionCache(model,"interests")
    first.tags=[{"id":1,"tag":"金融"}]
    first.record("rss",batch[:2],[dict(news_item_id=1,tag_id=1,relevance_score=.8)],first.tags)
    first.record("rss",batch[2:],None,first.tags)
    first.save()
    second=SelectionCache(model,"interests")
    batch[0]["id"]=100
    hits, matches, todo=second.partition("rss",batch,[dict(id=9,tag="金融")])
    assert hits==[100,2] and matches[0]["news_item_id"]==100 and matches[0]["tag_id"]==9
    assert todo==batch[2:]
    assert not SelectionCache(model,"changed").entries
    with patch("time.time",return_value=first.now+604801):
        assert not SelectionCache(model,"interests").entries


def test_no_keys_on_editor():
    cfg={"web_search":{"providers":{"p":{"api_key":"private-key"}}},
         "notification":{"channels":{"email":{"from":"private@example.org","password":"private"}}},
         "ai":{"api_key":"private","extra_params":{"extra_headers":{"auth":"private"}}}}
    assert "private" not in json.dumps(public_config(cfg))


def test_mock_qq_delivery_and_no_reruns(monkeypatch):
    data=sample()
    brief_intelligence.curate(data,None)
    now=MagicMock()
    now.now.return_value=NOON
    for k,v in dict(GITHUB_RUN_ID="3",GITHUB_RUN_ATTEMPT="1",EMAIL_FROM="example@qq.com",
                    EMAIL_TO="to@example.org",EMAIL_PASSWORD="dummy",EMAIL_SMTP_SERVER="",EMAIL_SMTP_PORT="").items():
        monkeypatch.setenv(k,v)
    with patch.object(send_brief,"datetime",now), patch("smtplib.SMTP_SSL") as conn:
        client=conn.return_value.__enter__.return_value
        client.send_message.return_value={}
        send_brief.send("2026-12-22",data)
        client.send_message.assert_called_once()
        assert "2026-12-22" in client.send_message.call_args[0][0]["Subject"]
        monkeypatch.setenv("GITHUB_RUN_ATTEMPT","2")
        with pytest.raises(RuntimeError):
            send_brief.send("2026-12-22",data)
        client.send_message.assert_called_once()


def test_rss_backup_for_missing_feed():
    from requests import Response
    from trendradar.crawler.rss.fetcher import RSSFetcher
    feed = dict(id="fed", name="Fed", url="https://example.org/press.xml",
                fallback_url="https://example.org/monetary.xml")
    scraper = RSSFetcher.from_config({"feeds":[feed]})
    missing = Response()
    missing.status_code = 404
    reply = Response()
    reply.status_code = 200
    reply._content = b'<rss version="2.0"><channel><title>News</title><item><link>https://example.org/news</link><title>Policy</title></item></channel></rss>'
    with patch.object(scraper.session, "get", side_effect=[missing, reply]) as get:
        items, error = scraper.fetch_feed(scraper.feeds[0])
        assert get.call_args[0][0] == feed["fallback_url"]
        assert not error and items[0].title == "Policy"
    missing.status_code = 429
    with patch.object(scraper.session, "get", return_value=missing) as get:
        _, error = scraper.fetch_feed(scraper.feeds[0])
        assert error and get.call_count == 1


def test_history_question_cites_only_retrieved_items():
    candidates=sample()["items"]
    candidates[0]["title"]="美联储发布政策声明"
    candidates[1]["title"]="某平台热门影视内容"
    with patch.object(brief_intelligence,"run_model",return_value=[
        dict(title="政策",note="依据公告",ids=[0]),dict(title="不相关",note="应当拒绝",ids=[1])]):
        results=brief_intelligence.ask_history("美联储有哪些政策变化",candidates,{})
        assert [s["ids"] for s in results] == [[0]]

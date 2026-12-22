# My TrendRadar

[中文](README.md) · [Daily briefing](https://steve-luo55.github.io/my-trendradar/brief/) · [Dashboard](https://steve-luo55.github.io/my-trendradar/) · [Latest report](https://steve-luo55.github.io/my-trendradar/report/) · [All titles](https://steve-luo55.github.io/my-trendradar/all/) · [Editor](https://steve-luo55.github.io/my-trendradar/editor/) · [Sources](https://steve-luo55.github.io/my-trendradar/sources.html)

This deployment collects 12 charts and 19 RSS feeds covering US trends, global technology, economics and finance. The rolling 24-hour brief combines successful observations. It deduplicates selected items by source and URL and links each featured story to the input reports. The reader supports history search, replay and browser-local bookmarks.

Scheduled runs target :37 each hour and noon in Asia/Shanghai. The first eligible scheduled run from noon onward can publish one dated edition for QQ SMTP. GitHub scheduling may be delayed or skipped. Manual runs default to email off. The public radar-history branch stores observation data separately from the application. The site shows recent history within a 90-day window. Original collection artifacts expire after 30 days.

AI features use server-side Actions secrets. Each additional briefing may incur one model request. The optional owner-triggered archive question and answer are public. Never enter personal information or credentials. See [deployment and recovery](docs/MY_DEPLOYMENT.md).

Adapted from [TrendRadar](https://github.com/sansan0/TrendRadar) v6.13.0 with upstream notices and [GPL-3.0](LICENSE) retained. Aggregated charts come from [NewsNow](https://github.com/ourongxing/newsnow).

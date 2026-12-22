# 我的 TrendRadar

[科技与财经午报](https://steve-luo55.github.io/my-trendradar/brief/) · [首页](https://steve-luo55.github.io/my-trendradar/) · [单轮热点](https://steve-luo55.github.io/my-trendradar/report/) · [本轮全部抓取](https://steve-luo55.github.io/my-trendradar/all/) · [可视化配置](https://steve-luo55.github.io/my-trendradar/editor/) · [信源](https://steve-luo55.github.io/my-trendradar/sources.html) · [English](README-EN.md)

按北京时间汇总最近 24 小时内实际采集的美国趋势、全球科技和重要经济金融资讯。可以按轮次查阅入选记录，查看原始报道，搜索近期历史，在当前浏览器收藏。

## 阅读

- 午报汇总多轮入选标题，同一信源的相同链接只计一次。选读尽量合并同一事件的报道，保留每条引用。展开可核对出处，统计按条目计算。
- 单轮热点保留上游报告，包括 Google Trends 美国、GitHub Trending、Hacker News 和 Ars Technica 独立展示。全部抓取页面单列 AI 入选、已筛未入选、未记录分类、RSS 超期和关键词匹配。
- 12 个热榜与 19 个 RSS 分别通过聚合接口和订阅源采集。机构来源包括美联储、美国经济分析局、美国证监会、欧洲央行、国际清算银行和中国国家统计局。科技来源包括 OpenAI、Google DeepMind、GitHub、Hugging Face、arXiv、Nature 和 NASA。实际可用性和更新频率因来源而异。
- [历史问答](https://github.com/Steve-Luo55/my-trendradar/actions/workflows/ask.yml)供仓库管理者在 GitHub 手动运行，基于最近 30 天入选标题并附引用。问题和答案可能公开，勿输入私人信息。

## 定时任务与保留期

网页计划每小时第 37 分钟采集。每日北京时间 12:00 另有一次触发，若调度延迟，中午后第一次产生有效选读的定时任务可补上。使用已归档的当日午报控制重复投递。GitHub 可能延迟或漏跑，无法保证准点送达。手动刷新默认关闭邮件。

[历史分支](https://github.com/Steve-Luo55/my-trendradar/tree/radar-history)按批次追加公开标题、链接、来源状态、分类和午报。阅读页提供最近 90 天内有数据的回放与检索。原始数据库、单轮页面与清单通过 Actions 独立保存 30 天。GitHub Secrets 不进入静态网页。

## 维护

[部署与恢复方法](docs/MY_DEPLOYMENT.md) · [采集与模型配置](config/config.yaml) · [AI 兴趣](config/ai_interests.txt) · [关键词](config/frequency_words.txt) · [工作流](https://github.com/Steve-Luo55/my-trendradar/actions/workflows/crawler.yml) · [升级前版本](https://github.com/Steve-Luo55/my-trendradar/tree/backup/pre-upgrade-20261222)

本部署采用 [sansan0/TrendRadar](https://github.com/sansan0/TrendRadar) v6.13.0 内核与个人版配置编辑器，保留上游版权说明与 [GPL-3.0 许可证](LICENSE)。热榜聚合数据来自 [NewsNow](https://github.com/ourongxing/newsnow)。

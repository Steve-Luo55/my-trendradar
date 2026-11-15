# 我的 TrendRadar

[English](README-EN.md) · [首页](https://steve-luo55.github.io/my-trendradar/) · [热点报告](https://steve-luo55.github.io/my-trendradar/report/) · [本轮全部抓取](https://steve-luo55.github.io/my-trendradar/all/) · [配置编辑器](https://steve-luo55.github.io/my-trendradar/editor/) · [信源说明](https://steve-luo55.github.io/my-trendradar/sources.html) · [运行记录](https://github.com/Steve-Luo55/my-trendradar/actions)

个人热点阅读与邮件推送服务。网页按计划采集热榜与 RSS；邮件计划为每天北京时间 12:00 一次，GitHub 晚启动时会晚发。

## 当前接入

- **12 个平台热榜**：今日头条、百度热搜、华尔街见闻、澎湃新闻、bilibili 热搜、财联社热门、凤凰网、贴吧、微博、抖音、知乎、GitHub Trending。通过 NewsNow 聚合 API 获取标题、榜单名次及原文链接，并非直接抓取各站全文。
- **3 个 RSS 源**：Google Trends 美国（官方热搜 RSS）、Hacker News（hnrss.org）、Ars Technica（媒体自有 RSS）。
- 阮一峰博客目前关闭；雅虎财经的默认 RSS 地址返回 404，已关闭。

## 如何使用

从首页选择热点报告、本轮全部抓取、可视化配置或信源说明。本轮全部抓取会显示未命中关键词与超出 RSS 时间窗口的标题，并区分请求失败、返回空列表和配置关闭。阅读页支持搜索、主题标签和明暗主题切换。条目链接指向原始页面。邮件推送使用 QQ SMTP，凭据保存在 GitHub Actions Secrets。

配置编辑器默认展示可视化设置，原始 YAML/TXT 放在可展开的“显示源码”中；加载本部署去除凭据后的配置快照。编辑草稿保存在当前浏览器，导出并提交到仓库后才会改变后台任务；界面语言切换不会切换成另一套采集配置。

网页更新计划为每小时第 **37 分钟**，不发送邮件；邮件另设每天 **12:00** 一次。全部显示北京时间；GitHub 调度可能延迟或漏触发，不能保证准点送达。每次实际运行时间以网页和 Actions 日志为准。

本副本已移除上游的 7 天签到停用机制，无需每周清空日志签到。GitHub 自身的调度规则仍适用，公开仓库长期没有活动时可能停用定时任务。

## 数据与功能边界

当前使用 AI 语义筛选与中文热点分析，关注美国趋势、全球科技和重要经济金融资讯；经济金融事件不要求与科技行业有关，涵盖宏观数据、央行与财政政策、金融市场风险、重大财报和监管变化，过滤日常行情噪声与荐股营销。标题翻译关闭。AI 分类不等于事实核验，API 异常时可能回退关键词筛选。当前榜单仅展示最近一次抓取结果，暂未配置跨次运行的历史数据库或可靠的增量去重。升级后每轮数据库、报告和公开采集清单会保存为 Actions 的 `collection-运行ID-尝试次数` 快照，保留 30 天，可在对应运行页下载；这不等于永久历史库。Google Trends 只接入美国近期热搜 RSS，没有接入完整全球趋势或 Explore 历史曲线；也未覆盖 Reddit、X、YouTube、Product Hunt 等全部榜单。

## 启用 AI

在 GitHub Actions Secrets 中新增 `AI_API_KEY`、`AI_MODEL`（格式：提供商/模型名）和 `AI_ANALYSIS_ENABLED=true`；自定义接口另设 `AI_API_BASE`。下次运行才会调用模型并计费。Key 不要粘贴进公开配置或浏览器编辑器。本部署已设置 `filter.method=ai` 并调整 `config/ai_interests.txt`，同时启用语义筛选与分析。模型使用 `deepseek/deepseek-flash`，Secret `AI_MODEL` 优先。每轮会消耗模型额度；当前没有跨轮模型缓存。分析最多输入 80 条筛选热点，独立展示区另计。

Secrets 仅注入后台，不随网页发布；第三方依赖、仓库写权限和错误日志仍有风险，建议使用独立限额 Key。

## 配置与维护

- [部署和邮件设置](docs/MY_DEPLOYMENT.md)
- [信源配置](config/config.yaml)
- [关键词配置](config/frequency_words.txt)
- [手动运行抓取](https://github.com/Steve-Luo55/my-trendradar/actions/workflows/crawler.yml)
- [测试通知](https://github.com/Steve-Luo55/my-trendradar/actions/workflows/test-notification.yml)
- [上游技术文档](https://trendradar.sandev.cc/zh/docs/)

## 来源与许可证

基于 [sansan0/TrendRadar](https://github.com/sansan0/TrendRadar) v6.11.0 修改，保留上游版权说明与 [GPL-3.0 许可证](LICENSE)。平台聚合数据来自 [NewsNow](https://github.com/ourongxing/newsnow)。本仓库移除了赞助广告、邀请返利链接和推广二维码。

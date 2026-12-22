# 个人部署与恢复

[午报](https://steve-luo55.github.io/my-trendradar/brief/) · [信源与更新](https://steve-luo55.github.io/my-trendradar/sources.html) · [仓库](https://github.com/Steve-Luo55/my-trendradar) · [定时工作流](https://github.com/Steve-Luo55/my-trendradar/actions/workflows/crawler.yml) · [Secrets](https://github.com/Steve-Luo55/my-trendradar/settings/secrets/actions)

## 安全恢复

升级前版本固定于 [backup/pre-upgrade-20261222](https://github.com/Steve-Luo55/my-trendradar/tree/backup/pre-upgrade-20261222)，提交 0f4f1147e1890dab57663d4899c820b7b366f25a。程序、配置、工作流和编辑器一起还原。旧版本有自己的邮件和采集逻辑，恢复后请检查定时任务。

在已登录 GitHub 且配置了 Git 作者信息的电脑上运行下列演练。脚本在临时目录读取线上 master，并核对恢复后的完整文件树。默认只演练，无需清理本地工作区。

    python3 scripts/restore_version.py

确认需要恢复时才使用下列命令。脚本仅向 master 追加一笔提交，保留当前及较早的提交，不强制推送。若远端同时变动，正常的快进检查会拒绝冲突推送。

    python3 scripts/restore_version.py --apply
    gh workflow run crawler.yml --repo Steve-Luo55/my-trendradar --ref master -f send_email=false

指定其他历史版本时追加参数 --revision 和对应的 master 历史提交或标签。恢复前请先记录当前提交。要恢复回升级版，可以在原来的本地副本中对该提交再次使用同一脚本。新版标签使用 releases/briefing-20261222。网页重新生成会读新数据，精确还原当时页面需用留存的网站发布包。

独立分支 radar-history 保留来源、标题、链接、打分、时间和已生成午报，恢复程序不修改它。该分支与 master 没有共同代码历史，请勿合并。误改历史数据时从历史分支的较早提交取回受影响的文件，再作一次修复提交。恢复不会更改 GitHub Secrets、Pages 权限、Actions 设置和浏览器收藏。

## 运行与投递

主工作流为 Get Hot News。网页按小时第 37 分钟采集，另有北京时间每天 12:00 的触发。生成的午报涵盖该次采集完成时刻往前 24 小时。中午后当日第一份有有效引用的定时简报写入 editions/日期.json.gz，发布完成后按该版本尝试投递。GitHub 可能延迟或漏跑。一天没有符合条件的运行就没有邮件，跨天不补投前一天的邮件。

同一日期只生成一个邮件版本。若发布失败或 SMTP 未确认收件，保留版本以避免重复发送。先核对 Actions 中 deploy、email 的结果和实际收件。投递成功只说明 SMTP 接受。手动 Run workflow 默认只刷新，勾选发信也受中午和当日版本限制。独立的 Test Notifications 会额外发测试消息，请慎用。

正式部署仅运行在 master。预览分支手动运行时生成临时预览包，跳过历史写入、Pages 发布和邮件。无需每周签到。

## 配置与 AI

- [编辑器](https://steve-luo55.github.io/my-trendradar/editor/)保留默认隐藏源码的可视化界面。修改草稿只保存在当前浏览器，导出后检查差异并提交到 config 才生效。自定义订阅备用地址、工作流调度和新增功能建议直接维护对应文件。
- 个人设置使用 AI_API_KEY、AI_MODEL、AI_ANALYSIS_ENABLED=true。自定义服务可设 AI_API_BASE。QQ 邮箱使用 EMAIL_FROM、EMAIL_PASSWORD（SMTP 授权码）及 EMAIL_TO。默认 smtp.qq.com 端口 465，可通过 EMAIL_SMTP_SERVER、EMAIL_SMTP_PORT 调整。授权信息只放在 GitHub Secrets。
- 语义筛选使用 config/ai_interests.txt，当前最低相关度 0.6。未改变的标题、链接与来源可复用最近 7 天的分类。模型、主要提示词和兴趣改变会切换缓存。失败批次不写入缓存。缓存可被清理，清空后会重新分类。
- 单轮分析最多取 80 条筛选热点，独立展示区另计。午报在原有分析外每轮最多再请求一次模型。先按主题分配候选，每源最多 6 条，共最多 72 条标题。指定网站中最多读取 6 段正文，每段最多 950 字符。仅接受引用了候选编号的模型输出。模型失败时显示标题列表。分类和引用都可能有误，请以原始来源为准。
- [历史问答](https://github.com/Steve-Luo55/my-trendradar/actions/workflows/ask.yml)由有权限的管理员选择 master 并手动运行。输入机构、产品或事件关键词，运行结束在 Summary 查看。只检索最近 30 天入选标题，本地筛出最多 35 条交给模型。问题与答案可能公开。模型调用会消耗额度。主动联网搜索保持关闭。

## 数据与排错

[本轮全部抓取](https://steve-luo55.github.io/my-trendradar/all/)可按来源和状态排查。请求失败、返回空列表、超出 RSS 时间窗口、没有分类记录和 AI 已筛未入选分别展示。独立展示区保留美国 Google Trends 等来源的原始榜单。统计按采集时间计算，来源可能重复转载同一事件。

完整的 SQLite、HTML、collection.json 以 collection-运行编号-尝试次数 命名的 Actions artifact 保留 30 天。公开仓库中的快照和历史都不能存放敏感信息。导入旧快照可执行 python -m scripts.radar_history 快照目录 历史分支目录，先核对下载校验值，再检查 git diff，只追加缺失批次。无历史记录的时段无法据此补齐。

在隔离分支测试时使用 Python 3.12，运行 uv sync --frozen 和 uv run --with pytest python -m pytest -q。生产站发布目录为 pages_dist。请勿把 .radar-cache、.radar-history、密钥或原始数据库复制到页面目录。

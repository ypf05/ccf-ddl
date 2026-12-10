# 我的投稿倒计时 · Deadline Watch

[打开网站](https://ypf05.github.io/ccf-ddl/) · [查看同步与部署记录](https://github.com/ypf05/ccf-ddl/actions/workflows/pages.yml)

13 个会议的摘要、全文和 ARR 截稿倒计时，支持重点关注、已发布日期筛选、本地日期修改、日历导出、PWA 安装和离线查看。偏好保存在当前浏览器。网站使用 GitHub Pages、公开仓库的标准 GitHub Actions runner 和公开数据源。

## 截稿日期

| 网站标签 | 含义 |
| --- | --- |
| 官网核对 | 日期已按会议官方 CFP 核对，卡片链接指向相关 CFP。 |
| 聚合已发布 | 日期由 CCF-Deadlines 收录，投稿前请打开卡片链接核对官网。 |
| 预测 | 依据历史日期估算，用于提前规划。 |
| 本地修改 | 仅对当前浏览器生效。同步改变原日期后，旧的日期覆盖会失效。 |

摘要和全文是独立节点。摘要已截止时，请检查是否仍有投稿资格。日历导出包含当前筛选中尚未过期的已发布日期。

## 每日同步与发布

- 每天 01:17 UTC（北京时间和马来西亚时间 09:17）由 GitHub Actions 执行。GitHub 可能延迟调度。
- 主数据源是 [CCF-Deadlines 汇总 YAML](https://ccfddl.com/conference/allconf.yml)。主源不可用或覆盖不足时，尝试读取 [其 GitHub 原始会议文件](https://github.com/ccfddl/ccf-deadlines/tree/main/conference)。
- 同步脚本挑选主会的下一轮完整论文投稿日期，按源时区换算。上游新增日期标为「聚合已发布」，与已核对的 CFP 日期一致时保留原有的官网核对记录。缺少新一届日期时保留或滚动更新预测。
- 同步成功后，Actions 将 `site/data.json` 提交至 `main` 并发布静态文件。两种来源都无法提供足够数据时，工作流标记失败，公网保留上次成功快照。页面时间戳记录最后一次成功同步的时间。
- 推送至 `main` 会自动运行同一流程。也可在已授权的 GitHub CLI 中运行 `bash deploy.sh` 手动触发。工作流日志中的 `Synced 13 conferences` 表示脚本成功生成快照，`deploy` 作业记录 Pages 发布结果。

## 添加到手机主屏幕

在 Android Chrome 打开站点，使用菜单中的「安装应用」或「添加到主屏幕」。在 iPhone Safari 使用「共享 → 添加到主屏幕」。成功加载过的站点可离线查看上次缓存的数据。

## 本地开发

使用项目独立的 Python 环境安装依赖，运行测试后启动静态预览。

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m http.server 8000 --directory site
```

打开 [本地预览](http://localhost:8000/)。若要在本地获取最新快照，运行 `python scripts/sync.py`。

## 数据署名

会议日期由各会议官网发布，并使用社区维护的 [CCF-Deadlines](https://github.com/ccfddl/ccf-deadlines) 作日常同步。投稿时请以会议官网的最新 CFP 为准。

# NewsSpider 🕷️

本项目是一个基于 **Scrapy** 框架开发的新闻采集系统，专门针对 **人民网 (People's Daily)** 和 **BBC News** 进行关键词搜索抓取。项目针对不同网站的反爬策略实现了特定的绕过机制，支持增量抓取、去重、以及严格的发布时间过滤。

## 🛠 技术实现 (Technical Implementation)

### 1. 人民网爬虫 (People's Daily Spider)
本部分基于 Scrapy 框架开发，通过抓包分析，直接定位并使用 Python 的 `requests`/`Scrapy Request` 对人民网后台 `search-platform` 的 Ajax/API 接口进行抓取。程序构建 JSON 格式的 POST 请求载荷，直接记录 API 返回的 JSON 数据，提取每篇文章对应的 Title、URL、DisplayTime 等元数据。随后，爬虫遍历详情页 URL，利用 CSS 选择器（如 `#rm_txt_con`）提取正文内容，并进行清洗。针对日期过滤需求，程序对不符合预设时间范围（`SEARCH_START_DATE` 至 `SEARCH_END_DATE`）的文章进行自动剔除。最终，将去重后的结构化数据保存至 `data/people/` 目录下的 CSV 文件中。遇到网站限制时，爬虫通过随机等待 (Download Delay) 模拟人工行为。

### 2. BBC 新闻爬虫 (BBC News Spider)
本部分采用 Scrapy 框架与 `requests` 库混合开发的策略。针对 BBC 搜索页面存在的高级反爬虫（WAF 无限 302 重定向）机制，本模块重写了 `start_requests` 逻辑，利用 `requests` 库模拟浏览器指纹获取搜索列表页的 HTML 源码，并手动封装为 Scrapy Response 对象以绕过封锁。程序解析页面 DOM 结构提取文章链接、Title 等信息，进入详情页后利用 CSS 选择器（如 `div[data-component="text-block"]`）精准提取正文与发布时间 (`<time>`)。程序同样内置了严格的时间区间检测逻辑，自动过滤无效日期的文章，并将最终结果分类保存至 `data/bbc/` 目录下的 CSV 文件中。

---

## 🚀 快速开始 (Quick Start)

### 1. 环境准备
确保您的环境中有 Python 3.8+。
```bash
# 安装依赖
pip install -r requirements.txt
```

### 2. 配置 (Configuration)

#### 关键词设置
*   **人民网**: 编辑根目录下的 `keyword_list.txt`，每行一个关键词（中文）。
    ```text
    中国
    人工智能
    ```
*   **BBC**: 编辑根目录下的 `keyword_english.txt`，每行一个关键词（英文）。
    ```text
    China
    Artificial Intelligence
    ```

#### 爬虫设置 (`newsSpider/settings.py`)
您可以调整以下参数来控制抓取行为：
```python
# 搜索时间范围 (严格过滤)
SEARCH_START_DATE = "2025-11-07"
SEARCH_END_DATE = "2025-12-07"

# 最大抓取数量 (Total Limit)
MAX_TOTAL_ITEMS = 1000

# 抓取延迟 (秒)
DOWNLOAD_DELAY = 2
```

### 3. 运行爬虫 (Run)

**运行人民网爬虫**:
```bash
scrapy crawl people_search
```

**运行 BBC 爬虫**:
```bash
scrapy crawl bbc_search
```

---

## 📂 输出结果 (Output)

抓取结果会自动保存在 `data/` 目录下，并按来源分类：

*   `data/people/<关键词>.csv` - 人民网抓取数据
*   `data/bbc/<关键词>.csv` - BBC 抓取数据

**CSV 文件字段**:
*   `keyword`: 搜索关键词
*   `url`: 文章链接
*   `title`: 文章标题
*   `date`: 发布时间 (ISO 格式)
*   `content`: 正文内容

## 📝 常见问题 (FAQ)

*   **Q: 为什么 BBC 爬虫有时候会卡住？**
    *   A: BBC 的反爬策略比较严格。如果遇到卡顿，可能是被暂时封锁。爬虫内置了重试机制，但如果持续失败，建议稍增加 `DOWNLOAD_DELAY`。
*   **Q: 如何确认爬取了多少条数据？**
    *   A: 爬虫运行结束后，控制台会打印一行日志：`Execution Summary: Total items successfully scraped: X`。

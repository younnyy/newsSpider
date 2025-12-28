# Scrapy settings for newsSpider project

BOT_NAME = "newsSpider"

SPIDER_MODULES = ["newsSpider.spiders"]
NEWSPIDER_MODULE = "newsSpider.spiders"

# 爬虫责任身份标识
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

# 爬虫协议（Robots.txt）遵守规则

# 设置为 False 以便爬取即使被禁止的页面（请负责任地使用）
ROBOTSTXT_OBEY = False

# 配置 Scrapy 执行的最大并发请求数（默认：16）
CONCURRENT_REQUESTS = 16

# 配置同一网站的请求延迟（默认：0）
# Scrapy 默认会应用一个随机延迟：0.5 * DOWNLOAD_DELAY 到 1.5 * DOWNLOAD_DELAY 之间
# 这意味着如果设置为 5，实际等待时间会在 2.5s 到 7.5s 之间随机
DOWNLOAD_DELAY = 5
# 确保随机延迟开启（默认即为 True）
RANDOMIZE_DOWNLOAD_DELAY = True

# 禁用 Cookies（默认启用）
# 禁用有助于防止被服务器追踪爬虫行为
COOKIES_ENABLED = False

# 配置 Item Pipelines (数据管道)
# 数字越小，优先级越高
ITEM_PIPELINES = {
   "newsSpider.pipelines.PerKeywordCsvPipeline": 300,
}

# 设置默认值已弃用的设置，使用未来兼容的值
REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
FEED_EXPORT_ENCODING = "utf-8"

# --- 自定义设置 ---
# 时间格式: YYYY-MM-DD
# 注意: 如果遇到比 SEARCH_START_DATE 更早的日期，爬虫将停止该关键词的抓取
SEARCH_START_DATE = "2025-11-07"
SEARCH_END_DATE = "2025-12-07"

# 搜索关键词列表
# 搜索关键词列表
import os
KEYWORDS = []
keyword_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'keyword_english.txt')
if os.path.exists(keyword_path):
    with open(keyword_path, 'r', encoding='utf-8') as f:
        # 读取每一行，去除空白，过滤空行
        KEYWORDS = [line.strip() for line in f if line.strip()]

if not KEYWORDS:
    KEYWORDS = ["中国"] # 默认值


# 爬虫总抓取数量限制
# 设置为 0 表示无限制
MAX_TOTAL_ITEMS = 5000

# 相似度阈值（如果实现）或其他“微调”
SIMILARITY_THRESHOLD = 0.9

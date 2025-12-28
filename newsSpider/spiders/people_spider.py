import scrapy
import json
import os
import csv
from datetime import datetime
from newsSpider.items import PeopleNewsItem

from scrapy.exceptions import CloseSpider

from scrapy import signals

class PeopleSearchSpider(scrapy.Spider):
    name = "people_search"
    allowed_domains = ["people.cn", "people.com.cn"]
    # 我们发现的搜索 API 接口
    api_url = "http://search.people.cn/search-platform/front/search"

    @classmethod
    def from_crawler(cls, crawler, *args, **kwargs):
        spider = super(PeopleSearchSpider, cls).from_crawler(crawler, *args, **kwargs)
        crawler.signals.connect(spider.spider_closed, signal=signals.spider_closed)
        return spider

    def spider_closed(self, spider, reason):
        stats = spider.crawler.stats.get_stats()
        scraped_count = stats.get('item_scraped_count', 0)
        spider.logger.info(f"Spider closed: {reason}")
        spider.logger.info(f"Execution Summary: Total items successfully scraped: {scraped_count}")

    def __init__(self, *args, **kwargs):
        super(PeopleSearchSpider, self).__init__(*args, **kwargs)
        self.seen_urls = set()
        self.total_crawled = 0 # 全局计数器
        
    def open_spider(self, spider):
        """当 spider 开启时调用。加载已存在的 URL 以便去重。"""
        self.load_seen_urls()
        
    def load_seen_urls(self):
        """读取现有 CSV 文件来填充 seen_urls 集合。"""
        data_dir = os.path.join(os.getcwd(), 'data', 'people')
        if not os.path.exists(data_dir):
            return

        for filename in os.listdir(data_dir):
            if filename.endswith(".csv"):
                filepath = os.path.join(data_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        reader = csv.DictReader(f)
                        for row in reader:
                            if 'url' in row and row['url']:
                                self.seen_urls.add(row['url'])
                except Exception as e:
                    self.logger.error(f"Error reading {filename}: {e}")
        
        self.logger.info(f"已加载 {len(self.seen_urls)} 个现有 URL 用于去重。")

    def start_requests(self):
        keywords = self.settings.getlist('KEYWORDS')
        max_total = self.settings.getint('MAX_TOTAL_ITEMS', 100)
        
        for keyword in keywords:
            payload = {
                "key": keyword,
                "page": 1,
                "limit": 10,  # Batch size
                "hasTitle": True,
                "hasContent": True,
                "isBlur": True
            }
            yield scrapy.Request(
                url=self.api_url,
                method='POST',
                body=json.dumps(payload),
                headers={'Content-Type': 'application/json'},
                callback=self.parse,
                meta={'keyword': keyword, 'page': 1, 'max_total': max_total}
            )

    def parse(self, response):
        try:
            api_data = json.loads(response.text)
        except json.JSONDecodeError:
            self.logger.error("Failed to decode JSON response")
            return

        # API 结构通常是 root['data']['records']
        data_block = api_data.get('data', {})
        records = data_block.get('records', [])
        
        keyword = response.meta['keyword']
        page = response.meta['page']
        max_total = response.meta['max_total']
        
        self.logger.info(f"Keyword: {keyword} | Page: {page} | Found {len(records)} items")

        
        # 过滤起止日期（可选过滤逻辑）
        start_date_str = self.settings.get('SEARCH_START_DATE', '1970-01-01')
        end_date_str = self.settings.get('SEARCH_END_DATE', '2099-12-31')
        
        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
        except ValueError:
            self.logger.warning("Invalid date format in settings. Using defaults.")
            start_date = datetime(1970, 1, 1)
            end_date = datetime(2099, 12, 31)

        for record in records:
            # 检查全局最大抓取数量限制
            if max_total > 0 and self.total_crawled >= max_total:
                self.logger.info(f"已达到全局最大限制 ({max_total})，停止爬取。")
                raise CloseSpider(f"Total limit {max_total} reached.")

            url = record.get('url')
            title = record.get('title')
            display_time = record.get('displayTime') # Timestamp in ms

            if not url or url in self.seen_urls:
                continue
            
            # Date filter
            article_date = None
            if display_time:
                # API returns ms timestamp
                article_date = datetime.fromtimestamp(display_time / 1000.0)
                if not (start_date <= article_date <= end_date):
                    self.logger.debug(f"Skipping article {title} - Date {article_date} out of range")
                    continue
            else:
                 self.logger.debug("Skipping article - No displayTime")

            # 如果通过过滤，生成详情页请求
            # 我们传递 'record' 数据作为备份，如果详情页抓取失败或者需要部分数据
            item_data = {
                'keyword': keyword,
                'url': url,
                'title': title, # Will try to update from detail page
                'date': article_date.strftime('%Y-%m-%d %H:%M:%S') if article_date else ''
            }
            
            yield scrapy.Request(
                url=url,
                callback=self.parse_detail,
                meta={'item_data': item_data}
            )
            
            self.seen_urls.add(url) # Mark as seen
            self.total_crawled += 1

        # 翻页逻辑
        # 检查是否需要获取下一页
        total_pages = data_block.get('pages', 0)
        current = data_block.get('current', page)

        if current < total_pages:
            next_page = current + 1
            payload = {
                "key": keyword,
                "page": next_page,
                "limit": 10,
                "hasTitle": True,
                "hasContent": True,
                "isBlur": True
            }
            yield scrapy.Request(
                url=self.api_url,
                method='POST',
                body=json.dumps(payload),
                headers={'Content-Type': 'application/json'},
                callback=self.parse,
                meta={'keyword': keyword, 'page': next_page, 'max_total': max_total}
            )

    def parse_detail(self, response):
        item_data = response.meta['item_data']
        item = PeopleNewsItem()
        item['keyword'] = item_data['keyword']
        item['url'] = item_data['url']
        item['date'] = item_data['date']
        
        # 提取标题 (尝试 h1, 否则回退使用 API 标题)
        title_extracted = response.css('h1::text').get()
        if title_extracted:
            item['title'] = title_extracted.strip()
        else:
            item['title'] = item_data['title'] # 回退方案
            
        # 提取正文
        # 人民网文章通常在 #rm_txt_con 或 .rm_txt_con
        # 有时结构不同。尝试使用常见选择器。
        content_div = response.css('#rm_txt_con') or response.css('.rm_txt_con') or response.css('.show_text') or response.css('div.txt') or response.css('div.text_con') or response.css('div.con_text')
        
        if content_div:
            # Join all paragraph text
            content_text = ' '.join(content_div.css('p::text').getall())
            item['content'] = content_text.strip()
        else:
            # Fallback: try to just get main text or use empty
            item['content'] = "" 
            self.logger.warning(f"Could not extract content for {response.url}")

        yield item

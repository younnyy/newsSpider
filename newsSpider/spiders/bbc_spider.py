import scrapy
import os
import csv
from datetime import datetime
from newsSpider.items import PeopleNewsItem
from scrapy.exceptions import CloseSpider

from scrapy import signals

class BBCSearchSpider(scrapy.Spider):
    name = "bbc_search"
    allowed_domains = ["bbc.com", "bbc.co.uk"]
    base_url = "https://www.bbc.com/search"
    
    custom_settings = {
        'COOKIES_ENABLED': True,
        'DOWNLOAD_DELAY': 2,
    }

    @classmethod
    def from_crawler(cls, crawler, *args, **kwargs):
        spider = super(BBCSearchSpider, cls).from_crawler(crawler, *args, **kwargs)
        crawler.signals.connect(spider.spider_closed, signal=signals.spider_closed)
        return spider

    def spider_closed(self, spider, reason):
        stats = spider.crawler.stats.get_stats()
        scraped_count = stats.get('item_scraped_count', 0)
        spider.logger.info(f"Spider closed: {reason}")
        spider.logger.info(f"Execution Summary: Total items successfully scraped: {scraped_count}")

    def __init__(self, *args, **kwargs):
        super(BBCSearchSpider, self).__init__(*args, **kwargs)
        self.seen_urls = set()
        self.total_crawled = 0
        
    def open_spider(self, spider):
        self.load_seen_urls()
        
    def load_seen_urls(self):
        data_dir = os.path.join(os.getcwd(), 'data', 'bbc')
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
        
        self.logger.info(f"Loaded {len(self.seen_urls)} existing URLs for deduplication.")

    def start_requests(self):
        # Load English keywords
        keywords = []
        keyword_path = os.path.join(os.getcwd(), 'keyword_english.txt')
        if os.path.exists(keyword_path):
            with open(keyword_path, 'r', encoding='utf-8') as f:
                keywords = [line.strip() for line in f if line.strip()]
        
        if not keywords:
            self.logger.warning("No keywords found in keyword_english.txt")
            return

        import requests
        from scrapy.http import HtmlResponse
        
        max_total = self.settings.getint('MAX_TOTAL_ITEMS', 100)

        session = requests.Session()
        headers = {
            'User-Agent': self.settings.get('USER_AGENT'),
            'Accept': '*/*',
        }
        
        for keyword in keywords:
            # Check limit
            if max_total > 0 and self.total_crawled >= max_total:
                 break

            # Fetch page 1 with requests
            url = f"{self.base_url}?q={keyword}"
            try:
                self.logger.info(f"Fetching via requests: {url}")
                resp = session.get(url, headers=headers, timeout=15)
                
                if resp.status_code == 200:
                    # Manually create Scrapy Response
                    # Need a dummy request for meta to work
                    req = scrapy.Request(url=url, meta={
                        'keyword': keyword,
                        'page': 1,
                        'max_total': max_total
                    })
                    
                    scrapy_response = HtmlResponse(
                        url=resp.url,
                        body=resp.content,
                        encoding=resp.encoding or 'utf-8',
                        request=req
                    )
                    
                    # Call parse directly
                    # parse is a specific method, we can iterate its generator
                    for item_or_request in self.parse(scrapy_response):
                        yield item_or_request
                else:
                    self.logger.error(f"Failed to fetch {url}: {resp.status_code}")
                    
            except Exception as e:
                self.logger.error(f"Error fetching {url}: {e}")

    def parse(self, response):
        import json
        keyword = response.meta['keyword']
        page = response.meta['page']
        max_total = response.meta['max_total']
        
        # Check limit
        if max_total > 0 and self.total_crawled >= max_total:
             raise CloseSpider(f"Total limit {max_total} reached.")

        found_new_items = False
        
        # Try to parse Next.js hydration data
        next_data_script = response.css('script[id="__NEXT_DATA__"]::text').get()
        if next_data_script:
            try:
                data = json.loads(next_data_script)
                # Navigate JSON path: props -> pageProps -> cells -> ... -> results
                # Only guessing structure from experience with Next.js sites, need to allow fallback
                # BUT based on curl output, let's look for known keys or iterate recursively?
                # The curl output showed: "type":"searchPage"
                # Let's try to find the list of articles.
                pass 
                # Since we can't easily debug the JSON structure blindly, 
                # we will stick to CSS selectors but refining them, 
                # or try new selectors based on the curl output if CSS fails.
            except:
                pass

        # CSS Selectors: Updated based on curl output analysis if possible
        # but curl output was mainly JSON script.
        # Fallback to general robust CSS.
        
        # BBC search results are often in a list.
        # Try finding articles by common attributes
        articles = response.css('a[href*="/news/articles/"]') or response.css('div[data-component="card"] a')
        
        for link in articles:
            if max_total > 0 and self.total_crawled >= max_total:
                 raise CloseSpider(f"Total limit {max_total} reached.")

            url = link.attrib['href']
            # Handle relative URLs
            if url.startswith('/'):
                url = response.urljoin(url)
            
            if url in self.seen_urls:
                continue
                
            # Extract title
            title = link.css('h2::text').get() or link.css('span[role="text"]::text').get()
            if not title:
                # Try getting text of the link itself excluding children if needed
                title = "".join(link.css('::text').getall()).strip()
            
            if not title:
                continue

            item_data = {
                'keyword': keyword,
                'url': url,
                'title': title,
                'date': '' 
            }
            
            yield scrapy.Request(
                url=url,
                callback=self.parse_detail,
                meta={'item_data': item_data}
            )
            
            self.seen_urls.add(url)
            self.total_crawled += 1
            found_new_items = True

        # Pagination (Manual Requests Fetching for next pages?)
        # Since we are inside a loop in start_requests which expects generators...
        # If we need next page, we should probably fetch it here via requests too and recursively yield?
        # Or simplistic approach: just fetch page 1 for now as per "10 items" test.
        # But for full crawl, we need recursion.
        
        if found_new_items:
            next_page = page + 1
            next_url = f"{self.base_url}?q={keyword}&page={next_page}"
            
            # Recursive fetch via requests
            try:
                # Import requests if needed, but we should reuse session if possible. 
                # Since session is local to start_requests, we can't easily access it here without passing it.
                # For now, let's create new session/request, or just use Scrapy Request (risky).
                # Let's try yielding a Scrapy Request for page 2. 
                # If page 2 fails, we know we must fully switch to requests.
                
                yield scrapy.Request(
                    url=next_url,
                    callback=self.parse,
                    meta={'keyword': keyword, 'page': next_page, 'max_total': max_total}
                )
            except Exception as e:
                pass

    def parse_detail(self, response):
        item_data = response.meta['item_data']
        item = PeopleNewsItem() # Reusing the same Item class
        item['keyword'] = item_data['keyword']
        item['url'] = item_data['url']
        item['title'] = response.css('h1::text').get() or item_data['title']
        
        # Content Extraction
        # BBC articles usually in <article> tag
        # Text in div[data-component="text-block"]
        content_lines = response.css('div[data-component="text-block"]::text').getall()
        if not content_lines:
             # Fallback for other layouts
             content_lines = response.css('article p::text').getall()
             
        item['content'] = " ".join([line.strip() for line in content_lines if line.strip()])
        
        # Date Extraction
        # <time> tag is standard
        date_str = response.css('time::attr(datetime)').get()
        if date_str:
            item['date'] = date_str # ISO format usually
        else:
            item['date'] = item_data['date']
            
        # Date Filtering
        if item['date']:
            try:
                # Parse date from item (ISO format often contains Z)
                # BBC usually returns ISO strings like 2025-11-24T23:03:34.530Z
                article_date_str = item['date'].replace('Z', '+00:00')
                article_date = datetime.fromisoformat(article_date_str).replace(tzinfo=None) # Naive comparison
                
                # Get settings dates
                start_date_str = self.settings.get('SEARCH_START_DATE', '1970-01-01')
                end_date_str = self.settings.get('SEARCH_END_DATE', '2099-12-31')
                
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
                
                # Adjust end_date to end of day
                end_date = end_date.replace(hour=23, minute=59, second=59)

                if not (start_date <= article_date <= end_date):
                    self.logger.info(f"Skipping article {item['title']} - Date {article_date} out of range ({start_date} - {end_date})")
                    return # Skip this item matching logic
            except ValueError as e:
                self.logger.warning(f"Date parse error for {item['url']}: {e}")
                # If date parse fails, we might technically want to keep it or drop it.
                # Usually better to keep if unsure, or log warning.
                pass

        yield item

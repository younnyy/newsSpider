# 在这里定义 item pipelines
#
# 别忘了在 ITEM_PIPELINES 设置中添加你的 pipeline
# 参见: https://docs.scrapy.org/en/latest/topics/item-pipeline.html
import csv
import os
from itemadapter import ItemAdapter

class PerKeywordCsvPipeline:
    def __init__(self):
        self.files = {}
        self.exporters = {}
        self.data_dir = os.path.join(os.getcwd(), 'data')
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

    def process_item(self, item, spider):
        keyword = item.get('keyword')
        if not keyword:
            return item

        # Determine sub-folder based on spider name
        if spider.name == 'people_search':
            subdir = 'people'
        elif spider.name == 'bbc_search':
            subdir = 'bbc'
        else:
            subdir = 'other'

        data_dir = os.path.join(os.getcwd(), 'data', subdir)
        # Ensure directory exists
        if not os.path.exists(data_dir):
            os.makedirs(data_dir)
        
        # Clean keyword to be safe for filename (e.g. remove / or \)
        safe_keyword = keyword.replace('/', '_').replace('\\', '_')
        filename = f"{safe_keyword}.csv"
        filepath = os.path.join(data_dir, filename)
        
        # Check if file exists to write header
        file_exists = os.path.isfile(filepath)
        
        with open(filepath, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['keyword', 'title', 'date', 'url', 'content'])
            if not file_exists:
                writer.writeheader()
            
            # Construct row
            row = {
                'keyword': item.get('keyword'),
                'title': item.get('title'),
                'date': item.get('date'),
                'url': item.get('url'),
                'content': item.get('content')
            }
            writer.writerow(row)
            
        return item

    def close_spider(self, spider):
        for f in self.files.values():
            f.close()

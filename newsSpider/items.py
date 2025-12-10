import scrapy

class PeopleNewsItem(scrapy.Item):
    keyword = scrapy.Field()
    title = scrapy.Field()
    content = scrapy.Field()
    date = scrapy.Field()
    url = scrapy.Field()

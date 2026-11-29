from pipelines.scraper import ScrapingClient
from pipelines.constants import URL

client = ScrapingClient(URL)

links = client.get_links()

print(links.keys())

url = links["2019"]["Janeiro"]

content = client.download_data(url)

print(content[:80])
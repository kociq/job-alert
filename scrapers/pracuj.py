from urllib.parse import quote

from bs4 import BeautifulSoup

from scrapers.filters import is_excluded
from scrapers.fetch import fetch
from scrapers.fetch_description_pracuj import fetch_description

def scrape_pracuj(keywords, filters, seen, excluded):
    """Search pracuj.pl and return a dictionary list"""
    found = []
    found_urls = set() 

    for word in keywords:
        for job_filter in filters:
            job_type = job_filter["type"]
            url = f"https://www.pracuj.pl/praca/{quote(word)};kw{job_filter['link ending']}"

            print(f"pracuj.pl: '{word}' - {job_type}")
            response = fetch(url, delay=(1,2))
            if response is None:
                continue

            soup = BeautifulSoup(response.text, "html.parser")
            if soup.find(attrs={"data-test": "zero-offers-section"}):
                continue

            for link in soup.find_all("a", attrs={"data-test": "link-offer"}):
                offer_url = link.get("href")
                if not offer_url:
                    continue

                title = link.get("title") or link.get_text(strip=True)

                if offer_url in seen or offer_url in found_urls:
                    continue
                if is_excluded(title, excluded):
                    continue

                description = fetch_description(offer_url)
                if not description:
                    printf(f"No description for '{title}' - will retry next run")
                    continue

                found_urls.add(offer_url)
                found.append({
                    "title": title,
                    "url": offer_url,
                    "keyword": word,
                    "type": job_type,
                    "source": "Pracuj.pl",
                    "description": description,
                })

    return found
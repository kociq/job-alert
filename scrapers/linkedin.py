from urllib.parse import urlencode

from bs4 import BeautifulSoup

from scrapers.filters import is_excluded
from scrapers.fetch import fetch
from scrapers.fetch_description_linkedin import fetch_description

API_URL = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"

DELAY = (5, 10) # wait before every request
MAX_AGE_SECONDS = 7 * 24 * 3600 # show only offers from last 7 days
MAX_FAILURES_IN_ROW = 5 # stop after this number of failed requests

def scrape_linkedin(keywords, locations, seen, excluded):
    """Search job offers on Linkedin guest API and return a dictionary list"""
    found = []
    found_urls = set() # offers already seen in this run - same offers found under different keywords
    failures_in_row = 0

    for word in keywords:
        for location in locations:
            job_type = location["type"]

            parameters = {
                "keywords": word,
                "location": location["location"],
                "f_TPR": f"r{MAX_AGE_SECONDS}",
            }
            if location.get("remote"):
                parameters["f_WT"] = 2 # remote work filter
            if location.get("hybrid"):
                parameters["f_WT"] = 3 # hybrid work filter
            url = f"{API_URL}?{urlencode(parameters)}"

            print(f"Linkedin: '{word}' - {job_type}")
            response = fetch(url, delay=DELAY)

            if response is None:
                failures_in_row += 1
                if failures_in_row >= MAX_FAILURES_IN_ROW:
                    print("Linkedin blocks requests - stopping, try again later")

                    return found
                continue
            failures_in_row = 0

            soup = BeautifulSoup(response.text, "html.parser")
            for card in soup.find_all("li"):
                title_tag = card.find("h3", class_="base-search-card__title")
                link_tag = card.find("a", class_="base-card__full-link")
                if not (title_tag and link_tag):
                    continue

                title = title_tag.get_text(strip=True)
                offer_url = link_tag.get("href", "").split("?")[0]

                if offer_url in seen or offer_url in found_urls:
                    continue
                if is_excluded(title, excluded):
                    continue

                description = fetch_description(offer_url)
                if not description:
                    print(f"No description for '{title}' - will retry next run")
                    continue

                found_urls.add(offer_url)
                found.append({
                    "title": title,
                    "url": offer_url,
                    "keyword": word,
                    "type": job_type,
                    "source": "Linkedin",
                    "description": description,
                })

    return found
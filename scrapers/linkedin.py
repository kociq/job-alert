from urllib.parse import urlencode

from bs4 import BeautifulSoup

from scrapers.fetch import fetch
from scrapers.fetch_description_linkedin import fetch_description

API_URL = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"

DELAY = (5, 10) # wait before every request
MAX_AGE_SECONDS = 7 * 24 * 3600 # show only offers from last 7 days
MAX_FAILURES_IN_ROW = 5 # stop after this number of failed requests

def scrape_linkedin(keywords, locations):
    """Search job offers on Linkedin guest API and return a dictionary list"""
    found = []
    failures_in_row = 0

    for word in keywords:
        for location in locations:
            job_type = location["type"]

            parameters = {
                "keywords": word,
                "locations": location["location"],
                "f_TPR": f"r{MAX_AGE_SECONDS}",
            }
            if location.get("remote"):
                parameters["f_WT"] = 2 # remote work filter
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

                found.append({
                    "title": title_tag.get_text(strip=True),
                    "url": link_tag.get("href", "").split("?")[0],
                    "keyword": word,
                    "type": job_type,
                    "source": "Linkedin",
                    "description": fetch_description(link_tag.get("href", "").split("?")[0])
                })

    return found
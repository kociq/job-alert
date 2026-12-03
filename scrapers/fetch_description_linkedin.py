import re

from bs4 import BeautifulSoup

from scrapers.fetch import fetch

JOB_DETAIL_API = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"

def get_job_id(url):
    """Return job ID from Linkedin job URL"""
    base = url.split("?")[0].rstrip("/")
    match = re.search(r"(\d+)$", base)
    if match is None:
        return None
    return match.group(1)

def fetch_description(url):
    """Return Linkedin job description as text or None"""
    job_id = get_job_id(url)
    if job_id is None:
        return None

    response = fetch(JOB_DETAIL_API.format(job_id=job_id), delay=(2, 4))
    if response is None:
        return None

    soup = BeautifulSoup(response.text, "html.parser")
    block = soup.select_one(".show-more-less-html__markup")
    if block is None:
        return None

    text = block.get_text(separator="\n", strip=True)
    return text or None
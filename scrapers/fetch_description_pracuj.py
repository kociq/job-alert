import json
import re

from scrapers.fetch import fetch

SECTION_LABELS = {
    "about-project": "O projekcie",
    "responsibilities": "Obowiązki",
    "requirements-expected": "Wymagania",
    "requirements-optional": "Mile widziane",
    "technologies-expected": "Technologie",
}

def extract_next_data(html):
    """Return json from __NEXT_DATA__ as a dict or None"""
    match = re.search(
        r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>',
        html,
        re.DOTALL,
    )
    if match is None:
        return None

    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError:
        return None

def fetch_description(url):
    """Return job description as plain text or None"""
    response = fetch(url, delay=(1, 2))
    if response is None:
        return None

    data = extract_next_data(response.text)
    if data is None:
        return None

    queries = (
        data.get("props", {})
        .get("pageProps", {})
        .get("dehydratedState", {})
        .get("queries", [])
    )

    offer = None
    for query in queries:
        key = query.get("queryKey") or []
        if key and key[0] == "jobOffer":
            offer = query.get("state", {}).get("data")
            break

    if not offer:
        return None

    parts = []
    for section in offer.get("textSections", []):
        label = SECTION_LABELS.get(section.get("sectionType"))
        elements = section.get("textElements")
        if label and elements:
            parts.append(label + ":\n" + "\n".join(elements))

    return "\n\n".join(parts) or None
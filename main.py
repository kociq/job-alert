import argparse
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from check_relevance import check_relevance
from scrapers.filters import is_excluded, load_excluded
from notifier import send_to_discord
from scrapers.linkedin import scrape_linkedin
from scrapers.pracuj import scrape_pracuj

BASE_DIR = Path(__file__).parent
PROFILES_DIR = BASE_DIR / "profiles"
MAX_LLM_FAILURES_IN_ROW = 5

def load_keywords(path):
    """Load keywords from keywords.txt file"""
    keywords =[]
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            keywords.append(line)
    return keywords

def load_locations(path):
    """Load locations from config.json. Return two lists: filters for Pracuj.pl and for Linkedin"""
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"Error in file {path}: {e}")

    locations = config.get("locations", [])
    if not locations:
        sys.exit(f"Missing 'locations' list in file {path}")

    pracuj_filters = []
    linkedin_filters = []
    for location in locations:
        if "pracuj" in location: # skip pracuj.pl if it's not included in location
            pracuj_filters.append({"type": location["name"], "link ending": location["pracuj"]})
        if "linkedin" in location: # skip linkedin if it's not included in location
            linkedin_filters.append({"type": location["name"], 
            "location": location["linkedin"], 
            "remote": location.get("remote", False),
            "hybrid": location.get("hybrid", False),
            })

    return pracuj_filters, linkedin_filters

def load_seen(path):
    """Load links to already seen offers"""
    if not path.exists():
        return set()
    try:
        return set(json.loads(path.read_text(encoding="utf-8")))
    except json.JSONDecodeError:
        return set()   

def save_seen(path, seen):
    path.write_text(
        json.dumps(sorted(seen), indent=4, ensure_ascii=False),
        encoding="utf-8",
    )

def parse_args():
    """Read the job profile typed in the terminal after `python3 main.py`"""
    parser = argparse.ArgumentParser(
        description="Searches job offers and sends new ones to Discord"
    )
    parser.add_argument("profile", help="folder name in profiles/")
    return parser.parse_args()

def main():
    args = parse_args()
    load_dotenv(BASE_DIR / ".env")

    # keywords and seen offers depend on the chosen profile
    profile_dir = PROFILES_DIR / args.profile
    keywords_file = profile_dir / "keywords.txt"
    config_file = profile_dir / "config.json"
    seen_file = profile_dir / "seen_offers.json"
    exclude_file = profile_dir / "exclude.txt"
    guidelines_file = profile_dir/ "guidelines.txt"

    for required in (keywords_file, config_file, guidelines_file):
        if not required.exists():
            sys.exit(f"Missing {required}")

    env_name = "DISCORD_WEBHOOK_" + args.profile.upper().replace("-", "_")
    webhook_url = os.getenv(env_name)
    if not webhook_url:
        sys.exit(f"Missing {env_name} in .env")

    if not os.getenv("AI_MODEL_URL"):
        sys.exit("missing AI_MODEL_URL in .env")

    keywords = load_keywords(keywords_file)
    excluded = load_excluded(exclude_file)
    pracuj_filters, linkedin_filters = load_locations(config_file)
    seen = load_seen(seen_file)
    
    all_offers = scrape_pracuj(keywords, pracuj_filters, seen, excluded)
    all_offers += scrape_linkedin(keywords, linkedin_filters, seen, excluded)
    print(f"\nFound {len(all_offers)} offers")

    sent = 0
    llm_failures_in_row = 0
    try:
        for offer in all_offers:
            if offer["url"] in seen:
                continue

            seen.add(offer["url"]) #add every seen url to seen

            if is_excluded(offer["title"], excluded):
                continue

            relevant = check_relevance(offer["title"] + "\n\n" + offer["description"], args.profile)

            if relevant is None:
                # LLM error
                seen.discard(url)
                llm_failures_in_row += 1
                if llm_failures_in_row >= MAX_LLM_FAILURES_IN_ROW:
                    print("LLM keeps failing - stopping")
                    break
                continue
            llm_failures_in_row = 0

            if not relevant:
                print(f"Offer '{offer["title"]}' is not relevant to the profile '{args.profile}'")
                continue

            ok = send_to_discord(
                webhook_url=webhook_url,
                title=offer["title"],
                url=offer["url"],
                keyword=offer["keyword"],
                job_type=offer["type"],
                source=offer["source"],
            )
            if ok:
                sent += 1
                time.sleep(1)
            else:
                seen.discard(offer["url"]) #try this offer again next time if sending failes
    finally:
        save_seen(seen_file, seen) #save even if errors occur

    print(f"Sent {sent} new offers")

if __name__ == "__main__":
    main()

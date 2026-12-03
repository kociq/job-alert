import random
import time

import requests

HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}

def fetch(url, delay=(1, 2), max_attempts=5):
    """GET with pauses after every request.
    On error 429 wait longer and retry.
    Return response or None if request failed."""
    
    for attempt in range(1, max_attempts + 1):
        time.sleep(random.uniform(*delay)) # always pause after a request

        try:
            response = requests.get(url, headers=HEADERS, timeout=10)
        except requests.RequestException as e:
            print(f" connection error: {e}")
            return None

        if response.status_code == 200:
            return response

        if response.status_code == 429:
            wait = 30 * attempt
            retry_after = response.headers.get("Retry-After", "")
            if retry_after.isdigit():
                wait = int(retry_after)
            wait = min(wait, 120)
            print(f" 429 - too many requests, waiting {wait}s (attempt {attempt}/{max_attempts})")
            if attempt == max_attempts:
                break
            time.sleep(wait)
            continue

        print(f" HTTP error {response.status_code}")
        return None

    return None
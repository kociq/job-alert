import os
from functools import lru_cache
from pathlib import Path

import requests

BASE_DIR = Path(__file__).parent
MAX_TEXT_CHARS = 4000

@lru_cache(maxsize=None)
def load_guidelines(profile):
    """Read guidelines.txt for the profile and cache the result"""
    path = BASE_DIR / "profiles" / profile / "guidelines.txt"
    return path.read_text(encoding="utf-8").strip()

def parse_answer(answer):
    """Turn LLM's answer into true / false / none"""
    answer = answer.strip().lower().lstrip("*\"'`_")
    if answer.startswith("not relevant"):
        return False
    if answer.startswith("relevant"):
        return True
    return None

def check_relevance(text, profile):
    """Check if job offer is relevant to the profile"""
    guidelines = load_guidelines(profile)

    payload = {
        "messages": [
            {"role": "system", "content": guidelines},
            {"role": "user", "content": text[:MAX_TEXT_CHARS]}
        ],
        "max_tokens": 20,
        "temperature": 0
    }
    try:
        response = requests.post(os.getenv("AI_MODEL_URL"), json=payload, timeout=120)
        response.raise_for_status()
        answer = response.json()["choices"][0]["message"]["content"]
    except (requests.RequestException, KeyError, IndexError, ValueError) as e:
        print(f"Communication error: {e}")
        return None

    result = parse_answer(answer)
    if result is None:
        print(f"Incorrect response: {answer!r}")
    return result
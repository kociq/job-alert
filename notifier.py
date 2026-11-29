import requests

def send_to_discord(webhook_url, title, url, keyword, job_type, source):
    """Send message to webhook. Return true if sent successfully."""
    message = (
        "Nowa oferta pracy!!! ദ്ദി(˵ •̀ ᴗ - ˵ ) ✧\n"
        f"Stanowisko: {title}\n"
        f"Źródło: {source}\n"
        f"Lokalizacja: {job_type}\n"
        f"Keyword: {keyword}\n"
        f"Link: {url}"
    )
    payload = {"content": message}

    try:
        response = requests.post(webhook_url, json=payload, timeout=10)
    except requests.RequestException as e:
        print(f"Discord connection error: {e}")
        return False

    if response.status_code in (200, 204):
        print(f"Sent to Discord: {title}")
        return True

    print(f"Discord returned error {response.status_code}")
    return False
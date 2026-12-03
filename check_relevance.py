import os
import requests

def check_relevance(text, profile):
    """Check if job offer is relevant to the profile"""
    guidelines_path = os.path.join('profiles', profile, 'guidelines.txt')

    try:
        with open(guidelines_path, 'r', encoding='utf-8') as f:
            guidelines = f.read().strip()
    except Exception as e:
        print(f"Error reading guidelines: {e}")
        return False

    full_prompt = f"{guidelines}\n\n{text}"

    model_url= os.getenv("AI_MODEL_URL")
    payload = {
        "messages": [
            {"role": "system", "content": guidelines},
            {"role": "user", "content": text}
        ],
        "max_tokens": 10,
        "temperature": 0
    }
    try:
        response = requests.post(model_url, json=payload, timeout=120)
        response.raise_for_status()
        result = response.json()["choices"][0]["message"]["content"].strip().lower()

        if result.lower() in ["relevant", "not relevant"]:
            return result.lower() == "relevant"
        else:
            print(f"Incorrect response: {result}")
            return False
    except requests.RequestException as e:
        print(f"Communication error: {e}")
        return False
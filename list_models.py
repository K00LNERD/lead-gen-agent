import os
import requests
from dotenv import load_dotenv

load_dotenv()

def list_models():
    api_key = os.getenv("GEMINI_API_KEY")
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
    response = requests.get(url)
    print("Status:", response.status_code)
    if response.status_code == 200:
        models = response.json().get("models", [])
        for m in models:
            print(f"- {m['name']} (supports: {m.get('supportedGenerationMethods')})")
    else:
        print(response.text)

if __name__ == "__main__":
    list_models()

from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

app = Flask(__name__)
CORS(app)

# Scrape a single URL and return clean text
def fetch_website_text(url):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/117.0.0.0 Safari/537.36"
    }
    try:
        r = requests.get(url, headers=headers, timeout=15)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        for s in soup(["script", "style", "header", "footer", "nav", "form"]):
            s.extract()
        text = soup.get_text(separator=" ", strip=True)
        return text[:4000]  # limit text to 4000 chars
    except Exception as e:
        print(f"⚠ Failed to fetch {url}: {e}")
        return ""

# Call Gemini API
def call_gemini(prompt):
    import json
    headers = {
        "Authorization": f"Bearer {GEMINI_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "prompt": prompt,
        "max_output_tokens": 300
    }
    url = "https://api.gemini.openai.com/v1/engines/text-bison-001/completions"
    r = requests.post(url, headers=headers, json=data, timeout=30)
    r.raise_for_status()
    return r.json()["completions"][0]["output_text"]

@app.post("/api/chat")
def chat():
    try:
        query = request.json.get("query", "").strip()
        url = request.json.get("url", "").strip() or "https://canaraengineering.in/"

        if not query:
            return jsonify({"answer": "Please ask a question."})

        website_text = fetch_website_text(url)

        system_instruction = (
            "You are an assistant that ONLY answers questions about the provided website. "
            "Use ONLY the content from the website. If information is missing, "
            "say 'I couldn't find that on the website.'"
        )
        prompt = f"{system_instruction}\n\nWebsite content:\n{website_text}\n\nUser question: {query}\n\nAnswer:"

        answer = call_gemini(prompt)
        return jsonify({"answer": answer.strip()})

    except Exception as e:
        print("Error:", e)
        return jsonify({"answer": "⚠ Server error occurred. Try again later."})

@app.get("/health")
def health():
    return jsonify({"ok": True})

if __name__ == "__main__":
    PORT = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=PORT, debug=True)

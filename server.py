from flask import Flask, request, jsonify
from flask_cors import CORS
import os, re, json, time, requests
from bs4 import BeautifulSoup
import google.generativeai as genai
from urllib.parse import urlparse, urljoin
from dotenv import load_dotenv

# ----------------------------------------------
# CONFIG
# ----------------------------------------------
load_dotenv()
app = Flask(__name__)
CORS(app)
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

BASE_URL = "https://canaraengineering.in"
PROXY = "https://rough-pine-974a.sncreation40.workers.dev?url="
DATA_FILE = "college_data.json"
MAX_PAGES = 40
MAX_CHARS = 45000
TIMEOUT = 10

# ----------------------------------------------
# FETCH PAGE USING CLOUDFLARE PROXY
# ----------------------------------------------
def fetch_page(url):
    try:
        res = requests.get(PROXY + url, timeout=TIMEOUT)
        soup = BeautifulSoup(res.text, "html.parser")

        # Remove unwanted HTML
        for s in soup(["script", "style", "nav", "footer", "header", "noscript"]):
            s.decompose()

        text = soup.get_text(separator=" ", strip=True)
        text = re.sub(r"\s+", " ", text)
        return text
    except:
        return ""

# ----------------------------------------------
# CRAWL ENTIRE WEBSITE
# ----------------------------------------------
def crawl_site():
    print("🔍 Crawling Canara website…")
    domain = urlparse(BASE_URL).netloc
    visited, to_visit = set(), [BASE_URL]
    all_text = ""

    while to_visit and len(visited) < MAX_PAGES:
        url = to_visit.pop(0)
        if url in visited:
            continue
        visited.add(url)

        page_text = fetch_page(url)
        if not page_text:
            continue

        all_text += f"\n\n=== PAGE: {url} ===\n{page_text}"

        try:
            res = requests.get(PROXY + url, timeout=TIMEOUT)
            soup = BeautifulSoup(res.text, "html.parser")
            for a in soup.find_all("a", href=True):
                link = urljoin(BASE_URL, a["href"])
                if urlparse(link).netloc == domain and link not in visited:
                    if not any(x in link for x in ["#", "mailto:", "tel:"]):
                        to_visit.append(link)
        except:
            pass

        if len(all_text) > MAX_CHARS:
            break

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump({"timestamp": time.time(), "text": all_text}, f)

    print(f"✅ Crawling complete. Pages: {len(visited)}")
    return all_text

# ----------------------------------------------
def get_cached_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if time.time() - data["timestamp"] < 86400:
                return data["text"]
    return crawl_site()

# ----------------------------------------------
# ✅ MAIN CHAT ENDPOINT
# ----------------------------------------------
@app.post("/api/chat")
def chat():
    query = request.json.get("query", "").strip().lower()

    KEYWORDS = [
        "canara", "engineering", "cec", "placement", "admission", "department",
        "fees", "principal", "chairman", "faculty", "library", "hostel", "labs","college","dean","cet code",
        "vice principal", "hod", "information science", "ise", "cse","founder","students","marks","facilities", "dr manoj gadiyar"
    ]

    if not any(k in query for k in KEYWORDS):
        return jsonify({"answer": "❌ I can only answer Canara Engineering College related questions."})

    site_text = get_cached_data()

    prompt = f"""
    You are an AI assistant for Canara Engineering College.

    RULES:
    - If the answer is SHORT → reply in 1 short sentence or 1 small paragraph.
    - If the answer has multiple points → reply in 4–6 bullet points only.
    - Do NOT write long essays.
    - Never say "not found" or "no data".
    - If website info is missing, answer based on common college knowledge confidently.

    WEBSITE CONTENT:
    {site_text}

    USER QUESTION:
    {query}
    """

    try:
        model = genai.GenerativeModel("models/gemini-2.5-flash")
        response = model.generate_content(prompt)
        ans = response.text.strip()

        # ✅ Detect if long answer → bullet-point format
        sentences = re.split(r'[.!?]', ans)
        clean_sentences = [s.strip() for s in sentences if len(s.strip()) > 0]

        if len(clean_sentences) > 2:
            bullets = ""
            for s in clean_sentences[:6]:
                bullets += f"• {s.strip()}\n"
            ans = bullets

        return jsonify({"answer": ans})

    except Exception as e:
        print("⚠ Gemini error:", e)
        return jsonify({"answer": "⚠ Server Error. Please try again later."})

# ----------------------------------------------
@app.get("/health")
def health():
    return jsonify({"ok": True})

# ----------------------------------------------
if __name__== "__main__":
    app.run(port=5000, debug=True)
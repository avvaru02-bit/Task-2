import os, requests
from flask import Flask, request, jsonify
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("AIzaSyCDcBS6nw9LqTzmtUKBEhxzfKl1kPUEC9Y")
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
BASE = "https://generativelanguage.googleapis.com/v1beta/models"

app = Flask(__name__)


def call_gemini(prompt: str):
    if not API_KEY:
        return None, 500, "Missing GEMINI_API_KEY"
    url = f"{BASE}/{MODEL}:generateContent"
    headers = {"Content-Type": "application/json", "x-goog-api-key": API_KEY}
    body = {"contents": [{"parts": [{"text": prompt}]}]}
    try:
        resp = requests.post(url, headers=headers, json=body, timeout=30)
    except requests.exceptions.Timeout:
        return None, 504, "Timeout contacting Gemini"
    except requests.RequestException as e:
        return None, 502, f"Network error: {e}"
    if resp.status_code >= 400:
        return None, resp.status_code, resp.json()
    data = resp.json()
    # typical place the text appears:
    text = (
        data.get("candidates", [{}])[0]
        .get("content", {})
        .get("parts", [{}])[0]
        .get("text")
    )
    return text or "", 200, None

@app.post("/ask")
def ask():
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 400
    prompt = (request.get_json() or {}).get("prompt", "").strip()
    if not prompt:
        return jsonify({"error": "Field 'prompt' is required"}), 400
    text, code, err = call_gemini(prompt)
    if code != 200:
        return jsonify({"error": "Gemini error", "detail": err}), code
    return jsonify({"answer": text})

@app.get("/")
def home():
    return jsonify({"status": "ok", "try": ["/ask"]})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)

from flask import Flask, render_template, request, jsonify

from scraper import scrape, ScrapeError
from nlp_utils import analyze

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/extract", methods=["POST"])
def extract():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()

    if not url:
        return jsonify({"error": "Please enter a URL."}), 400
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    try:
        page = scrape(url)
    except ScrapeError as e:
        return jsonify({"error": str(e)}), 400

    result = analyze(page["text"])
    return jsonify({
        "page": {
            "url": page["url"],
            "title": page["title"],
            "description": page["description"],
            "links": page["links"],
            "images": page["images"],
            "preview": page["text"][:1500],
        },
        **result,
    })


if __name__ == "__main__":
    app.run(debug=True)
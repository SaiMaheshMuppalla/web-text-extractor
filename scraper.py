import ipaddress
import socket
from urllib.parse import urlparse, urljoin

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; NLPWebExtractor/1.0)"}
MAX_BYTES = 2_000_000
MAX_REDIRECTS = 3


class ScrapeError(Exception):
    pass


def _check_url_safe(url: str) -> None:
    """Only allow http(s) URLs that point to public IP addresses (blocks SSRF)."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ScrapeError("Please enter a valid http:// or https:// URL.")
    try:
        infos = socket.getaddrinfo(parsed.hostname, None)
    except socket.gaierror:
        raise ScrapeError("Could not resolve that domain.")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global:
            raise ScrapeError("That address is not allowed.")


def _download(url: str) -> requests.Response:
    for _ in range(MAX_REDIRECTS + 1):
        _check_url_safe(url)
        try:
            resp = requests.get(
                url, headers=HEADERS, timeout=10, stream=True, allow_redirects=False
            )
        except requests.RequestException:
            raise ScrapeError("Could not fetch the page (timeout or connection error).")

        if resp.is_redirect or resp.status_code in (301, 302, 303, 307, 308):
            url = urljoin(url, resp.headers.get("Location", ""))
            continue
        if resp.status_code != 200:
            raise ScrapeError(f"The site returned status {resp.status_code}.")
        if "text/html" not in resp.headers.get("Content-Type", ""):
            raise ScrapeError("That URL is not an HTML page.")

        content = resp.raw.read(MAX_BYTES, decode_content=True)
        resp._content = content
        return resp
    raise ScrapeError("Too many redirects.")


def scrape(url: str) -> dict:
    resp = _download(url)
    soup = BeautifulSoup(resp.content, "lxml")

    title = soup.title.get_text(strip=True) if soup.title else "(no title)"
    meta = soup.find("meta", attrs={"name": "description"})
    description = meta.get("content", "").strip() if meta else ""

    links = len(soup.find_all("a", href=True))
    images = len(soup.find_all("img"))

    # Remove noisy elements before extracting text
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "aside", "form"]):
        tag.decompose()

    parts = [
        el.get_text(" ", strip=True)
        for el in soup.find_all(["h1", "h2", "h3", "p", "li"])
    ]
    text = "\n".join(p for p in parts if len(p.split()) >= 3)

    if not text.strip():
        raise ScrapeError("No readable text found on that page.")

    return {
        "url": url,
        "title": title,
        "description": description,
        "text": text,
        "links": links,
        "images": images,
    }
"""Test: can we read the price from a Flipkart product page?"""
import json
import sys

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/131.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-IN,en;q=0.9",
}


def find_product(data):
    """Search the page's structured data for a product with a price."""
    if isinstance(data, list):
        for item in data:
            found = find_product(item)
            if found:
                return found
    elif isinstance(data, dict):
        offers = data.get("offers")
        if isinstance(offers, list) and offers:
            offers = offers[0]
        if isinstance(offers, dict) and offers.get("price"):
            return data.get("name", "Unknown product"), offers["price"]
        return find_product(data.get("@graph", []))
    return None


def read_price(html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            found = find_product(json.loads(tag.string or ""))
        except json.JSONDecodeError:
            continue
        if found:
            return found
    return None


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else input("Paste product link: ")
    try:
        r = requests.get(url.strip(), headers=HEADERS, timeout=30)
    except requests.RequestException as e:
        sys.exit(f"FAILED: could not connect ({e})")

    print("Status code:", r.status_code)
    if r.status_code != 200:
        sys.exit("FAILED: Flipkart refused the request (likely blocked).")

    result = read_price(r.text)
    if not result:
        with open("page.html", "w", encoding="utf-8") as f:
            f.write(r.text)
        sys.exit("FAILED: page loaded but no price found. Saved page.html.")

    name, price = result
    print("SUCCESS")
    print("Product:", name)
    print("Price: Rs.", price)


if __name__ == "__main__":
    main()

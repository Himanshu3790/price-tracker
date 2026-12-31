"""Check each product, record the price, send WhatsApp when it drops."""
import csv
import os
import sys
from datetime import datetime, timedelta, timezone

import requests

from test_price import HEADERS, read_price

IST = timezone(timedelta(hours=5, minutes=30))


def send_whatsapp(text):
    r = requests.get(
        "https://api.callmebot.com/whatsapp.php",
        params={"phone": os.environ["WA_PHONE"], "apikey": os.environ["WA_APIKEY"],
                "text": text},
        timeout=60,
    )
    print("CallMeBot reply:", r.status_code)
    r.raise_for_status()


def last_prices():
    if not os.path.exists("prices.csv"):
        return {}
    with open("prices.csv", newline="", encoding="utf-8") as f:
        return {row["url"]: float(row["price"]) for row in csv.DictReader(f)}


def check(url, old):
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    result = read_price(r.text)
    if not result:
        raise ValueError("no price found")
    name, price = result[0], float(str(result[1]).replace(",", ""))

    # Alert first: if sending fails, nothing is saved and the next run retries.
    if old is not None and price < old:
        send_whatsapp(f"Price drop: {name}\nRs. {old:g} -> Rs. {price:g}\n{url}")

    new_file = not os.path.exists("prices.csv")
    with open("prices.csv", "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["time", "url", "name", "price"])
        writer.writerow([datetime.now(IST).strftime("%Y-%m-%d %H:%M"), url, name, f"{price:g}"])
    print(name, price)


def main():
    if os.environ.get("SEND_TEST") == "true":
        send_whatsapp("Test message from your price tracker")
        return
    with open("products.txt", encoding="utf-8") as f:
        urls = [line.strip() for line in f if line.strip().startswith("http")]
    if not urls:
        sys.exit("Add at least one link to products.txt")
    old = last_prices()
    failed = 0
    for url in urls:
        try:
            check(url, old.get(url))
        except Exception as e:
            failed += 1
            # Print only the error type, so secrets never reach the public log.
            print("FAILED:", url, type(e).__name__)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

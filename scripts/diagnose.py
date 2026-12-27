"""Show exactly what the sandbox answers to one re-attempt write. It books a real sandbox slot.

Run: python -m scripts.diagnose AWB
"""
import getpass
import sys

import httpx

from app.agent import open_dates

BASE = "https://d2fx6o52qv8n2b.cloudfront.net"
awb = sys.argv[1]
key = getpass.getpass("TMS API key (hidden): ").strip()
http = httpx.Client(base_url=BASE, headers={"Authorization": f"Bearer {key}"}, timeout=20)
day = open_dates()[-1].isoformat()


def show(title, response):
    print(f"\n=== {title}: HTTP {response.status_code}\n{response.text[:700]}")


show("shipment before", http.get(f"/v1/shipments/{awb}"))
for attempt in range(1, 4):
    response = http.post(f"/v1/shipments/{awb}/reattempt",
                         json={"date": day, "slot": "evening", "note": "diagnose"},
                         headers={"Idempotency-Key": f"diagnose-{awb}-{day}"})
    show(f"write, try {attempt}", response)
    if response.status_code < 500:
        break
show("shipment after", http.get(f"/v1/shipments/{awb}"))

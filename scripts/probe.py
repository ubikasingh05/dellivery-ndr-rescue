"""Print the shape of real sandbox responses. Run: python -m scripts.probe"""
import json

import httpx

from app.tms import TMSClient

BASE = "https://d2fx6o52qv8n2b.cloudfront.net"


def show(title, data):
    print(f"\n=== {title}\n{json.dumps(data, indent=2, ensure_ascii=False)[:1500]}")


created = httpx.post(f"{BASE}/v1/sandbox/tenants", json={"name": "probe"}, timeout=20)
show("create tenant", created.json())
key = input("\nPaste the API key from above: ").strip()
tms = TMSClient(BASE, key)
page = tms.list_ndr(per_page=2)
show("list NDR", page)
awb = next(v for v in page.values() if isinstance(v, list))[0]["awb"]
show("one NDR by awb", tms.ndr_for(awb))
show("shipment", tms.shipment(awb))
show("good pincode", tms.pincode("400013"))

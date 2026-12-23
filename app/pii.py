"""Mask PII before text reaches logs or an LLM.

Covers phone numbers and emails only. Names and addresses still need masking
from the shipment's own fields (TODO).
"""
import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
# Indian mobile: optional +91, then 10 digits starting 6-9, spaces or dashes allowed.
PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")


def mask(text: str) -> str:
    return PHONE.sub("[PHONE]", EMAIL.sub("[EMAIL]", text))

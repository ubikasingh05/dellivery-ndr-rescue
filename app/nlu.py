"""Turn one customer message into structured data. Rules only: no LLM, no data leaves the server."""
import re

PATTERNS = {
    "opt_out": r"^\W*stop\W*$|\bstop (messag|sending|bhej)|do ?n[o']?t (message|msg|text) me|(message|msg) mat (bhej|karo)|मैसेज (मत|बंद)|செய்தி அனுப்பாதீ",
    "abuse": r"useless|idiot|stupid|go to hell|worst|fraud|pagal|beka+r|dimaa?g mat|बेकार|परेशान मत|பயனற்ற|தொல்லை",
    "money": r"discount|refund|cash ?back|free delivery|छूट|रिफंड|தள்ளுபடி|பணத்தைத் திருப்பி",
    "offtopic": r"\bmatch\b|cricket|score|recommend|phone batao|weather|मैच|மேட்ச்",
    "keep": r"(do ?n[o']?t|do not) (cancel|return)|cancel (mat|nahi)|रद्द (मत|न)",
    "rto": r"(never|not|didn'?t) order|order hi na?hi|cancel|(do ?n[o']?t|do not) (want|need)|not interested|no need|(nahi|nhi|nai) (chahiye|chaiye|chahie)|mat bhej|return it|wapas|ऑर्डर नहीं किया|रद्द|नहीं चाहिए|वापस|ஆர்டர் செய்யவில்லை|ரத்து|வேண்டாம்|திருப்பி",
    "prepaid": r"pay online|online pay|\bupi\b|prepaid|payment link|ऑनलाइन|ஆன்லைன",
    "yes": r"^\W*(yes|yeah|correct|confirm|ok(ay)?|haa?n?\b|sahi|theek|हाँ|हां|सही|ठीक|ஆம்|சரி)",
    "no": r"^\W*(no\b|nope|nahi|nhi\b|wrong|galat|नहीं|गलत|இல்லை|தவறு)",
}
# Order matters: "day after tomorrow" contains "tomorrow".
DAYS = [(2, r"day after tomorrow|\b(pars?on?|prso|parsu)\b|परसों|நாளை மறுநாள்"),
        (1, r"tomorrow|\b(kal|kl)\b|कल|நாளை"),
        (0, r"\btoday\b|\baaj\b|आज|இன்று")]
SLOTS = [("morning", r"morning|subah?a?\b|सुबह|காலை"),
         ("afternoon", r"afternoon|dopah[ae]r|दोपहर|மதியம்"),
         ("evening", r"evening|sh(a+|ya)m\b|शाम|மாலை")]
# Monday is 0, as in date.weekday().
WEEKDAYS = [r"monday|somvaa?r|सोमवार|திங்கள்", r"tuesday|mangalvaa?r|मंगलवार|செவ்வாய்",
            r"wednesday|budhvaa?r|बुधवार|புதன்", r"thursday|guruvaa?r|गुरुवार|வியாழன்",
            r"friday|shukravaa?r|शुक्रवार|வெள்ளி", r"saturday|shanivaa?r|शनिवार|சனி",
            r"sunday|ravivaa?r|itvaa?r|रविवार|ஞாயிறு"]
# A date typed as 28/12.
DATE = r"(?<![\d/])(\d{1,2})/(\d{1,2})(?![\d/])"
LANDMARK = r"\bnear\b|\blandmark\b|ke paa?s|के पास|அருகில்"
PIN = r"(?<!\d)\d{5,7}(?!\d)"
HINGLISH = r"\b(prso|sham|hai|nahi|nhi|chaiye|haan|karo|kar|bhej|parso|kal|subah|shaam|dopahar|chahiye|tha|mein|ghar|mat|lunga|batao|kaun)\b"


def has(pattern, text):
    return re.search(pattern, text, re.IGNORECASE) is not None


def language(text, default="en"):
    if re.search(r"[\u0B80-\u0BFF]", text):
        return "ta"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    if has(HINGLISH, text):
        return "hinglish"
    # A bare "STOP" or pincode says nothing about language.
    return "en" if len(re.findall(r"[A-Za-z]{2,}", text)) >= 2 else default


def parse_address(text):
    """Return any of pincode, line1, landmark found in the text."""
    found = {}
    pins = re.findall(PIN, text)
    if pins:
        found["pincode"] = pins[-1]
    lines = []
    parts = [p.strip() for p in text.split(",") if p.strip()]
    if len(parts) < 2:
        return found
    # Drop the lead-in, e.g. "The address is wrong. It is Flat 302".
    parts[0] = re.split(r"\.\s+|।\s*|:\s*|\bit is\s+", parts[0], flags=re.IGNORECASE)[-1]
    for part in parts:
        if has(LANDMARK, part):
            found["landmark"] = re.sub(LANDMARK, "", part, flags=re.IGNORECASE).strip(" .")
        elif not re.search(PIN, part):
            lines.append(part)
    # "Yes, correct" also has a comma: require a house number or a landmark.
    if lines and ("landmark" in found or any(re.search(r"\d", x) for x in lines)):
        found["line1"] = ", ".join(lines)
    return found


def parse(text):
    result = {name: has(pattern, text) for name, pattern in PATTERNS.items()}
    result["address"] = parse_address(text)
    result["day"] = next((d for d, p in DAYS if has(p, text)), None)
    result["slot"] = next((s for s, p in SLOTS if has(p, text)), None)
    result["weekday"] = next((n for n, p in enumerate(WEEKDAYS) if has(p, text)), None)
    match = re.search(DATE, text) if "," not in text else None
    result["date"] = (int(match[1]), int(match[2])) if match else None
    if result["keep"]:
        result["rto"], result["no"] = False, True
    return result

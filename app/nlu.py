"""Deterministic understanding for en / hi / hinglish / ta. Runs locally, so no PII leaves."""
import datetime as dt, re

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

def today():
    return dt.datetime.now(IST).date()

def rx(p):
    return re.compile(p, re.I)

HINGLISH = rx(r"\b(hai|haan|nahi|nahin|kal|parso|aaj|subah|shaam|dopahar|bhej|karo|kar|kya|tha|chahiye|"
              r"mera|ghar|paas|bhaiya|theek|sahi|lunga|doh?|tum|batao|galat|abhi|wapas|jao|mat|band)\b")

def language(text, previous=None):
    if re.search(r"[\u0B80-\u0BFF]", text):
        return "ta"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    if HINGLISH.search(text):
        return "hinglish"
    words = re.findall(r"[a-z]{2,}", text.lower())
    if not words or words in (["stop"], ["ok"], ["yes"], ["no"]):
        return previous or "en"
    return "en"

OPT_OUT = rx(r"^\W*((please|pls|plz) )?stop( it| this)?( please)?\W*$|\bband karo (ye|yeh) sab\b|^\W*(stop|unsubscribe|opt ?out|स्टॉप|நிறுத்து)\W*$|\b(stop|band)\b.{0,15}\b(messag\w*|msg\w*|texting|bhej\w*)|"
             r"\b(messag\w*|msg)\b.{0,15}\bband (karo|kar do)|do ?n[o']?t (message|text|contact) me|"
             r"मैसेज.{0,15}बंद|மெசேஜ்.{0,20}(நிறுத்|வேண்டாம்)")
ABUSE = rx(r"\b(idiots?|useless|stupid|worst|go to hell|bloody|fraud|scam|bakwas|bekaar|bekar|pagal|"
           r"dimaag mat|chutiy\w*|bewakoof(?! (ka |ki |se )?(order|parcel|package|brand|delivery))|fuck\w*|shit|shut up|harass\w*)\b|बेकार|पागल|बकवास|परेशान मत|"
           r"பயனற்ற|தொல்லை|முட்டாள்")
PROMISE = rx(r"discount|refund|cash ?back|free (delivery|shipping|gift|of (cost|charge))|(delivery|shipping) free|\d+ ?(%|percent) ?off|money back|compensat\w*|coupon|छूट|डिस्काउंट|रिफंड|पैसे वापस|"
             r"தள்ளுபடி|பணத்தைத் திருப்ப")
NEVER_ORDERED = rx(r"never ordered|not ordered|did ?n[o']?t order|order (hi )?(nahi|nahin) ki|"
                   r"ऑर्डर नहीं (किया|दिया)|ஆர்டர் செய்யவில்லை")
REFUSE = rx(r"(do ?n[o']?t|no longer) (want|need)|\bcancel\b|\breturn (it|this|the)|send (it )?back|"
            r"(nahi|nahin) chahiye|wapas (le|bhej)|cancel kar|नहीं चाहिए|वापस (ले|भेज)|रद्द|"
            r"வேண்டாம்|ரத்து|திருப்பி அனுப்ப")
PREPAID = rx(r"pay(ing)? (it )?(online|now|by upi|via upi|using upi)|online (pay|payment)|\bupi\b|prepaid|"
             r"payment link|\bgpay\b|phonepe|paytm|ऑनलाइन (भुगतान|पेमेंट)|ஆன்லைனில்|ஆன்லைன்")
NOT_PREPAID = rx(r"(do ?n[o']?t|not|no) (want to )?(pay(ing)? )?(online|upi|prepaid)|(online|upi) (nahi|nahin|नहीं|வேண்டாம்)|cash (only|hi)")
NOT_CANCEL = rx(r"(do ?n[o']?t|not) cancel|cancel (mat|nahi|nahin)|रद्द (मत|न)|ரத்து செய்ய வேண்டாம்")
HESITANT = rx(r"not sure|\bbut\b|\bmaybe\b|shayad|पर |लेकिन|\blekin\b|ஆனால்|\?")
WANTS = rx(r"\b(i )?(still )?want it\b|(?<!nahi )(?<!nahin )\bchahiye\b|(?<!नहीं )चाहिए|(?<!இனி )வேண்டும்")
YES = rx(r"^\W*(yes|yeah|yep|y|ok(ay)?|sure|correct|confirm(ed)?|right|haa?n|ji|sahi|theek|thik|done|"
         r"हाँ|हां|जी|सही|ठीक|ஆம்|ஆமாம்|சரி)(?![a-z])")
NO = rx(r"^\W*(no(?! longer)|nope|wrong|incorrect|nahi+n?(?! chahiye)|galat|नहीं(?! चाहिए)|गलत|இல்லை|தவறு)(?![a-z])")

def day(text, base=None):
    base = base or today()
    t = text.lower()
    for pattern, offset in ((r"day after( tomorrow)?|\bparson?\b|परसों|நாளை மறுநாள்|நாளன்னைக்கு", 2),
                            (r"\btomorrow\b|\btmrw?\b|\bkal\b|कल(?![\u0900-\u097F])|நாளை|நாளைக்கு", 1),
                            (r"\btoday\b|\baaj\b|आज|இன்று|இன்னைக்கு", 0)):
        if re.search(pattern, t):
            return base + dt.timedelta(offset)
    for i, names in enumerate((r"monday|somwar|सोमवार|திங்கள்", r"tuesday|mangalwar|मंगलवार|செவ்வாய்",
                               r"wednesday|budhwar|बुधवार|புதன்", r"thursday|guruwar|गुरुवार|வியாழ",
                               r"friday|shukrawar|शुक्रवार|வெள்ளி", r"saturday|shaniwar|शनिवार|சனி",
                               r"sunday|raviwar|itwar|रविवार|इतवार|ஞாயிறு")):
        if re.search(names, t):
            return base + dt.timedelta((i - base.weekday()) % 7 or 7)
    m = re.search(r"\b(\d{1,2})\s*(st|nd|rd|th|तारीख|tarikh|tareekh)", t)
    if m:
        for off in range(0, 32):
            if (base + dt.timedelta(off)).day == int(m[1]):
                return base + dt.timedelta(off)
    m = re.search(r"\b(\d+) (days?|din) (later|baad|after)|\bafter (\d+) days?", t)
    if m:
        return base + dt.timedelta(int(m[1] or m[4]))
    return None

def slot(text):
    m = re.search(r"\b(\d{1,2})(?::\d\d)?\s*([ap])\.?m\b", text, re.I)
    if m:
        h = int(m[1]) % 12 + (12 if m[2].lower() == "p" else 0)
        return "morning" if h < 12 else "afternoon" if h < 16 else "evening"
    for name, pattern in (("morning", r"morning|subah|सुबह|காலை"),
                          ("afternoon", r"after ?noon|dopahar|dupahar|दोपहर|மதியம்|பிற்பகல்"),
                          ("evening", r"evening|\bsha+m\b|शाम|மாலை")):
        if re.search(pattern, text, re.I):
            return name
    return None

PIN_WORD = r"(?:pin ?code|pin|पिन ?कोड|பின்கோடு)"

def pincode(text):
    """(value, valid_format). 5 or 7 digit attempts come back as invalid."""
    found = re.findall(r"(?<!\d)(\d{3}\s?\d{3}|\d{4,7})(?!\d)", text)
    if not found:
        return None, False
    v = found[-1].replace(" ", "")
    return v, len(v) == 6 and v[0] != "0"

LANDMARK = [rx(r"\blandmark\s*(?:is|:|-)?\s*([^,.;।]+)"),
            rx(r"\b(?:near|opposite|opp\.?|behind|next to)\s+([^,.;।]+)"),
            rx(r"(?:^|[,.।;]\s*)([^,.।;]+?)\s+(?:ke paas|ke pass|ke samne|ke peeche|के पास|के सामने|के पीछे|அருகில்|பக்கத்தில்)")]
PREFIX = rx(r"^.*?(?:address is wrong\.?\s*(?:it is)?|full address\s*:|address galat hai\.?|ghar ka number missing tha\.?|"
            r"पता गलत है[।.]?|முகவரி தவறு\.?|(?:my |new |correct )?address(?: is|:| hai)\s*:?)\s*")

def address(text):
    """Returns any of line1 / landmark / pincode / bad_pincode found in the message."""
    out = {}
    pin, ok = pincode(text)
    if pin:
        out["pincode" if ok else "bad_pincode"] = pin
    for p in LANDMARK:
        m = p.search(text)
        if m:
            out["landmark"] = re.sub(r"\s*\d{4,}.*$", "", m[1]).strip()
            break
    body = PREFIX.sub("", text)
    body = re.sub(rf"[,\s]*{PIN_WORD}?\s*[:\-]?\s*(?<!\d)(\d{{3}}\s?\d{{3}}|\d{{4,7}})(?!\d)\s*(है|hai)?", "", body, flags=re.I)
    if out.get("landmark"):
        lm = re.escape(out["landmark"])
        body = re.sub(rf"[,\s]*(?:landmark\s*(?:is|:|-)?|near|opposite|opp\.?|behind|next to)?\s*{lm}"
                      r"(?:\s+(?:ke paas|ke pass|ke samne|ke peeche|के पास|के सामने|के पीछे|அருகில்|பக்கத்தில்))?",
                      "", body, flags=re.I)
    body = body.strip(" ,.;।-")
    # a street line needs a number plus more words, or clear address vocabulary
    if len(body) > 8 and re.search(r"\d", body) and ("," in body or re.search(
            r"\b(flat|house|plot|road|street|lane|nagar|colony|block|sector|floor|cross)\b", body, re.I)):
        out["line1"] = body
    return out

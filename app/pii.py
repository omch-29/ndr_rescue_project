"""Masking for anything that leaves the service (LLM prompts) or is logged."""
import hashlib, logging, re

ADDRESS_HINT = re.compile(
    r"(\b(flat|house|plot|sector|road|street|st|lane|nagar|colony|apartments?|society|block|floor|cross|"
    r"near|landmark|pin ?code|pin|address|gali|mohalla|marg|layout|phase|tower|villa)\b|के पास|पता|पिनकोड|"
    r"மு?கவரி|அருகில்|பின்கோடு|தெரு|\d+\s*[/,-]\s*\w+)", re.I)

def looks_like_address(text):
    return bool(ADDRESS_HINT.search(text))

def mask(text, names=()):
    text = re.sub(r"[\w.+-]+@[\w-]+(\.[\w-]+)*", "[EMAIL]", text)
    text = re.sub(r"\d(?:[\s-]?\d){4,}", "[NUMBER]", text)   # phones, pincodes, ids
    for n in names:
        for part in (n or "").split():
            if len(part) > 2:
                text = re.sub(re.escape(part), "[NAME]", text, flags=re.I)
    return text

def phone_hash(phone):
    return hashlib.sha256(re.sub(r"\D", "", str(phone))[-10:].encode()).hexdigest()[:24]

class MaskingFilter(logging.Filter):
    def filter(self, record):
        record.msg, record.args = mask(record.getMessage()), ()
        return True

def get_logger(name="ndr"):
    log = logging.getLogger(name)
    if not log.handlers:
        h = logging.StreamHandler()
        h.addFilter(MaskingFilter())
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(h)
        log.setLevel(logging.INFO)
        log.propagate = False
    return log

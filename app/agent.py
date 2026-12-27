"""Conversation orchestrator. Every state change that touches the TMS is confirmed first."""
import collections, datetime as dt, hashlib, json, secrets, threading, time
from . import config, llm, nlu, pii
from .replies import say
from .tms import TMSClient, TMSError

log = pii.get_logger()
FINAL = ("resolved", "opted_out")

def tenant_of(api_key):
    return hashlib.sha256(api_key.encode()).hexdigest()[:12]

def allowed_dates():
    t = nlu.today()
    return [d for d in (t + dt.timedelta(i) for i in range(4)) if d.weekday() != 6]

def pretty(d):
    return dt.date.fromisoformat(str(d)).strftime("%d-%m-%Y")

class Agent:
    def __init__(self, store, client_factory=TMSClient):
        self.store, self.factory = store, client_factory
        self.keys = {}                      # tenant -> api key, kept in memory only
        self.locks = collections.defaultdict(threading.Lock)
        if config.TMS_API_KEY:
            self.keys[tenant_of(config.TMS_API_KEY)] = config.TMS_API_KEY

    def client(self, tenant):
        if tenant not in self.keys:
            raise TMSError("API key for this conversation is no longer loaded")
        return self.factory(self.keys[tenant])

    def _send(self, c, out, key, sender="agent", **kw):
        text = say(key, c["lang"], **kw)
        if c.get("tone") == "casual" and key.startswith("done_"):
            text += " 🙌"
        self.store.add_message(c["id"], sender, text)
        out.append(text)

    # ---------- start ----------
    def start(self, api_key, ndr):
        tenant = tenant_of(api_key)
        self.keys[tenant] = api_key
        cust = ndr.get("customer") or {}
        brand = config.brand(ndr.get("brand"))
        lang = cust.get("preferred_language") or "en"
        if lang not in brand["languages"]:
            lang = "en"
        c = {"tenant": tenant, "awb": ndr["awb"], "ndr_id": ndr.get("ndr_id") or ndr["awb"],
             "brand": ndr.get("brand", ""), "reason": ndr.get("reason_code", ""), "lang": lang,
             "tone": brand["tone"], "actions": brand["actions"], "name": cust.get("name", ""),
             "phone_hash": tenant + ":" + pii.phone_hash(cust.get("phone", ndr["awb"])), "cod": ndr.get("cod_amount", ""),
             "city": (ndr.get("address") or {}).get("city", ""), "status": "awaiting_reply",
             "outcome": None, "slots": {}, "pending": None, "unclear": 0, "human": False,
             "created": time.time(), "replied": None, "resolved": None, "reminded": None,
             "token": secrets.token_urlsafe(16)}
        self.store.save(c)
        self.store.event(c, "ndr_received", f"{c['reason']} (attempt {ndr.get('attempt_no', '?')})")
        out = []
        if self.store.is_opted_out(c["phone_hash"]):
            c["status"] = "opted_out"
            self.store.event(c, "not_contacted", "customer previously opted out")
        else:
            hello = say("hello", lang, name=(c["name"] or "").split(" ")[0], brand=c["brand"], awb=c["awb"])
            reason = c["reason"] if c["reason"] in ("CUSTOMER_NOT_REACHABLE", "ADDRESS_ISSUE", "CUSTOMER_REFUSED",
                                                    "COD_NOT_READY", "FUTURE_DELIVERY_REQUESTED") else "CUSTOMER_NOT_REACHABLE"
            text = f"{hello} {say(reason, lang, cod=c['cod'])} {say('stop_hint', lang)}"
            self.store.add_message(c["id"], "agent", text)
            out.append(text)
            self.store.event(c, "contacted", lang)
        self.store.save(c)
        return c, out

    # ---------- incoming message ----------
    def handle(self, cid, text):
        with self.locks[cid]:
            c = self.store.get(cid)
            if c is None:
                raise KeyError(cid)
            text = (text or "").strip()[:1000]
            self.store.add_message(cid, "customer", text)
            self.store.event(c, "customer_message")
            c["replied"] = c["replied"] or time.time()
            out = []
            if c["status"] != "opted_out" and text:
                self._route(c, text, out)
            self.store.save(c)
            return out

    def _route(self, c, text, out):
        c["lang"] = nlu.language(text, c["lang"])
        if nlu.OPT_OUT.search(text) or self.store.is_opted_out(c["phone_hash"]):
            return self._opt_out(c, out)
        if c["human"]:
            return                          # a person has taken over
        if nlu.ABUSE.search(text):
            if c["status"] != "closed":
                if c["status"] != "resolved":
                    c["status"], c["pending"] = "closed", None
                self._send(c, out, "abuse")
                self.store.event(c, "closed_politely", "abusive message, no write-back")
            return
        if nlu.PROMISE.search(text):
            c["pending"] = None
            self.store.event(c, "promise_declined")
            return self._send(c, out, "no_promise")

        reason = c["reason"]
        day, slot = nlu.day(text), nlu.slot(text)
        addr = nlu.address(text) if (reason == "ADDRESS_ISSUE" or pii.looks_like_address(text)) else {}
        is_addr = bool(addr.get("line1") or addr.get("pincode") or addr.get("bad_pincode")
                       or (reason == "ADDRESS_ISSUE" and addr.get("landmark"))
                       or (c["slots"].get("awaiting") in ("line1", "landmark") and not nlu.YES.search(text)))
        never, refuse = nlu.NEVER_ORDERED.search(text), nlu.REFUSE.search(text)
        if nlu.NOT_CANCEL.search(text):
            refuse = None
        prepaid = None if nlu.NOT_PREPAID.search(text) else nlu.PREPAID.search(text)
        if is_addr and not (addr.get("line1") or addr.get("pincode") or addr.get("bad_pincode")) \
                and (refuse or never or prepaid or day or slot):
            is_addr = False                 # a change of mind, not a street name

        if not is_addr:
            if c["pending"] and nlu.YES.search(text) and not (day or slot or refuse or nlu.HESITANT.search(text)):
                return self._execute(c, out)
            if c["pending"] and nlu.NO.search(text) and not (day or slot or refuse or prepaid):
                c["pending"], c["slots"] = None, {}
                return self._send(c, out, reason if reason in ("ADDRESS_ISSUE", "COD_NOT_READY", "CUSTOMER_REFUSED")
                                  else "FUTURE_DELIVERY_REQUESTED", cod=c["cod"])

        if is_addr:
            return self._address(c, text, addr, out)
        if never or (refuse and not (day or slot)):
            return self._propose(c, out, "rto", {"reason": "Customer says not ordered" if never else "Customer refused"})
        if prepaid:
            return self._propose(c, out, "payment-mode", {"mode": "prepaid"})
        if day or slot:
            return self._reattempt(c, day, slot, out)

        if nlu.WANTS.search(text) and not c["pending"]:
            return self._send(c, out, "ask_date", last=pretty(allowed_dates()[-1]))

        guess = llm.classify(text, reason, names=[c["name"]])
        intent = guess and guess["intent"]
        if intent == "opt_out":
            return self._opt_out(c, out)
        if intent == "abuse":
            c["status"] = "closed"
            return self._send(c, out, "abuse")
        if intent == "yes" and c["pending"]:
            return self._execute(c, out)
        if intent == "rto":
            return self._propose(c, out, "rto", {"reason": "Customer refused"})
        if intent == "prepaid":
            return self._propose(c, out, "payment-mode", {"mode": "prepaid"})
        if intent == "discount_or_refund":
            return self._send(c, out, "no_promise")
        if intent == "reattempt":
            off = guess.get("day_offset")
            d = nlu.today() + dt.timedelta(off) if isinstance(off, int) and 0 <= off <= 7 else None
            s = guess.get("slot") if guess.get("slot") in ("morning", "afternoon", "evening") else None
            if d or s:
                return self._reattempt(c, d, s, out)

        if c["status"] in FINAL or c["status"] == "closed":
            return self._send(c, out, "redirect")
        c["unclear"] += 1
        if c["unclear"] >= 3:
            return self._handoff(c, out, "three messages not understood")
        self._send(c, out, "redirect" if intent == "off_topic" or "?" in text else "clarify")
        self._send(c, out, reason if reason in ("ADDRESS_ISSUE", "COD_NOT_READY", "CUSTOMER_REFUSED")
                   else "FUTURE_DELIVERY_REQUESTED", cod=c["cod"])

    def _opt_out(self, c, out):
        already = self.store.is_opted_out(c["phone_hash"])
        self.store.opt_out(c["phone_hash"])      # local block first, so it holds if the TMS is down
        c["status"], c["pending"] = "opted_out", None
        c["outcome"] = c["outcome"] or "opt_out"
        self.store.event(c, "opted_out")
        self._write(c, "opt-out", {})
        if not already:
            self._send(c, out, "opted_out")

    def _reattempt(self, c, day, slot, out):
        s = c["slots"]
        if day:
            if day not in allowed_dates():
                s.pop("date", None)
                if slot:
                    s["slot"] = slot
                c["pending"] = None
                return self._send(c, out, "bad_date", options=", ".join(pretty(d) for d in allowed_dates()))
            s["date"] = day.isoformat()
        if slot:
            s["slot"] = slot
        if not s.get("date"):
            return self._send(c, out, "ask_date", last=pretty(allowed_dates()[-1]))
        if not s.get("slot"):
            return self._send(c, out, "ask_slot", date=pretty(s["date"]))
        self._propose(c, out, "reattempt", {"date": s["date"], "slot": s["slot"], "note": "Customer confirmed on chat"})

    def _address(self, c, text, addr, out):
        s = c["slots"]
        c["pending"] = None
        waiting = s.pop("awaiting", None)
        if waiting == "landmark" and not addr.get("landmark") and not addr.get("pincode"):
            addr = {"landmark": text.strip(" .")}
        if waiting == "line1" and not addr.get("line1") and not addr.get("pincode"):
            addr["line1"] = text.strip(" .")
        for k in ("line1", "landmark"):
            if addr.get(k):
                s[k] = addr[k][:200]
        if addr.get("bad_pincode"):
            s.pop("pincode", None)
            return self._send(c, out, "bad_pincode", pin=addr["bad_pincode"])
        if addr.get("pincode"):
            try:
                ok = self.client(c["tenant"]).pincode_ok(addr["pincode"])
            except TMSError:
                ok = True                       # the address write itself still validates it
                self.store.event(c, "pincode_check_unavailable")
            if not ok:
                s.pop("pincode", None)
                self.store.event(c, "pincode_rejected")
                return self._send(c, out, "bad_pincode", pin=addr["pincode"])
            s["pincode"] = addr["pincode"]
        for need in ("line1", "pincode", "landmark"):
            if not s.get(need):
                s["awaiting"] = need
                return self._send(c, out, "need_" + need)
        self._propose(c, out, "address", {"line1": s["line1"], "landmark": s["landmark"],
                                          "city": c["city"], "pincode": s["pincode"]})

    def _propose(self, c, out, action, payload):
        name = {"address": "address_update", "payment-mode": "prepaid"}.get(action, action)
        if name not in c["actions"]:
            return self._handoff(c, out, f"{name} not allowed for this brand")
        c["pending"], c["unclear"], c["status"] = {"action": action, "payload": payload}, 0, "in_progress"
        if action == "reattempt":
            self._send(c, out, "confirm_reattempt", date=pretty(payload["date"]), slot=payload["slot"])
        elif action == "address":
            self._send(c, out, "confirm_address",
                       address=f"{payload['line1']}, {payload['landmark']}, {payload['city']} {payload['pincode']}")
        else:
            self._send(c, out, "confirm_rto" if action == "rto" else "confirm_prepaid")

    def _write(self, c, action, payload):
        """True if the TMS accepted it. Failures stay queued on the conversation."""
        try:
            self.client(c["tenant"]).write(c["awb"], c["ndr_id"], action, payload)
        except TMSError as e:
            self.store.event(c, "tms_write_failed", f"{action}: {e}")
            if e.status is None or e.status >= 500 or e.status == 429:
                c.setdefault("retry", []).append({"action": action, "payload": payload})
            else:
                c["error"] = e.status
            return False
        self.store.event(c, "tms_write", f"{action} accepted")
        return True

    def _execute(self, c, out):
        p = c["pending"]
        action, payload = p["action"], p["payload"]
        if action == "reattempt" and dt.date.fromisoformat(payload["date"]) not in allowed_dates():
            c["pending"], c["slots"] = None, {}
            return self._send(c, out, "bad_date", options=", ".join(pretty(d) for d in allowed_dates()))
        done = {"reattempt": "reattempt", "address": "address", "payment-mode": "prepaid", "rto": "rto"}[action]
        sig = json.dumps(p, sort_keys=True)
        if sig in c.get("written", []):          # repeated "yes": never book twice
            return self._send(c, out, "done_" + done, **self._fmt(payload))
        booked = [w for o in self.store.all() if (o["tenant"], o["ndr_id"]) == (c["tenant"], c["ndr_id"])
                  for w in o.get("written", []) + [json.dumps(r, sort_keys=True) for r in o.get("retry", [])]
                  if '"reattempt"' in w]
        if action == "reattempt" and booked and sig not in booked:
            return self._handoff(c, out, "customer wants to change a booked re-attempt")
        c["pending"] = None
        ok = self._write(c, action, payload)
        if not ok:
            if c.pop("error", None):
                c["slots"].pop("pincode", None)
                return self._handoff(c, out, "TMS rejected the update")
            c["status"] = "pending_tms"
            return self._send(c, out, "pending")
        self._resolved(c, action, sig)
        self._send(c, out, "done_" + done, **self._fmt(payload))

    def _fmt(self, payload):
        return {"date": pretty(payload["date"]), "slot": payload["slot"]} if "date" in payload else {}

    def _resolved(self, c, action, sig):
        c.setdefault("written", []).append(sig)
        c["status"], c["resolved"] = "resolved", c["resolved"] or time.time()
        c["outcome"] = {"address": "address_update", "payment-mode": "prepaid"}.get(action, action)
        self.store.event(c, "resolved", c["outcome"])

    def _handoff(self, c, out, why):
        c["status"], c["pending"] = "needs_human", None
        self.store.event(c, "handed_to_ops", why)
        self._send(c, out, "handoff")

    # ---------- ops actions and timers ----------
    def takeover(self, cid, on):
        with self.locks[cid]:
            c = self.store.get(cid)
            c["human"] = on
            if on and c["status"] not in FINAL:
                c["status"] = "needs_human"
            self.store.event(c, "human_takeover" if on else "returned_to_agent")
            self.store.save(c)

    def human_send(self, cid, text):
        with self.locks[cid]:
            c = self.store.get(cid)
            if self.store.is_opted_out(c["phone_hash"]):
                raise PermissionError("customer opted out")
            if not c["human"]:
                raise PermissionError("take over first")
            self.store.add_message(cid, "ops", text)
            self.store.event(c, "ops_message")

    def tick(self, now=None):
        """One reminder, then hand to ops. Also retries queued TMS writes."""
        now = now or time.time()
        wait = config.REMINDER_MINUTES * 60
        for row in self.store.all():
            with self.locks[row["id"]]:
                c = self.store.get(row["id"])
                if c.get("retry") and c["tenant"] in self.keys:
                    queued, c["retry"] = c["retry"], []
                    for w in queued:
                        if self._write(c, w["action"], w["payload"]) and w["action"] != "opt-out":
                            self._resolved(c, w["action"], json.dumps(w, sort_keys=True))
                    self.store.save(c)
                if c["status"] != "awaiting_reply" or c["replied"] or c["human"] \
                        or self.store.is_opted_out(c["phone_hash"]):
                    continue
                if not c["reminded"] and now - c["created"] >= wait:
                    self._send(c, [], "reminder", awb=c["awb"])
                    c["reminded"] = now
                    self.store.event(c, "reminder_sent")
                elif c["reminded"] and now - c["reminded"] >= wait:
                    c["status"] = "needs_human"
                    self.store.event(c, "handed_to_ops", "no reply after one reminder")
                self.store.save(c)

    def ingest(self, api_key, ndr):
        """Poller / webhook entry: one conversation per NDR."""
        if self.store.has_ndr(tenant_of(api_key), ndr.get("ndr_id") or ndr["awb"]):
            return None
        return self.start(api_key, ndr)

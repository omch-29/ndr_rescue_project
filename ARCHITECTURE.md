# Architecture

```
TMS (poll /v1/ndr, or webhook)
        |
   app/main.py  --->  app/agent.py (orchestrator)  --->  app/tms.py  --->  TMS write-back
        |                  |      \
  ops console          app/nlu.py   app/replies.py      (optional) app/llm.py
  customer chat        (understand)  (fixed templates)   masked classifier only
        |
   app/store.py (SQLite: conversations, messages, per-shipment events, opt-outs)
```

## Flow
1. **Intake.** The poller (`/api/ops/poll`, or `POLL_SECONDS`) reads open NDRs page by page; the webhook re-reads the named shipment. One conversation per NDR (`ingest` skips known NDR ids).
2. **First message.** Chosen by failure reason and the customer's preferred language, with brand name, tracking number and a STOP hint.
3. **Understanding.** `nlu.py` uses rules for language, dates (tomorrow, kal, நாளை), slots, address parts, intents (refusal, prepaid, abuse, STOP). If a message is not understood, an optional model may classify it. It only ever sees masked text with no digits or address wording, and never writes replies.
4. **Confirm, then write.** Every re-attempt, address, prepaid and RTO is read back and needs an explicit yes. Pincodes are checked with `/v1/pincodes` first.
5. **Write-back.** `TMSClient.write` sends an `Idempotency-Key` that is a hash of NDR id, action and payload, reused on every retry. A lost response is therefore safe to retry. A second, different re-attempt for the same NDR goes to a person.
6. **Timeline and ops.** Each step is stored as an event per shipment. The console shows conversations, timeline, metrics and human takeover. After takeover the agent stays silent.
7. **Timers.** `tick()` sends one reminder, then hands to ops, and retries any queued TMS writes.

## Safety
- Replies are fixed templates: no refund, discount or free-delivery wording can be generated.
- Names, numbers and emails are masked in logs and in anything sent to a model; addresses are never sent.
- STOP is blocked locally first, then sent to the TMS, and scoped to the TMS tenant.

## Limits
Single process, SQLite file, in-memory API keys, no real WhatsApp delivery. See README "Known limits".
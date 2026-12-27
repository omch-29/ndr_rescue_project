# NDR Rescue: save failed deliveries on chat

TMS (poll or webhook) -> orchestrator -> WhatsApp-style web chat -> TMS write-back -> ops console.

## Run locally
    pip install -r requirements.txt
    uvicorn mock_tms.server:app --port 9000 &                      # local TMS stand-in
    TMS_BASE_URL=http://127.0.0.1:9000 TMS_API_KEY=dev CONSOLE_TOKEN=dev \
      uvicorn app.main:app --port 8000 --no-access-log
Open http://127.0.0.1:8000/console, enter `dev`, press **Fetch new NDRs**.

## Deploy (Render)
1. Create the sandbox key: `curl -X POST https://d2fx6o52qv8n2b.cloudfront.net/v1/sandbox/tenants -H "content-type: application/json" -d '{"name":"ndr-rescue"}'`
2. On render.com choose New > Blueprint and pick this repository.
3. Set `TMS_API_KEY`. Copy the generated `CONSOLE_TOKEN` to log in to the console.
4. Check `/health` shows `"eval_hooks": true`.

Free hosts sleep when idle and lose the SQLite file on restart. Use a paid instance with a disk for a real pilot.

## Settings
| Variable | Meaning | Default |
|---|---|---|
| `TMS_BASE_URL` | TMS address | the sandbox |
| `TMS_API_KEY` | key for poller and webhook | none |
| `CONSOLE_TOKEN` | console password (console is locked without it) | none |
| `ENABLE_EVAL_HOOKS` | `1` enables `/api/eval/*` | off |
| `POLL_SECONDS`, `POLL_MAX_NEW` | automatic polling and chats per poll | 0 (off), 20 |
| `REMINDER_MINUTES` | wait before the one reminder, then before handoff | 60 |
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | optional OpenAI-compatible fallback | off |

Brand tone, languages and allowed actions: `app/brands.json`.
Webhook: register `<your url>/api/webhooks/tms` with `POST /v1/webhooks`. Keep polling on too, since webhooks drop events.

## Design decisions
- **Rules first, model second.** Customer-facing text is always a fixed template, so the agent cannot promise a refund or discount.
- **Privacy.** Addresses are parsed locally. Messages that look like addresses, or contain digits after masking, are never sent to a model. Names and numbers are masked, and logs are masked.
- **Confirm before write.** Every re-attempt, address, prepaid and RTO needs a clear "yes". STOP is immediate.
- **No double booking.** The `Idempotency-Key` is a hash of NDR, action and payload, so every retry reuses it. A second booking for the same NDR goes to a person.
- **Failed writes** are retried in the background with the same key.

## Tests
    python -m pytest -q
    python -m eval.run_eval      # 300 sample conversations against the local mock
    python -m scripts.probe_tms  # against the real sandbox

Eval result: 300/300 (rules only, local mock). The samples are templated and the rules were written while reading them, so this is a regression check and **not** an estimate of accuracy on new customers.

## Known limits
- Response formats of the real TMS are assumed until `probe_tms` confirms them.
- API keys are held in memory. After a restart, conversations started with a key other than `TMS_API_KEY` cannot write until the key is supplied again.
- One process only (SQLite and in-memory locks).
- The webhook is unauthenticated; it only re-reads the named shipment from the TMS.
- No real WhatsApp delivery or voice calls; the chat link is not sent to the customer's phone.
- Address parsing is pattern-based; unusual addresses go through follow-up questions or to ops.

## Test logins
| What | Where | Credential |
|---|---|---|
| Ops console | `<DEPLOYED_URL>/console` | Console token: `<FILL IN: the CONSOLE_TOKEN set on the host>` (type it in the box at the top right) |
| Customer chat | link in the console row ("Open customer chat") | none; the link carries a private token |
| Test endpoints | `POST /api/eval/conversations`, `POST /api/eval/conversations/{id}/messages` | none; send your own `tms_api_key` in the body |

There are no user accounts; the console uses one shared token. Run with `.env` (copy `.env.example`) or real environment variables.

## Feature status
| Item | Status | Notes |
|---|---|---|
| M1 Discovery note | Done | `docs/discovery.md` |
| M2 TMS client: retries, rate limit, pagination, idempotent writes | Done | proven on the real sandbox (`scripts/e2e_live.py`) and with simulated lost responses |
| M3 Conversation agent, 4 languages, confirm-back, one reminder, polite close | Done | rules and fixed templates; optional model fallback is off by default |
| M4 Write-back and per-shipment timeline | Done | |
| M5 Ops console: filters, conversation view, takeover, metrics | Done | one shared token, polls every 5 s |
| M6 Safety: PII masking, no promises, STOP | Done | |
| G1 Eval harness and cost per rescued shipment | Done | 300/300 on templated samples; cost is an assumption |
| G2 Per-brand config | Done | `app/brands.json`: tone, languages, allowed actions |
| Bonus: pincode serviceability check | Done | |
| Bonus: Hindi and Tamil script replies | Done | |
| Bonus: outbound voice call | Not built | |
| Real WhatsApp delivery | Not built | web chat only |
| Quiet hours, authenticated webhook, multi-instance scale | Not built | see Known limits |

## AI usage log
This project was built with Claude (Anthropic) as a coding assistant, directed by me.
- **AI wrote:** first drafts of the application code, tests, mock TMS, eval script, discovery note and walkthrough notes.
- **I did:** chose the scope, ran the tests and the live sandbox scripts (`probe_tms`, `e2e_live`) on my own machine, deployed, and reviewed the results.
- **AI found by testing, then fixed:** phrasing the rules missed, and an opt-out bug where sandbox customers share phone numbers.
- **At runtime:** no AI model is called by default. The optional fallback only receives masked text with no digits or address wording.
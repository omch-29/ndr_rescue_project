# Discovery note: NDR rescue pilot

Sources: client brief, kick-off transcript and pilot data. No user interviews yet; items marked *(assumption)* need confirming.

## Users
| User | Need |
|---|---|
| Customer (COD buyer) | Fix a failed delivery quickly, in their own language, without a phone call |
| NDR desk (40 people, Gurugram; lead: Fatima) | See every chat, step in, work only the hard cases |
| Ops head (Ritu) | Lower RTO, proof of rescues, cost per rescue |
| Brands | No unauthorised promises, control of tone and actions |
| Couriers | A correct, single re-attempt on their run |

## Today
Courier marks an NDR, the desk calls from a spreadsheet, reaches about 35%, often after the shipment is already marked for return. About 18% of COD shipments fail first time. Each RTO costs INR 150-200.

In the 2,000 sample events: unreachable 757 (38%), address issue 462 (23%), future delivery 270 (14%), refused or not ordered 266 (13%), no cash 245 (12%).

## Success metrics (4 weeks)
| Metric | Definition | Target |
|---|---|---|
| RTO rate, pilot brands | RTO / shipments | 31% to below 24% |
| Re-attempt success | delivered / re-attempts booked by the agent | above 70% |
| Time to resolve | median, NDR to TMS write | under 2 h |
| Reach time | share contacted within 30 min of failure | 95% *(assumption)* |
| Reply rate | replied / contacted | above 50% *(assumption)* |
| Wrong writes | writes disputed by customer or courier / writes | under 0.5% *(assumption)* |
| Cost per rescue | chat + model + handoff time | under INR 10 |

Compare against a random holdout that stays on the manual desk, otherwise a drop in RTO cannot be credited to the agent. The console reports "rescued" as an accepted TMS write, which is **not** the same as delivered; delivery status must be joined later.

## Scope
**In:** NDR intake by polling and webhook; chat in English, Hindi, Hinglish, Tamil; new slot, address correction with pincode check, prepaid switch, RTO confirmation; one reminder; opt-out; console with takeover.
**Not in:** real WhatsApp Business onboarding and templates, voice calls, refunds or discounts, collecting payment (the TMS sends the link), courier routing, fraud scoring.

## Trade-offs
- Fixed templates over generated replies: less natural, but no false promises and near-zero cost.
- Confirm every write: one extra message, far fewer wrong bookings.
- Addresses never reach a model: weaker parsing of odd addresses, but meets the legal rule.
- One small service with SQLite: enough for a pilot, not for 2,000 brands.

## Risks
| Risk | Mitigation |
|---|---|
| Double re-attempt (courier penalty) | stable idempotency key, one booking per NDR |
| Misread date or slot | read-back with the actual date, explicit yes |
| TMS 500s and 30 requests/min cap the volume | backoff, rate limiter, retry queue; ask for a higher limit before scale |
| Wrong person says "not ordered" | confirm once; review these RTOs weekly |
| WhatsApp consent and template approval | confirm with legal before real sends |
| Customers distrust an unknown sender | brand name and tracking number in the first message |
| Night-time messages | no quiet hours yet; add before rollout |

## Open questions for Dellivery
1. Is there a deadline after which the courier ignores an update?
2. May a customer change a booked re-attempt, and how?
3. What consent covers messaging these customers?
4. Which system gives final delivery status for measuring success?

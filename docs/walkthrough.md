# Walkthrough preparation

## Role-play: explaining a wrong reschedule to the ops head
"Ritu, shipment <AWB> was booked for the wrong day. Here is the timeline: what the customer wrote, what we read back, their reply, and the write we sent. (State which of these failed; do not guess before reading it.) The courier impact is one wasted visit. Today I have taken the chat over, spoken to the customer and corrected the slot with the desk. I am checking every booking that used the same phrasing. The fix is <rule or test added>, and I will show you the count of affected shipments by tomorrow."
Points to keep: own it, show evidence, contain first, then fix, give a date. Never blame the customer.

## Scoping trade-offs
See docs/discovery.md, "Trade-offs". Be ready to say what was left out: real WhatsApp, voice, quiet hours, multi-instance scale.

## Week 1 of a real rollout
1. Wrong-write rate: review 50 random chats a day by hand.
2. Reach within 30 minutes, and reply rate by language.
3. Where chats stall: not understood, handed off, pending TMS.
4. Re-attempt delivery success against the manual holdout.
5. STOP and abuse rate (a signal that messaging annoys people).
6. TMS errors, 429s and write delay.
7. Cost per rescue including desk time on handoffs.

## Honest answers to likely questions
- "300/300?" The samples are templated; it is a regression check, not real-world accuracy.
- "What breaks first at scale?" The 30 requests/min TMS limit: each rescue needs 2-3 calls.
- "Is the cost real?" It assumes INR 0.15 per chat; replace with the provider's actual rate.

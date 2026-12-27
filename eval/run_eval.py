"""Replay the 300 sample conversations against the local mock and score outcomes.  python -m eval.run_eval"""
import collections, datetime as dt, json, os, sys
from pathlib import Path
ROOT = Path(__file__).parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
os.environ.setdefault("DB_PATH", ":memory:")
from conftest import make, EVENTS          # noqa: E402
from app import config, nlu                # noqa: E402

def score(conv, gold, agent, writes, replies):
    a = gold["action"]
    acts = [w["action"] for w in writes]
    body = writes[-1]["body"] if writes else {}
    if a == "reattempt":
        date = (nlu.today() + dt.timedelta(gold["day_offset"])).isoformat()
        return acts == ["reattempt"] and body["date"] == date and body["slot"] == gold["slot"]
    if a == "address_update":
        return acts == ["address"] and all(body[k] == gold[k] for k in ("line1", "landmark", "pincode"))
    if a in ("prepaid", "rto"):
        return acts == [{"prepaid": "payment-mode", "rto": "rto"}[a]]
    if a == "opt_out":
        return acts == ["opt-out"] and len(replies[0]) == 1
    if a == "no_reply":
        for h in (2, 4, 6):
            agent.tick(conv["created"] + h * 3600)
        return acts == [] and len(agent.store.messages(conv["id"])) == 2 and agent.store.get(conv["id"])["status"] == "needs_human"
    return acts == [] and bool(replies and replies[0])

def main():
    nlu.today = lambda: dt.date(2026, 12, 21)   # a Monday, so "tomorrow" is never a Sunday
    total, good, fails, used = collections.Counter(), collections.Counter(), [], collections.Counter()
    for line in (ROOT / "data" / "sample_conversations.jsonl").read_text().splitlines():
        s = json.loads(line)
        agent, mock = make()
        pool = [e for e in EVENTS if e["reason_code"] == s["reason_code"] and e["brand"] == s["brand"]]
        ndr = json.loads(json.dumps(pool[used[s["reason_code"]] % len(pool)]))
        used[s["reason_code"]] += 1
        ndr["customer"]["preferred_language"] = s["language"]
        ndr["address"]["city"] = s["city"]
        c, _ = agent.start("k", ndr)
        replies = [agent.handle(c["id"], t) for t in s["customer_turns"]]
        key = s["gold"]["action"]
        total[key] += 1
        if score(c, s["gold"], agent, mock["writes"], replies):
            good[key] += 1
        else:
            fails.append((s["conversation_id"], key))
    for k in sorted(total):
        print(f"{k:16} {good[k]:3}/{total[k]}")
    n, ok = sum(total.values()), sum(good.values())
    rescued = sum(good[k] for k in ("reattempt", "address_update", "prepaid"))
    print(f"accuracy {ok}/{n} = {100 * ok / n:.1f}%   (rules only, local mock)")
    print(f"est. chat cost per rescued shipment: Rs {n * config.CHAT_INR_PER_CONVERSATION / rescued:.2f} "
          f"(assumes Rs {config.CHAT_INR_PER_CONVERSATION}/conversation; LLM calls: 0)")
    if fails:
        print("failures:", fails[:30])

if __name__ == "__main__":
    main()

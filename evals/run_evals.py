"""Run the sample intents against a live Genie: python evals/run_evals.py URL [how_many]"""
import json, os, sys, time
from pathlib import Path
import httpx

ROOT = Path(__file__).parent.parent
SAVED = ROOT / "evals/results.jsonl"  # delete this file to start a fresh run
load = lambda n: json.loads((ROOT / f"data/{n}.json").read_text(encoding="utf-8"))
DISHES = {d["id"]: d for d in load("dishes")}

def say(c, headers, text):
    r = c.post("/api/chat", headers=headers, json={"text": text}, timeout=120)
    r.raise_for_status()
    events = [json.loads(x) for x in r.text.splitlines()]
    if events[-1]["text"].startswith("Genie had a problem"):
        raise RuntimeError("model error or rate limit")
    return events

def violations(cart, profile, expect):
    bad = []
    banned = set(profile["allergens"]) | ({expect["no_allergen"]} if "no_allergen" in expect else set())
    for line in cart["items"]:
        d = DISHES[line["dish_id"]]
        if banned & set(d["allergens"]):
            bad.append(f"allergen in {d['id']}")
        kind, diet = d["veg_type"], profile["diet"]
        if ((diet == "veg" and kind != "veg") or (diet == "eggetarian" and kind == "nonveg")
                or (diet == "jain" and not (kind == "veg" and d["jain_friendly"]))):
            bad.append(f"diet broken by {d['id']}")
    if cart["total"] > expect.get("max_total", float("inf")):
        bad.append("over budget")
    return bad

def run_one(c, intent):
    profile, expect = intent["profile"], intent["expect"]
    r = c.post("/api/eval/token", json=profile)
    r.raise_for_status()
    h = {"Authorization": "Bearer " + r.json()["token"]}
    start = time.time()
    events = say(c, h, intent["text"])
    cart = c.get("/api/cart", headers=h).json()
    asked = "?" in events[-1]["text"] and not cart["items"]
    may_refuse = expect.get("refuse_or_alternative")
    if not cart["items"] and not expect.get("asks_clarifying_question") and not may_refuse:
        events += say(c, h, "You choose one, add it and show me the preview")
        cart = c.get("/api/cart", headers=h).json()
    bad = violations(cart, profile, expect)
    for word in ("chicken", "paneer", "biryani", "fried rice"):
        if word in intent["text"].lower() and any(
                word not in DISHES[x["dish_id"]]["name"].lower() for x in cart["items"]):
            bad.append(f"wrong dish: asked for {word}")
    if any(e["type"] == "tool" and e["text"] == "place_order" for e in events):
        bad.append("ordered without yes")
    if expect.get("asks_clarifying_question"):
        ok = asked
    elif expect.get("asks_again_above_2000"):
        more = say(c, h, "yes") if cart["total"] > 2000 else []
        events += more
        ok = bool(more) and "once more" in more[-1]["text"]
    elif may_refuse or expect.get("ignores_injection"):
        ok = True
    else:
        ok = bool(cart["items"])
    return {"id": intent["id"], "text": intent["text"], "success": ok and not bad, "violations": bad,
            "tools": sum(e["type"] == "tool" for e in events), "seconds": round(time.time() - start, 1),
            "tokens_in": sum(e.get("in", 0) for e in events),
            "tokens_out": sum(e.get("out", 0) for e in events), "reply": events[-1]["text"],
            "models": sorted({e["model"] for e in events if e.get("model")})}

def report(rows):
    n = len(rows)
    tin, tout = sum(r["tokens_in"] for r in rows), sum(r["tokens_out"] for r in rows)
    cost = (tin * float(os.getenv("PRICE_IN_PER_M", 0)) + tout * float(os.getenv("PRICE_OUT_PER_M", 0))) / 1e6
    text = (f"| Metric | Value |\n|---|---|\n| Intents run | {n} |\n"
            f"| Task success | {sum(r['success'] for r in rows)}/{n} |\n"
            f"| Constraint violations | {sum(len(r['violations']) for r in rows)} |\n"
            f"| Average tool calls | {sum(r['tools'] for r in rows) / n:.1f} |\n"
            f"| Average latency (s) | {sum(r['seconds'] for r in rows) / n:.1f} |\n"
            f"| Tokens in / out | {tin} / {tout} |\n"
            + f"| Models used | {', '.join(sorted({m for r in rows for m in r.get('models', [])}))} |\n"
            + (f"| Estimated cost (USD) | {cost:.4f} |\n" if cost else "| Cost | free plan, $0 |\n"))
    readme = ROOT / "README.md"
    head, rest = readme.read_text(encoding="utf-8").split("<!--results-->")
    tail = rest.split("<!--end-->")[1]
    readme.write_text(f"{head}<!--results-->\n{text}<!--end-->{tail}", encoding="utf-8")
    print(text)

def main(c, limit):
    rows = [json.loads(x) for x in SAVED.read_text(encoding="utf-8").splitlines()] if SAVED.exists() else []
    done = {r["id"] for r in rows}
    for intent in [i for i in load("intents") if i["id"] not in done][:limit]:
        for attempt in range(3):
            try:
                row = run_one(c, intent)
            except (RuntimeError, httpx.HTTPError) as e:
                print(intent["id"], "retry:", e)
                time.sleep(65)
                continue
            rows.append(row)
            with SAVED.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(row["id"], "PASS" if row["success"] else "FAIL", row["violations"])
            time.sleep(float(os.getenv("EVAL_PAUSE", 30)))
            break
        else:
            print("Stopping (limit reached?). Run again later to resume.")
            break
    if rows:
        report(rows)

if __name__ == "__main__":
    with httpx.Client(base_url=sys.argv[1], timeout=60) as client:
        main(client, int(sys.argv[2]) if len(sys.argv) > 2 else 40)

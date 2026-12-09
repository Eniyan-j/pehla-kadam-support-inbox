"""
Pehla Kadam support inbox: tag every message with one of 8 intents using Claude.

How to run (one time setup):
    pip install anthropic
    export ANTHROPIC_API_KEY=sk-ant-...        # from platform.claude.com
    python classify.py support_messages_200.csv

What it does, step by step:
    1. Reads the CSV (message_id, received_at, message).
    2. Sends the messages to Claude in batches of 50, with the rules in prompt_classify.txt.
    3. Checks the answer: every message_id must come back with one of the 8 allowed intents.
       Anything missing or invalid is sent again on its own.
    4. Writes intents.csv (message_id, intent) and prints the real token usage and cost.
"""

import csv
import json
import sys

import anthropic

# ---- Settings you can change ----------------------------------------------
MODEL = "claude-opus-5-5"   # cheaper options: "claude-sonnet-5-5", "claude-haiku-5-5"
BATCH_SIZE = 50             # messages per API call
# USD per 1 million tokens (input, output), from platform.claude.com/docs/en/about-claude/pricing
PRICES = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}
# ---------------------------------------------------------------------------

INTENTS = {
    "payment_failed", "refund_request", "certificate_not_received", "login_issue",
    "course_access", "price_question", "job_guarantee_question", "stop_messages",
}

client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
SYSTEM_PROMPT = open("prompt_classify.txt", encoding="utf-8").read()
usage = {"input": 0, "output": 0}


def classify_batch(rows):
    """Send one batch of messages, return {message_id: intent}."""
    lines = "\n".join(f"{r['message_id']} | {r['message']}" for r in rows)
    response = client.messages.create(
        model=MODEL,
        max_tokens=8000,
        output_config={"effort": "low"},  # simple task, so keep thinking short and cheap
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": lines}],
    )
    usage["input"] += response.usage.input_tokens
    usage["output"] += response.usage.output_tokens

    text = "".join(b.text for b in response.content if b.type == "text").strip()
    text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        print("Could not read the answer as JSON, will retry these messages:\n", text[:300])
        return {}


def main(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    results = {}

    # First pass: batches of 50
    for i in range(0, len(rows), BATCH_SIZE):
        batch = rows[i:i + BATCH_SIZE]
        results.update(classify_batch(batch))
        print(f"Tagged {min(i + BATCH_SIZE, len(rows))}/{len(rows)}")

    # Check pass: anything missing or not one of the 8 intents gets retried alone
    for r in rows:
        if results.get(r["message_id"]) not in INTENTS:
            print("Retrying", r["message_id"], "got:", results.get(r["message_id"]))
            results.update(classify_batch([r]))

    with open("intents.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["message_id", "intent"])
        for r in rows:
            writer.writerow([r["message_id"], results.get(r["message_id"], "UNKNOWN")])

    price_in, price_out = PRICES[MODEL]
    cost = usage["input"] / 1e6 * price_in + usage["output"] / 1e6 * price_out
    print(f"\nModel: {MODEL}")
    print(f"Input tokens: {usage['input']}, output tokens (includes thinking): {usage['output']}")
    print(f"Cost for {len(rows)} messages: ${cost:.4f}")
    print(f"Cost per 1,000 messages: ${cost / len(rows) * 1000:.4f}")
    print("Wrote intents.csv")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "support_messages_200.csv")

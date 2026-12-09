# Pehla Kadam: automating the support inbox (first pass)

**Output sheet (public, view-only):** https://docs.google.com/spreadsheets/d/1Mk7TPI7gmo2Lkru0DaejKiFRpIjLyXbA9L61G6ONIbA/edit?usp=sharing
The first tab has `message_id, intent, draft_reply` for all 200 messages. The `prompts` tab has both prompts.

## What's in this folder

| File | What it is |
|---|---|
| `pehla_kadam_intents.csv` | **The deliverable.** 200 rows: `message_id, intent, draft_reply`. 10 rows have a draft reply. Import it into Google Sheets. |
| `prompt_classify.txt` | The exact prompt that tags messages (the 8 intents, tie-break rules and examples). |
| `classify.py` | The workflow: a short Python script that sends the messages to Claude with that prompt and writes `intents.csv`. |
| `prompt_replies.txt` | The prompt used to draft the 10 replies. |
| `support_messages_200.csv`, `reply_policy.txt` | The input files from the task. |
| `checks/` | The real test run of the tagging prompt in claude.ai: Claude's raw JSON answer for all 200 messages (`claude_chat_tags_200.json`) and a screenshot (`claude_chat_tagging_test.jpg`). |

## How the workflow works

1. **Read** the CSV of messages.
2. **Batch**: send 50 messages per API call (4 calls for 200), each line written as `M001 | message text`. Batching is much cheaper than one call per message, because the long instructions are sent once per 50 messages instead of once per message.
3. **Classify**: Claude follows `prompt_classify.txt` and replies with JSON only: `{"M001": "price_question", ...}`.
4. **Validate**: the script checks that every message ID came back and that each intent is one of the 8 allowed values. Anything missing or invalid is sent again on its own.
5. **Write** `intents.csv` and print the real token count and cost.

### How to run it

```
pip install anthropic
export ANTHROPIC_API_KEY=sk-ant-...      # create one at platform.claude.com
python classify.py support_messages_200.csv
```

Run it from this folder, because it reads `prompt_classify.txt` from the same place. To compare its output with the submitted labels:

```
python -c "import csv;a={r['message_id']:r['intent'] for r in csv.DictReader(open('intents.csv'))};b={r['message_id']:r['intent'] for r in csv.DictReader(open('pehla_kadam_intents.csv'))};d=[k for k in a if a[k]!=b[k]];print(len(d),'differences',d)"
```

### Making changes on a live call

- **Change the model**: edit `MODEL = ...` near the top of `classify.py` (Opus, Sonnet or Haiku).
- **Fix a wrong label**: add the message as a new example line under `Examples:` in `prompt_classify.txt`, or add a tie-break rule.
- **Add a 9th intent**: add it to the list in `prompt_classify.txt` *and* to the `INTENTS` set in `classify.py`. If you skip the second step, the validator rejects it.

## Results

| Intent | Count |
|---|---|
| price_question | 34 |
| stop_messages | 33 |
| refund_request | 26 |
| login_issue | 25 |
| certificate_not_received | 24 |
| job_guarantee_question | 23 |
| payment_failed | 19 |
| course_access | 16 |
| **Total** | **200** |

## Checking the prompt for real

On 9 Dec 2026 I pasted `prompt_classify.txt` and all 200 messages (in the `M001 | message` format) into a fresh claude.ai chat (Claude Opus 5.5). It answered with JSON only, as the prompt asks. **All 200 of its tags matched `pehla_kadam_intents.csv`: 200/200, 0 differences.** The raw answer and a screenshot are in `checks/`.

## Judgement calls (where a grader could reasonably disagree)

| Message | My label | Why | Other possible label |
|---|---|---|---|
| "paisa kat gaya but course nahi khula" (M010, M152, M160) | payment_failed | Money left the account but the purchase didn't register. The policy's payment rule (5-7 day reversal, ask for UPI ID) is the right reply. | course_access |
| "UPI se pay kiya, amount deducted, access nahi mila" (M080, M137, M174) | payment_failed | Same reasoning | course_access |
| "I paid 249 but it shows payment pending" (M085, M117, M195) | payment_failed | The payment is stuck | course_access |
| "module 3 locked even after payment" (6 messages) | course_access | The payment worked (earlier modules are open). Only some content is locked. | payment_failed |
| "course khul nahi raha app me" (5 messages) | course_access | Says the course won't open, not that they can't log in | login_issue |
| "app me login karte hi logout ho jata hai" | login_issue | Can't stay logged in | course_access |
| "Please cancel my order and return my money" | refund_request | Asks for money back | payment_failed |
| "I want refund, course not useful" | refund_request | Asks for money back | |
| "certificate download link not working" | certificate_not_received | They don't have a usable certificate | course_access |
| "after certificate will companies call me" | job_guarantee_question | Asking about job outcomes | certificate_not_received |
| "Data Analytics course itna mehenga kyun hai", EMI, discount | price_question | | |
| "remove my number", "mat bhejo message baar baar" | stop_messages | | |

## The 10 draft replies

All replies are under 60 words, use Hinglish where the customer wrote Hinglish, and have no emojis.

| ID | Intent | Customer | Draft reply |
|---|---|---|---|
| M001 | price_question | price kya hai spoken english ka | Spoken English course ki fees Rs 249 hai. Abhi koi discount code available nahi hai. Kuch aur jaanna ho to batayiye. |
| M004 | stop_messages | mat bhejo message baar baar | Aapko unsubscribe kar diya gaya hai. |
| M005 | certificate_not_received | Test pass kiya, certificate kab milega? | Congratulations on passing! Final test pass karne ke 24 ghante ke andar certificate issue ho jata hai. Agar 24 ghante ho gaye hain aur abhi tak nahi mila, to apna registered email ya phone number bhejiye, hum check karenge. |
| M006 | login_issue | otp nahi aa raha login ke liye | Sorry for the trouble. Please check karein ki number sahi hai aur network theek hai, phir 2 minute baad Resend OTP try karein. Agar phir bhi OTP nahi aaye, to apna registered phone number bhejiye, hum aapka account check karenge. |
| M010 | payment_failed | paisa kat gaya but course nahi khula | Sorry for the trouble. Agar paisa kat gaya hai par payment complete nahi hua, to amount 5-7 working days me automatically aapke account me wapas aa jayega. Please apna UPI transaction ID bhejiye, taaki hum isse check kar sakein. |
| M012 | refund_request | refund process kya hai? 3 din pehle liya tha | Aapne 3 din pehle course liya hai, to full refund mil sakta hai agar course ka 30% se kam dekha gaya hai. Apna order ID bhejiye, hum check karke refund shuru karenge. Agar 30% se zyada dekh liya hai, to refund nahi ho payega, par hum aapko dusre course me switch kar sakte hain. |
| M024 | price_question | EMI option hai kya 1499 wale course pe | Data Analytics Pro course ki fees Rs 1,499 hai. Abhi EMI option available nahi hai aur koi discount code bhi nahi chal raha. Kuch aur madad chahiye to batayiye. |
| M042 | course_access | videos are not loading | Sorry about that. Please check your internet connection, update the app and reopen the lesson. If the videos still do not load, send us the course name and a screenshot of the error, and we will fix it for you. |
| M046 | job_guarantee_question | 100% job guarantee hai na? | Hum job, placement ya internship ki guarantee nahi dete. Course aapko practical skills, practice exercises aur ek certificate deta hai, jo aapki job search me kaam aa sakta hai. |
| M114 | refund_request | I want refund, course not useful | Sorry the course did not meet your needs. We give a full refund within 7 days of purchase if less than 30% of the course has been watched. Please share your order ID so we can check. If not, we can switch you to another course instead. |

## Cost per 1,000 messages

Prices are from Anthropic's pricing page (checked 9 Dec 2026), in USD per million tokens.

**Token estimate for 1,000 messages (20 calls of 50 messages):**

- Instructions: the prompt is about 2,900 characters, which is about 1,000 tokens. Sent 20 times, that is 20,000 tokens.
- Messages: about 51 characters per line, which is about 17 tokens. For 1,000 messages that is 17,000 tokens.
- **Input total: about 37,000 tokens.**
- Output: the JSON answer is about 12 tokens per message (12,000), plus short "thinking" at low effort (I assumed about 300 tokens per call, so 6,000).
- **Output total: about 18,000 tokens.**

| Model | Input $/M | Output $/M | Cost per 1,000 messages | With Batch API (50% off) |
|---|---|---|---|---|
| Claude Opus 5.5 (script default) | 4.00 | 20.00 | 0.037×4 + 0.018×20 = **$0.51** | $0.25 |
| Claude Sonnet 5.5 | 2.00 | 10.00 | **$0.25** | $0.13 |
| Claude Haiku 5.5 | 0.10 | 0.50 | **$0.013** | $0.007 |

So it costs well under $1 per 1,000 messages on any model. Drafting replies is not included: replies run about 60 output tokens each, which would add roughly $1.50 per 1,000 messages on Opus 5.5 if every message got a draft.

**Caveat:** these numbers are estimates. I used about 3 characters per token, and thinking length varies. The script prints the real token counts and cost when you run it, so use those numbers once it has run.

## Honest limits / what I could not do

- **The submitted labels were not produced by running `classify.py`.** There was no API key in my environment. The labels in `pehla_kadam_intents.csv` came from Claude reading every message and applying the same rules and tie-breaks that are in the prompt. The script is written and syntax-checked, but it has not been run end to end. *(Update this line if you run it.)* The prompt itself has been tested: run by hand in claude.ai on all 200 messages, it gave 200/200 the same tags (see "Checking the prompt for real").
- **The cost is estimated, not measured**, because the script has not run through the API. The claude.ai test does not report token counts.
- The dataset is very repetitive: the 200 messages are about 40 phrasings with filler like "urgent", "pls reply" or "sir" added. Accuracy on real WhatsApp traffic (typos, voice-note text, several issues in one message) would be lower.
- Each message gets exactly one intent, as the task asks. A message with two issues loses one of them.
- The policy has no rules for login or course-access problems, so those two replies are generic troubleshooting. They promise nothing about timelines.
- There is no confidence score or human review step. A real deployment should send low-confidence or ambiguous messages (the payment versus access cases above) to a person.

## What I threw away

- **Keyword rules** (for example, "if it contains 'refund' then refund_request"). They break on cases like "paisa kat gaya", which contains no payment keyword, and on mixed Hinglish.
- **One API call per message.** It is simpler, but about 10 to 20 times more input tokens because the instructions are resent every time.
- **Drafting replies for all 200.** The task asked for 10, and replies for every message would multiply the cost.

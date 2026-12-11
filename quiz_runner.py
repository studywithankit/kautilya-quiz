"""
GitHub Actions quiz runner - posts ONE batch for the current slot and exits.
Handles both channels via environment variables (CHANNEL, TG_CHAT_ID, STATE_FILE, SLOT_MINUTES).
State is saved to a JSON file which the workflow commits back to the repo.

Environment:
  TG_TOKEN      (secret)  Telegram bot token
  TG_CHAT_ID    (secret)  target channel id, e.g. -1005786728837
  CHANNEL       science or ssc
  STATE_FILE    quiz_state_science.json / quiz_state_ssc.json
  SLOT_MINUTES  60 (science) or 30 (ssc)
  POST_GAP      seconds between polls (default 10)
  QUIZ_TZ       IANA timezone (default Asia/Kolkata)
  DRY_RUN       1 = print only, no posting and no state change
"""

import hashlib
import json
import os
import random
import time
from datetime import date, datetime

from zoneinfo import ZoneInfo

TOKEN = os.environ["TG_TOKEN"]
CHAT = os.environ["TG_CHAT_ID"]
CHANNEL = os.getenv("CHANNEL", "science")
SLOT_MINUTES = int(os.getenv("SLOT_MINUTES", "60"))
POST_GAP = int(os.getenv("POST_GAP", "10"))
TZ = ZoneInfo(os.getenv("QUIZ_TZ", "Asia/Kolkata"))
DRY_RUN = os.getenv("DRY_RUN", "0") == "1"

HERE = os.path.dirname(os.path.abspath(__file__))
API = f"https://api.telegram.org/bot{TOKEN}"
BANK_FILE = os.path.join(HERE, "quiz_bank_generated.json")
STATE_FILE = os.path.join(HERE, os.getenv("STATE_FILE", "quiz_state_science.json"))

START_HOUR, END_HOUR, END_MINUTE = 7, 21, 30
BATCH_SIZE = 20
REPEAT_DAYS = 30


def api(method, payload=None, retries=6):
    import requests

    url = f"{API}/{method}"
    for attempt in range(retries):
        try:
            r = requests.post(url, json=payload, timeout=30) if payload else requests.get(url, timeout=30)
            data = r.json()
        except Exception as exc:
            print(f"network error on {method}: {exc}")
            time.sleep(5 * (attempt + 1))
            continue
        if data.get("ok"):
            return data["result"]
        desc = data.get("description", "")
        retry_after = int((data.get("parameters") or {}).get("retry_after", 0) or 0)
        if "Too Many Requests" in desc or retry_after > 0:
            wait = max(retry_after, 1) + 5
            print(f"rate limited, waiting {wait}s (retry {attempt+1}/{retries})")
            time.sleep(wait)
            continue
        raise RuntimeError(f"Telegram error: {desc}")
    raise RuntimeError("rate-limit retries exhausted")


def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"used": {}, "slots": []}


def save_state(state):
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    os.replace(tmp, STATE_FILE)


def qhash(q):
    return hashlib.sha1(" ".join(q.split()).encode("utf-8")).hexdigest()[:16]


def eligible(state, q, today):
    rec = state["used"].get(qhash(q))
    if not rec:
        return True
    if rec == today:
        return False
    return (date.fromisoformat(today) - date.fromisoformat(rec)).days >= REPEAT_DAYS


def send_text(text):
    return api("sendMessage", {"chat_id": CHAT, "text": text})


def send_poll(subject, num, item):
    q, opts, ans, exp = item
    payload = {
        "chat_id": CHAT,
        "question": f"[{subject}] Q{num}. {q}"[:300],
        "options": [str(o)[:100] for o in opts[:4]],
        "correct_option_id": ans,
        "is_anonymous": True,
        "type": "quiz",
        "allows_multiple_answers": False,
    }
    if exp:
        payload["explanation"] = str(exp)[:200]
    return api("sendPoll", payload)


def main():
    now = datetime.now(TZ)
    today = now.date().isoformat()
    hour, minute = now.hour, now.minute

    print(f"Runner time: {now:%Y-%m-%d %H:%M:%S %Z} | channel={CHANNEL} slot_minutes={SLOT_MINUTES}")

    if hour < START_HOUR or hour > END_HOUR or (hour == END_HOUR and minute > END_MINUTE):
        print("Outside quiz window. Nothing to do.")
        return

    if SLOT_MINUTES == 60:
        if minute != 0:
            print("Science channel posts on the hour only. Nothing to do.")
            return
        slot = f"{today}_{hour:02d}"
        idx = hour - START_HOUR
        subject = "CurrentAffairs" if hour == 8 else None
    else:
        half = "00" if minute < 30 else "30"
        slot = f"{today}_{hour:02d}-{half}"
        idx = (hour - START_HOUR) * 2 + (0 if half == "00" else 1)
        subject = "CurrentAffairs" if (hour == 8 and half == "00") else None

    state = load_state()
    if slot in state["slots"]:
        print(f"Slot {slot} already completed. Skipping (no duplicate posts).")
        return

    with open(BANK_FILE, encoding="utf-8") as f:
        bank = json.load(f)
    subjects = list(bank.keys())
    if subject is None:
        subject = subjects[idx % len(subjects)]

    pool = [q for q in bank[subject] if eligible(state, q[0], today)]
    if not pool:
        print(f"No eligible questions for {subject}. Skipping slot.")
        return
    picked = random.sample(pool, min(BATCH_SIZE, len(pool)))

    print(f"Slot {slot}: {subject}, {len(picked)} questions")

    if DRY_RUN:
        for i, item in enumerate(picked, 1):
            print(f"{i}. {item[0]}")
        print("DRY RUN - nothing posted, state unchanged.")
        return

    me = api("getMe")
    print(f"Connected as @{me.get('username')}")

    send_text(f"QUIZ STARTING - {subject}\n{today} | {slot.split('_')[1]}\n{len(picked)} questions. Answer each one.")
    for i, item in enumerate(picked, 1):
        send_poll(subject, i, item)
        print(f"  posted {i}/{len(picked)}")
        if i < len(picked):
            time.sleep(POST_GAP)

    notice = f"NEXT QUIZ NOTICE\nToday's {CHANNEL} quizzes are done for now.\nMore questions tomorrow from {START_HOUR:02d}:00 IST."
    send_text(notice)

    state["slots"].append(slot)
    for item in picked:
        state["used"][qhash(item[0])] = today
    state["slots"] = state["slots"][-2000:]
    save_state(state)
    print("State saved.")


if __name__ == "__main__":
    main()

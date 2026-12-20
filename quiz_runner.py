"""One scheduled publication per due channel. All clock calculations use IST."""
import hashlib
import json
import os
import random
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bilingual
from quiz_bank import QUESTIONS

IST = timezone(timedelta(hours=5, minutes=30))
PROFILES = {"science": 60, "ssc": 30}
ORDER = "English Reasoning Maths StaticGK History Polity Economy Computer Geography Environment Physics Chemistry Biology CurrentAffairs Science".split()
GAP = 20


def slot(now, step):
    minute = now.hour * 60 + now.minute
    if not 420 <= minute < (1290 if step == 60 else 1320):
        return None
    return now.replace(minute=now.minute // step * step, second=0, microsecond=0)


def digest(q):
    return hashlib.sha256(" ".join(q.split()).encode()).hexdigest()[:24]


def choose(state, tick):
    day = tick.date()
    start = state.get("next", 0)
    used = state["used"]
    threshold = (day - timedelta(days=30)).isoformat()
    used = {k:v for k,v in used.items() if v > threshold}
    remaining = ORDER[start:] + ORDER[:start]
    if (tick.hour, tick.minute) == (8, 0):
        remaining = ["CurrentAffairs"] + remaining
    for subject in remaining:
        pool = [r for r in QUESTIONS[subject] if digest(r[0]) not in used]
        if len(pool) >= 20:
            batch = random.sample(pool, 20)
            state["used"] = used
            for row in batch:
                used[digest(row[0])] = day.isoformat()
            state["next"] = (ORDER.index(subject) + 1) % len(ORDER)
            state["slot"] = tick.isoformat()
            return subject, batch
    raise RuntimeError("No full batch is eligible within the 30-day rule")


def payload(chat, row):
    return dict(chat_id=chat, options=[o.strip() for o in row[1]],
                correct_option_id=row[2], is_anonymous=True, type="quiz",
                allows_multiple_answers=False)


class Telegram:
    def __init__(self):
        import requests
        self.http = requests.Session()
        self.url = "https://api.telegram.org/bot" + os.environ["TG_TOKEN"].strip() + "/"

    def call(self, method, body, log=None):
        for _ in range(4):
            try:
                response = self.http.post(self.url + method, json=body, timeout=30).json()
            except Exception:
                # Do not log the request URL or resend an ambiguous poll.
                raise RuntimeError("Telegram connection failed during " + method) from None
            if response.get("ok"):
                return response["result"]
            code = response.get("error_code")
            if code != 429:
                raise RuntimeError(f"Telegram {method} failed ({code})")
            time.sleep(min(90, response.get("parameters", {}).get("retry_after", 5) + 1))
        raise RuntimeError("Telegram throttled " + method)


def reserve(channel, now):
    tick = slot(now, PROFILES[channel])
    if tick is None:
        print(channel, "outside publishing hours")
        return
    path = Path("quiz_state_" + channel + ".json")
    state = json.loads(path.read_text()) if path.exists() else {"used": {}}
    if state.get("slot", "") >= tick.isoformat():
        print(channel, "already reserved", tick.isoformat())
        return
    chat = os.environ["TG_CHAT_" + channel.upper()].strip()
    if chat.isdigit():
        chat = "-100" + chat
    api = Telegram()
    details = api.call("getChat", {"chat_id": chat})
    marker = "science" if channel == "science" else "ssc"
    if details["type"] != "channel" or marker not in details["title"].lower():
        raise RuntimeError("Check channel mapping for " + channel)
    subject, batch = choose(state, tick)
    for i, row in enumerate(batch, 1):
        bilingual.prepare(payload(chat, row), row[0], f"[{subject}] Q{i}.")
    # Persist the slot before delivery. A cancelled run cannot replay the same polls.
    path.write_text(json.dumps(state, sort_keys=True, indent=1) + "\n")
    subprocess.run(["git", "add", "--", str(path)], check=True)
    subprocess.run(["git", "commit", "-qm", f"Reserve {channel} quiz {tick:%Y-%m-%d %H:%M} IST"], check=True)
    subprocess.run(["git", "push", "origin", "HEAD:main"], check=True)
    return api, chat, subject, batch, tick


def publish(channel, plan):
    api, chat, subject, batch, tick = plan
    print(channel, subject, tick.isoformat(), "posting", len(batch))
    api.call("sendMessage", {"chat_id":chat, "text":f"आज की प्रश्नोत्तरी / Daily Quiz • {subject}\n{tick:%d %b %Y · %H:%M} IST · 20 प्रश्न / questions"})
    problems = []
    for i, row in enumerate(batch, 1):
        result = bilingual.send_poll(api, payload(chat, row), row[0], f"[{subject}] Q{i}.", log=problems.append)
        print(channel, i, "published", result["message_id"])
        if i < len(batch):
            time.sleep(GAP)
    nxt = tick + timedelta(minutes=PROFILES[channel])
    if slot(nxt, PROFILES[channel]) is None:
        nxt = (tick + timedelta(days=1)).replace(hour=7, minute=0)
    api.call("sendMessage", {"chat_id":chat, "text":f"प्रश्नोत्तरी पूरी हुई / Quiz complete · {subject}\nअगली प्रश्नोत्तरी / Next quiz · {nxt:%d %b %H:%M} IST"})
    if problems:
        raise RuntimeError(f"{len(problems)} explanations failed")


def main():
    now = datetime.now(IST)
    print("Publishing check", now.isoformat())
    failed = []
    with ThreadPoolExecutor(max_workers=2) as workers:
        jobs = {}
        for channel in PROFILES:
            try:
                plan = reserve(channel, now)
                if plan:
                    jobs[channel] = workers.submit(publish, channel, plan)
            except Exception as exc:
                print(channel, "setup failed:", exc)
                failed.append(channel)
        for channel, job in jobs.items():
            try:
                job.result()
            except Exception as exc:
                print(channel, "publication failed:", exc)
                failed.append(channel)
    if failed:
        raise SystemExit("Check failed channels: " + ", ".join(failed))


if __name__ == "__main__":
    main()

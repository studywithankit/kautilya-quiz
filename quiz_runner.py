"""Coordinated production publisher. All clock calculations use IST."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bilingual
from challenges import SUBJECTS_HI, label
from ledger import transaction
from rotation import BATCH, IST, POOL, PROFILES, reserve, finish, slot

GAP = 20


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
        for attempt in range(4):
            try:
                response = self.http.post(self.url + method, json=body, timeout=30).json()
            except Exception:
                if method in ("getChat","getMe","getChatMember") and attempt < 2:
                    time.sleep(2)
                    continue
                # Never log credentials or resend an ambiguous message.
                raise RuntimeError("Telegram connection failed during " + method) from None
            if response.get("ok"):
                return response["result"]
            code = response.get("error_code")
            if code != 429:
                raise RuntimeError(f"Telegram {method} failed ({code})")
            time.sleep(min(90, response.get("parameters", {}).get("retry_after", 5) + 1))
        raise RuntimeError("Telegram throttled " + method)


def connect(channel):
    chat = os.environ["TG_CHAT_" + channel.upper()].strip()
    if chat.isdigit():
        chat = "-100" + chat
    api = Telegram()
    details = api.call("getChat", {"chat_id": chat})
    if details["type"] != "channel" or channel not in details["title"].lower():
        raise RuntimeError("Check channel mapping for " + channel)
    return api, details["id"]


def polls(chat, job):
    subject = job["subject"]
    for i, key in enumerate(job["keys"], 1):
        row = POOL[subject][key]
        yield payload(chat,row), row[0], label(subject,i,len(job["keys"]))


def make_plan(states, connections, now, feature=False, force=False, count=BATCH):
    jobs = {}
    for ch, (_, chat) in connections.items():
        job = reserve(states, ch, now, feature, force, count)
        if job:
            for params in polls(chat, job):
                bilingual.prepare(*params)
            jobs[ch] = job
    if len({j["subject"] for j in jobs.values()}) != len(jobs):
        raise RuntimeError("Conflicting reservations")
    return jobs


def publish(channel, connection, job, gap=GAP):
    api, chat = connection
    subject = job["subject"]
    name = SUBJECTS_HI[subject]+" / "+subject
    count = len(job["keys"])
    tick = datetime.fromisoformat(job["slot"])
    messages, problems = [], []
    # Allow enough room for a final in-flight request before the lease expires.
    deadline = datetime.fromisoformat(job["until"]) - timedelta(minutes=2)
    print(channel, subject, tick.isoformat(), "posting", len(job["keys"]))
    try:
        if not job["feature"]:
            rounds_hi = " 4 दौर हैं, हर दौर में 5 सवाल।" if count==20 else ""
            rounds_en = " Play 4 rounds of 5." if count==20 else ""
            api.call("sendMessage", {"chat_id":chat, "text":(
                f"🎯 {name}\nहर सही जवाब पर खुद को 1 अंक दो।{rounds_hi}\n"
                f"Give yourself 1 point per correct answer.{rounds_en}\n"
                f"{tick:%d %b %Y · %H:%M} IST · {count} प्रश्न / questions")})
        for i, params in enumerate(polls(chat,job), 1):
            if i > 1:
                time.sleep(gap)
            if datetime.now(IST) >= deadline:
                raise RuntimeError("Publication window ended")
            result = bilingual.send_poll(api,*params,log=problems.append)
            messages.append(result["message_id"])
            print(channel,i,"published",result["message_id"],flush=True)
        if not job["feature"]:
            nxt = tick + timedelta(minutes=PROFILES[channel])
            if slot(nxt, PROFILES[channel]) is None:
                nxt = (tick + timedelta(days=1)).replace(hour=7,minute=0)
            api.call("sendMessage", {"chat_id":chat, "text":(
                f"🏁 {name}\n{count} में कितने सही हुए? एक मुश्किल सवाल की वजह अपने शब्दों में बताओ, फिर कल उसे दोबारा हल करो।\n"
                f"What was your score out of {count}? Explain one tricky answer in your own words and try it again tomorrow.\n"
                f"अगली प्रश्नोत्तरी / Next quiz · {nxt:%d %b %H:%M} IST")})
    except Exception as exc:
        print(channel,"publication interrupted",type(exc).__name__)
        problems.append("interrupted")
    return messages,len(problems)


def run(channels=tuple(PROFILES), feature=False, force=False, gap=GAP, count=BATCH):
    now = datetime.now(IST)
    requested = [ch for ch in channels if feature or force or slot(now, PROFILES[ch])]
    if not requested:
        return {}
    failed, results, connections = [], {}, {}
    with ThreadPoolExecutor(max_workers=2) as workers:
        pending = {ch:workers.submit(connect,ch) for ch in requested}
        for ch, future in pending.items():
            try:
                connections[ch] = future.result()
            except Exception as exc:
                print(ch,"channel verification failed",type(exc).__name__)
                failed.append(ch)
        if len({chat for _,chat in connections.values()}) != len(connections):
            raise RuntimeError("Both channel IDs must be different")
        if feature and failed:
            raise RuntimeError("Check channel access before publishing")
        jobs = transaction("Reserve distinct quiz subjects and questions",
                           lambda states:make_plan(states,connections,datetime.now(IST),feature,force,count))
        for ch in connections:
            if ch not in jobs:
                print(ch,"already claimed, busy or no eligible batch")
        pending = {ch:workers.submit(publish,ch,connections[ch],job,gap) for ch,job in jobs.items()}
        for ch, future in pending.items():
            results[ch] = future.result()
            if results[ch][1]:
                failed.append(ch)
    if jobs:
        def record(states):
            for ch,job in jobs.items():
                finish(states,ch,job,*results[ch])
        transaction("Record Telegram quiz delivery receipts",record)
    if failed:
        raise RuntimeError("Check failed channels: "+", ".join(failed))
    return jobs


if __name__ == "__main__":
    run()

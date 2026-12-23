"""Pure scheduling rules for both local and Actions publishers."""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import hashlib
import random
import re
import unicodedata

import bilingual
from challenges import FEATURED, SUBJECTS_HI
from quiz_bank import QUESTIONS

IST = timezone(timedelta(hours=5, minutes=30))
PROFILES = {"science": 60, "ssc": 30}
ORDER = list(SUBJECTS_HI)  # preserves the index in legacy state files
BATCH = 20
OWN_DAYS, CROSS_DAYS = 30, 2
LEASE = timedelta(minutes=25)


def slot(now, step):
    minute = now.hour * 60 + now.minute
    if not 420 <= minute < (1290 if step == 60 else 1320):
        return None
    return now.replace(minute=now.minute // step * step, second=0, microsecond=0)


@lru_cache(maxsize=None)
def digest(q):
    # Preserve the existing 30-day history when the display changes.
    return hashlib.sha256(" ".join(q.split()).encode()).hexdigest()[:24]


def normalized(q):
    s = unicodedata.normalize("NFC", bilingual.normal_digits(q)).casefold()
    return " ".join(re.sub(r"^\[[^]]+\]\s*", "", s).split()).rstrip(" ?।:")


def build_index():
    # Also group different English spellings that share exactly the same Hindi prompt.
    groups = defaultdict(set)
    pool = {}
    for subject in ORDER:
        pool[subject] = {}
        for row in QUESTIONS[subject]:
            q = row[0]
            key = digest(q)
            for lang, text in (("en", q), ("hi", bilingual.HINDI[q])):
                groups[lang, normalized(text)].add(key)
            pool[subject][key] = row
    aliases = defaultdict(set)
    for ids in groups.values():
        if len(ids) > 1:
            for key in ids:
                aliases[key].update(ids)
    return pool, aliases


POOL, ALIASES = build_index()
WEIGHTS = {s: len(rows)//BATCH for s, rows in POOL.items()}


def latest(state):
    if state.get("subject"):
        return state["subject"]
    if state.get("slot") and "next" in state:
        return ORDER[(state["next"]-1) % len(ORDER)]
    return None


def recent(state, day, days):
    cutoff = (day-timedelta(days=days)).isoformat()
    return {k:v for k,v in state.get("used", {}).items() if v > cutoff}


def active(job, now):
    return job["status"] == "reserved" and job["until"] > now.isoformat()


def blocked_subjects(states, now):
    # Keep the most recent subject locked even if the other channel missed a run.
    blocked = {latest(s) for s in states.values()}
    for state in states.values():
        for job in state.get("jobs", [])[-6:]:
            if active(job, now) or job["started"] >= (now-timedelta(minutes=60)).isoformat():
                blocked.add(job["subject"])
    return blocked


def candidates(states, channel, now, tick, feature=False, count=BATCH):
    state = states[channel]
    other = states["ssc" if channel == "science" else "science"]
    unavailable = blocked_subjects(states, now)
    day = now.date()
    own = recent(state, day, OWN_DAYS)
    seen = set(own) | set(recent(other, day, CROSS_DAYS))
    for key, aliases in ALIASES.items():
        if key in seen:
            seen.update(aliases)

    start = state.get("next", 0)
    order = ORDER[start:] + ORDER[:start]
    credits = {s:state.get("credits", {}).get(s,0)+WEIGHTS[s] for s in order}
    # Smooth weighted rotation avoids using up all small subjects early in the month.
    order.sort(key=lambda s: credits[s], reverse=True)
    if feature:
        order = ["Physics" if channel == "science" else "Maths"]
    elif (tick.hour, tick.minute) == (8,0):
        preferred = "science" if day.toordinal() % 2 else "ssc"
        if preferred == channel:
            order.insert(0,"CurrentAffairs")
        else:
            unavailable.add("CurrentAffairs")

    for subject in order:
        if subject in unavailable:
            continue
        pool = POOL[subject]
        if feature:
            key = digest(FEATURED[subject][1])
            if key in seen:
                continue
            keys = [key]
        else:
            eligible = [k for k in pool if k not in seen]
            if len(eligible) < count:
                continue
            random.shuffle(eligible)
            keys, skip = [], set()
            for key in eligible:
                if key not in skip:
                    keys.append(key)
                    skip.update(ALIASES.get(key, ()))
                    if len(keys) == count:
                        break
            if len(keys) < count:
                continue
            credits[subject] -= sum(WEIGHTS.values())
        return subject, keys, credits, own
    return None


def reserve(states, channel, now, feature=False, force=False, count=BATCH):
    """Called inside a shared compare-and-swap transaction, never while sending."""
    if count < 1:
        raise ValueError("A quiz must contain at least one question")
    now = now.astimezone(IST).replace(microsecond=0)
    tick = slot(now, PROFILES[channel])
    state = states[channel]
    if feature:
        if state.get("feature_v1"):
            return
        tick = now
    elif tick is None:
        if not force:
            return
        tick = now.replace(minute=now.minute//PROFILES[channel]*PROFILES[channel],
                           second=0)
    if not feature and state.get("slot", "") >= tick.isoformat():
        return
    jobs = state.get("jobs", [])
    if any(active(job, now) for job in jobs):
        return
    choice = candidates(states, channel, now, tick, feature, count)
    if choice is None:
        return  # no subject substitution that breaks the exclusions
    subject, keys, credits, own = choice
    for job in jobs:
        if job["status"] == "reserved":
            job["status"] = "expired"
    job = dict(subject=subject, started=now.isoformat(), until=(now+LEASE).isoformat(),
               slot=tick.isoformat(), status="reserved", keys=keys, feature=feature)
    state["jobs"] = jobs[-59:] + [job]
    state["subject"] = subject
    state["used"] = own
    own.update(dict.fromkeys(keys, now.date().isoformat()))
    if feature:
        state["feature_v1"] = now.isoformat()
    else:
        state.update(next=(ORDER.index(subject)+1)%len(ORDER), slot=tick.isoformat(),
                     credits=credits)
    return job


def finish(states, channel, job, messages, errors):
    for entry in states[channel]["jobs"]:
        if entry["started"] == job["started"] and entry["keys"] == job["keys"]:
            entry.update(messages=messages, errors=errors,
                         status="published" if not errors and len(messages)==len(job["keys"]) else "partial")
            return
    raise RuntimeError("Reservation missing, check message history")

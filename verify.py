import sys
import contextlib
import io
from pathlib import Path
from datetime import datetime, timedelta
sys.path.insert(0, str(Path(__file__).resolve().parent))
from quiz_runner import bilingual, make_plan, payload, polls, publish
from rotation import IST, PROFILES, QUESTIONS, digest, finish, latest, reserve, slot, POOL

count = 0
for subject, rows in QUESTIONS.items():
    for row in rows:
        q, opts, answer, exp = row
        p, body, spoiler = bilingual.prepare(payload("offline", row), q, f"[{subject}] Q20.")
        assert q in (body or p["question"])
        assert 0 <= answer < len(opts) and p["correct_option_ids"] == [answer]
        assert all(0 < bilingual.size(o) <= 100 for o in p["options"])
        assert len(set(p["options"])) == len(opts)
        assert bilingual.size(p["question"]) <= 300 and bilingual.size(body or "") <= 4096
        assert bilingual.size(p["explanation"]) <= 200 and (spoiler or p["explanation"]).endswith(exp)
        assert bilingual.size(spoiler or "") < 4000
        visible = ''.join([body or '',spoiler or '',p['question'],p['explanation'],*p['options']])
        assert not any(c.isdecimal() and not c.isascii() for c in visible)
        assert '20/20' in visible
        count += 1
assert count == 20963
print(count, "bilingual questions validated")

def empty():
    return {ch:{"used":{}} for ch in PROFILES}

base = datetime(2026,1,1,7,tzinfo=IST)
for channel, step in PROFILES.items():
    ticks = {slot(base.replace(hour=0) + timedelta(minutes=m), step) for m in range(1440)}
    ticks.discard(None)
    assert len(ticks) == (15 if step == 60 else 30)

def exercise(days):
    states=empty()
    topics={ch:set() for ch in states}
    appearances={}
    batches=0
    for day in range(days):
        for step in range(30):
            tick=base+timedelta(days=day,minutes=30*step)
            for channel in (list(PROFILES) if day%2 else list(reversed(PROFILES))):
                if channel=="science" and step%2:
                    continue
                prev=latest(states[channel])
                job=reserve(states,channel,tick)
                assert job, (tick,channel)
                assert job["subject"]!=prev and len(set(job["keys"]))==20
                assert latest(states["science"])!=latest(states["ssc"])
                assert not reserve(states,channel,tick+timedelta(minutes=5))
                for key in job["keys"]:
                    for owner in PROFILES:
                        assert day-appearances.get((owner,key),-1000)>=(30 if owner==channel else 2)
                    appearances[channel,key]=day
                topics[channel].add(job["subject"])
                finish(states,channel,job,list(range(20)),0)
                assert not reserve(states,channel,tick+timedelta(minutes=15))
                batches+=1
    print(batches,"batches, no simultaneous subject or recent question conflicts",
          {ch:len(v) for ch,v in topics.items()})

exercise(65 if "--extended" in sys.argv else 2)
states=empty()
states["science"].update(next=14,slot=(base-timedelta(days=1)).isoformat())
assert latest(states["science"])=="CurrentAffairs"
assert reserve(states,"ssc",base.replace(hour=8))["subject"]!="CurrentAffairs"
states=empty()
first=reserve(states,"ssc",base+timedelta(minutes=25))
assert not reserve(states,"ssc",base+timedelta(minutes=30))
second=reserve(states,"ssc",base+timedelta(minutes=55))
assert first["status"]=="expired" and first["subject"]!=second["subject"]
states=empty()
states["ssc"]["used"]={k:base.date().isoformat() for p in POOL.values() for k in p}
assert not reserve(states,"ssc",base)
assert not reserve(states,"science",base)
class Fake:
    def __init__(self):
        self.posts=[]
    def call(self, method, body, log=None):
        self.posts.append((method,body))
        return {"message_id":len(self.posts)}

for feature in [False,True]:
    local={ch:(Fake(),ch) for ch in PROFILES}
    states=empty()
    jobs=make_plan(states,local,datetime.now(IST),feature,True)
    assert len(jobs)==2 and jobs["science"]["subject"]!=jobs["ssc"]["subject"]
    for ch,job in jobs.items():
        with contextlib.redirect_stdout(io.StringIO()):
            messages,errors=publish(ch,local[ch],job,0)
        assert not errors and len(messages)==(1 if feature else 20)
        finish(states,ch,job,messages,errors)
        assert all(body["chat_id"]==ch for _,body in local[ch][0].posts)
        assert not reserve(states,ch,datetime.now(IST),feature,True)
print("Offline delivery, exhaustion, restart and older state checks passed")

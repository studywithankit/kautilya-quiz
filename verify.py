import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from quiz_runner import IST, PROFILES, QUESTIONS, bilingual, choose, datetime, digest, payload, slot, timedelta

count = 0
for subject, rows in QUESTIONS.items():
    for row in rows:
        q, opts, answer, exp = row
        p, body, spoiler = bilingual.prepare(payload("offline", row), q, f"[{subject}] Q20.")
        assert q in (body or p["question"])
        assert 0 <= answer < len(opts) and p["correct_option_ids"] == [answer]
        assert all(0 < bilingual.size(o) <= 100 for o in p["options"])
        assert bilingual.size(p["question"]) <= 300 and bilingual.size(body or "") <= 4096
        assert bilingual.size(p["explanation"]) <= 200 and (spoiler or p["explanation"]).endswith(exp)
        assert bilingual.size(spoiler or "") < 4000
        count += 1
assert count == 20961
for channel, step in PROFILES.items():
    base = datetime(2026, 1, 1, tzinfo=IST)
    ticks = {slot(base + timedelta(minutes=m), step) for m in range(1440)}
    ticks.discard(None)
    assert len(ticks) == (15 if step == 60 else 30)
    print(channel, len(ticks), "daily slots")
    state = {"used": {}}
    for tick in sorted(ticks):
        old = set(state["used"])
        _, batch = choose(state, tick)
        assert len(batch) == 20 and all(digest(row[0]) not in old for row in batch)
print(count, "bilingual questions validated")

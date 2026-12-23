"""Offline test using disposable local Git refs, never the production remote."""
import json
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import ledger
from rotation import PROFILES, IST, reserve, finish

def command(*args, cwd):
    subprocess.run(["git",*args],cwd=cwd,check=True,capture_output=True)

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    repo,remote = root/"test",root/"origin.git"
    command("init","--bare","-b","main",str(remote),cwd=root)
    command("init","-b","main",str(repo),cwd=root)
    ledger.ROOT=repo
    for ch in PROFILES:
        (repo/("quiz_state_"+ch+".json")).write_text('{"used": {}}')
    command("add","quiz_state_science.json","quiz_state_ssc.json",cwd=repo)
    command("-c","user.name=test","-c","user.email=test@localhost","commit","-m","seed",cwd=repo)
    command("remote","add","origin",str(remote),cwd=repo)
    command("push","-u","origin","main",cwd=repo)
    tick=datetime(2026,12,23,8,tzinfo=IST)
    ready=threading.Barrier(2)
    def race(ch):
        first=True
        def claim(states):
            nonlocal first
            if first:
                first=False
                ready.wait(timeout=30)
            return reserve(states,ch,tick)
        return ledger.transaction("claim "+ch,claim)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs=dict(zip(PROFILES,pool.map(race,PROFILES)))
    assert jobs["science"]["subject"]!=jobs["ssc"]["subject"]
    assert set(jobs["ssc"]["keys"]).isdisjoint(jobs["science"]["keys"])
    for ch,job in jobs.items():
        assert not ledger.transaction("retry",lambda states:reserve(states,ch,tick))
        ledger.transaction("receipts",lambda states:finish(states,ch,job,list(range(20)),0))
    for ch in PROFILES:
        state=json.loads(ledger.git("show","origin/main:quiz_state_"+ch+".json"))
        assert state["jobs"][-1]["status"]=="published"
        assert state["subject"]==jobs[ch]["subject"]
    print("Concurrent claims, retry suppression and receipt persistence passed")

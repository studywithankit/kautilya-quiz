"""Persist the pair of channel histories as one atomic Git ref update.

Every publisher reads the same main commit. A normal (non-force) Git push
rejects a competing writer. Retry only the planning step, before any Telegram
message is sent. Use an isolated index so local edits can never be committed.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
from rotation import PROFILES

ROOT = Path(__file__).resolve().parent


def git(*args, data=None, env=None, check=True):
    result = subprocess.run(["git", *args], cwd=ROOT, check=False, env=env,
                            input=data, capture_output=True, encoding="utf8", timeout=60)
    if check and result.returncode:
        raise RuntimeError("Shared quiz history unavailable during "+args[0])
    return result.stdout.strip() if not result.returncode else None


def transaction(note, change):
    with tempfile.TemporaryDirectory() as work:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(work)/"index"),
               "GIT_AUTHOR_NAME":"quiz-bot", "GIT_AUTHOR_EMAIL":"quiz-bot@users.noreply.github.com",
               "GIT_COMMITTER_NAME":"quiz-bot", "GIT_COMMITTER_EMAIL":"quiz-bot@users.noreply.github.com",
               "GIT_TERMINAL_PROMPT":"0"}
        for attempt in range(3):
            git("fetch", "--quiet", "origin", "refs/heads/main:refs/remotes/origin/main", env=env)
            base = git("rev-parse","refs/remotes/origin/main")
            if git("diff","--name-only","HEAD",base,"--","*.py","answers_hi.json","hindi.json","quiz_bank_generated.json"):
                raise RuntimeError("Quiz code has changed. Use the latest main revision.")
            paths = {ch:"quiz_state_"+ch+".json" for ch in PROFILES}
            raw = {ch:git("show",base+":"+path) for ch,path in paths.items()}
            states = {ch:json.loads(value) for ch,value in raw.items()}
            result = change(states)
            changed = [ch for ch in paths if states[ch]!=json.loads(raw[ch])]
            if not changed:
                return result
            git("read-tree",base,env=env)
            for ch in changed:
                content = json.dumps(states[ch],sort_keys=True,indent=1)+"\n"
                blob = git("hash-object","-w","--stdin",data=content,env=env)
                git("update-index","--add","--cacheinfo","100644",blob,paths[ch],env=env)
            tree = git("write-tree",env=env)
            sha = git("commit-tree",tree,"-p",base,"-m",note,env=env)
            if git("push","--quiet","origin",sha+":refs/heads/main",check=False,env=env) is not None:
                return result
            # A timeout can mean the server accepted a reservation. Never resend
            # on an ambiguous result. A fresh read will see the claimed slot.
        raise RuntimeError("Could not save shared quiz history. No unsafe fallback.")

#!/usr/bin/env python3
"""Stand-in for a host CLI (`claude -p`, `cursor-agent -p`) in loop_runner smoke.

Reads the prompt from argv[1] when given, else stdin. Appends one line per call
to $FAKE_SHEEP_LOG: {"sheep", "pack", "answers"}. Asks (open_questions) when
"<sheep>:<case id>" is listed in $FAKE_SHEEP_ASK and the prompt carries no
answers. With $FAKE_SHEEP_ENVELOPE=1, wraps the return in {"result": "..."}
the way `--output-format json` hosts do.
"""

import json
import os
import re
import sys

prompt = sys.argv[1] if len(sys.argv) > 1 else sys.stdin.read()
sheep = "sheep-red" if prompt.startswith("# Sheep red") else "sheep-green"
pack = json.loads(re.search(r"## Your inputs\n\n```json\n(.*?)\n```", prompt, re.S).group(1))
answers = prompt.split("## Answers from the human to your open questions\n\n", 1)[1].split("\n\n")[0] \
    if "## Answers from the human" in prompt else None

with open(os.environ["FAKE_SHEEP_LOG"], "a", encoding="utf-8") as log:
    log.write(json.dumps({"sheep": sheep, "pack": pack, "answers": answers}) + "\n")

case = re.search(r"\(\^\| \)([a-z0-9-]+): Given", pack["run_one"]).group(1)
asks = os.environ.get("FAKE_SHEEP_ASK", "").split(",")
if f"{sheep}:{case}" in asks and not answers:
    ret = {"open_questions": [{"question": f"{sheep} needs a decision on {case}"}]}
else:
    ret = {"task": False, "open_questions": [], "summary": {"command": pack["run_one"]}}

text = f"Working on it.\nNoise {{not json}}\n```json\n{json.dumps(ret)}\n```\n"
envelope = os.environ.get("FAKE_SHEEP_ENVELOPE")
if envelope == "1":
    text = json.dumps({"type": "result", "result": text, "usage": {"open_questions": "no"}})
elif envelope == "response":
    text = json.dumps({"status": "SUCCESS", "response": text, "usage": {"open_questions": "no"}})
print(text)

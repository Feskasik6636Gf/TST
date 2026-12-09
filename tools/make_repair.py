"""repair.yml: re-render only the chunks listed in repair.list (one name per line, like s1_0060), then assemble using the artifacts of the
main run (repair.runid) plus the new ones. Triggered by a push touching repair.trigger."""
import yaml, re, sys
src = yaml.safe_load(open(".github/workflows/render.yml"))
names = [l.strip() for l in open("repair.list") if l.strip()]; runid = open("repair.runid").read().strip()
inc = [m for m in src["jobs"]["render"]["strategy"]["matrix"]["include"] if m["name"] in names]
assert len(inc) == len(names), (inc, names)
render = src["jobs"]["render"]; render["strategy"]["matrix"]["include"] = inc
asm = {"needs": "render", "runs-on": "ubuntu-latest", "steps": [
    {"uses": "actions/checkout@v4"},
    {"uses": "actions/download-artifact@v4", "with": {"path": "chunks", "run-id": runid, "github-token": "${{ github.token }}", "pattern": "s*"}},
    {"uses": "actions/download-artifact@v4", "with": {"path": "chunks"}},
    {"run": "ls chunks/*; python3 tools/assemble.py"},
    src["jobs"]["assemble"]["steps"][-1]]}
wf = {"name": "repair-potato", "on": {"push": {"paths": ["repair.trigger"], "branches": ["claude/new-session-c7m8yg"]}},
      "permissions": {"contents": "write", "actions": "read"}, "jobs": {"render": render, "assemble": asm}}
open(".github/workflows/repair.yml", "w").write(yaml.safe_dump(wf, sort_keys=False, width=1000)); print("repair for", names, "run", runid)

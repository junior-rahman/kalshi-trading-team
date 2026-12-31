"""Pass 3 manual lint fixes + the reads needed for the last decisions.
Run from the kalshi-phone worktree root with its venv python.
"""
from __future__ import annotations

import ast
import difflib
import re
import subprocess
import sys
from pathlib import Path

PY = sys.executable


def edit(path: str, pairs: list[tuple[str, str]], must: bool = True) -> None:
    p = Path(path); s = p.read_text(encoding="utf-8"); n = 0
    for old, new in pairs:
        if old in s:
            s = s.replace(old, new, 1); n += 1
        elif must:
            print(f"  MISS in {path}: {old[:70]!r}")
    p.write_text(s, encoding="utf-8"); print(f"  {path}: {n}/{len(pairs)} edits")


# ---------------- fire_and_forget keeps a reference ----------------
p = Path("engine/core/shared_utils.py"); s = p.read_text(encoding="utf-8")
if "_background_tasks" not in s:
    s = s.replace("def fire_and_forget(coro) -> None:", '''# Tasks scheduled by fire_and_forget. asyncio holds only a weak reference to
# a running task; without a strong one here it can be garbage-collected
# mid-flight and the coroutine simply stops. Entries remove themselves when
# done.
_background_tasks: set[asyncio.Task] = set()


def fire_and_forget(coro) -> None:''', 1)
    s = s.replace('''    try:
        asyncio.get_running_loop().create_task(coro)
    except RuntimeError:''', '''    try:
        task = asyncio.get_running_loop().create_task(coro)
        _background_tasks.add(task)
        task.add_done_callback(_background_tasks.discard)
    except RuntimeError:''', 1)
    p.write_text(s, encoding="utf-8"); print("  shared_utils: fire_and_forget tracks its tasks")

# ---------------- nine dangling create_task sites ----------------
edit("engine/http_api/routes.py", [
    ("        asyncio.create_task(engine.execute_single_cycle(is_paper))",
     "        fire_and_forget(engine.execute_single_cycle(is_paper))"),
    ('    asyncio.create_task(engine.bus.subscribe("SYSTEM_LOG", _broadcast_to_sse))',
     '    fire_and_forget(engine.bus.subscribe("SYSTEM_LOG", _broadcast_to_sse))'),
    ('    asyncio.create_task(engine.bus.subscribe("VAULT_UPDATE", _broadcast_to_sse))',
     '    fire_and_forget(engine.bus.subscribe("VAULT_UPDATE", _broadcast_to_sse))'),
    ('    asyncio.create_task(engine.bus.subscribe("SIM_RESULT", _broadcast_to_sse))',
     '    fire_and_forget(engine.bus.subscribe("SIM_RESULT", _broadcast_to_sse))'),
    ('    asyncio.create_task(engine.bus.subscribe("SYSTEM_STATE", _broadcast_to_sse))',
     '    fire_and_forget(engine.bus.subscribe("SYSTEM_STATE", _broadcast_to_sse))'),
    ('    asyncio.create_task(engine.bus.subscribe("SYSTEM_ERROR", _broadcast_to_sse))',
     '    fire_and_forget(engine.bus.subscribe("SYSTEM_ERROR", _broadcast_to_sse))'),
    ("                    snapshots = [l for l in lines if l.startswith(",
     "                    snapshots = [ln for ln in lines if ln.startswith("),
])
edit("engine/main.py", [
    ("            asyncio.create_task(self.execute_single_cycle(is_paper_trading=is_paper))",
     "            fire_and_forget(self.execute_single_cycle(is_paper_trading=is_paper))"),
])
edit("engine/core/error_dispatcher.py", [
    ("            asyncio.create_task(self._broadcast_error(error))",
     "            fire_and_forget(self._broadcast_error(error))"),
    ("                asyncio.create_task(self._log_to_synapse(error))",
     "                fire_and_forget(self._log_to_synapse(error))"),
])
for path in ("engine/http_api/routes.py", "engine/main.py", "engine/core/error_dispatcher.py"):
    p = Path(path); s = p.read_text(encoding="utf-8")
    if "import fire_and_forget" not in s:
        s = re.sub(r"^(from core\.[a-z_]+ import [^\n]+\n)", r"\1from core.shared_utils import fire_and_forget\n",
                   s, count=1, flags=re.M)
        p.write_text(s, encoding="utf-8"); print(f"  {path}: import added")

# ---------------- B904: chain the cause ----------------
edit("engine/core/network.py", [
    ("                raise RuntimeError(error_msg)\n", "                raise RuntimeError(error_msg) from e\n"),
])
p = Path("engine/core/vault.py"); s = p.read_text(encoding="utf-8")
s, n = re.subn(r'raise RuntimeError\((f"[^"\n]*\{e\}")\)$', r"raise RuntimeError(\1) from e", s, flags=re.M)
p.write_text(s, encoding="utf-8"); print(f"  vault.py: {n} raises chained")

# ---------------- RUF013 implicit Optional ----------------
edit("engine/agents/brain/agent.py", [("override_prob: float = None", "override_prob: float | None = None")])
edit("engine/core/display.py", [("advance_to: int = None", "advance_to: int | None = None")])

# ---------------- RUF001: the info glyph is intended ----------------
p = Path("engine/core/display.py"); s = p.read_text(encoding="utf-8")
lines = s.splitlines(keepends=True)
for i, line in enumerate(lines):
    if "ℹ" in line and "noqa" not in line:
        lines[i] = line.rstrip("\n") + "  # noqa: RUF001 - the info glyph is the intended symbol\n"
        print(f"  display.py: RUF001 annotated at line {i + 1}")
        break
p.write_text("".join(lines), encoding="utf-8")

# ---------------- E741 in parse_orderbook (black reflowed the rename) ----------------
p = Path("engine/agents/hand/execution.py"); s = p.read_text(encoding="utf-8")
s = re.sub(r"\bfor l in raw\.get\(", "for lvl in raw.get(", s)
s = re.sub(r'if isinstance\(l, dict\) and "price" in l', 'if isinstance(lvl, dict) and "price" in lvl', s)
s = re.sub(r'\(int\(l\["price"\]\), float\(l\.get\("count", 0\)\)\)', '(int(lvl["price"]), float(lvl.get("count", 0)))', s)
p.write_text(s, encoding="utf-8")
print("  execution.py: E741 fixed:", not re.search(r"\bl\b", s))

# ---------------- RUF059, B024, E731, E722 ----------------
edit("engine/agents/hand/agent.py", [
    ("should_lock, current_profit = check_profit_lock_threshold", "should_lock, _current_profit = check_profit_lock_threshold"),
])
edit("engine/agents/base.py", [("class BaseAgent(ABC):", "class BaseAgent:"), ("from abc import ABC\n", "")], must=False)
p = Path("tests/engine/agents/test_monitor_liveness.py"); s = p.read_text(encoding="utf-8")
s = re.sub(r'\n        flag = lambda: state\["stop"\][^\n]*\n', '\n\n        def flag():\n            return state["stop"]\n\n', s)
p.write_text(s, encoding="utf-8")
p = Path("tests/engine/core/test_error_manager.py"); s = p.read_text(encoding="utf-8")
lines = s.splitlines(keepends=True)
for i, line in enumerate(lines):
    if line.strip() == "except:":
        lines[i] = line.replace("except:", "except Exception:"); print(f"  test_error_manager: bare except fixed at {i + 1}")
p.write_text("".join(lines), encoding="utf-8")

# ---------------- dead __main__ runner in the flow-control test ----------------
p = Path("tests/engine/integration/test_agent_flow_control.py"); s = p.read_text(encoding="utf-8")
i = s.find("\nasync def main():")
if i != -1:
    s = s[:i].rstrip("\n") + "\n"; p.write_text(s, encoding="utf-8"); print("  test_agent_flow_control: dead runner removed")

# ---------------- ruff + black ----------------
subprocess.run([PY, "-m", "ruff", "check", "engine", "tests", "--fix", "-q"], text=True)
subprocess.run([PY, "-m", "black", "engine", "tests", "-q"], text=True)
r = subprocess.run([PY, "-m", "ruff", "check", "engine", "tests", "--output-format", "concise"], text=True, capture_output=True)
print("=== remaining ===\n" + r.stdout[-2500:])

# ================================ READS ================================
print("=== cycle: where bound in the agents tests? ===")
for f in ("tests/engine/agents/test_estimate_ensemble.py",):
    for i, line in enumerate(Path(f).read_text(encoding="utf-8").splitlines(), 1):
        if "cycle" in line and i < 40:
            print(f"  {f}:{i}: {line.strip()}")
r = subprocess.run(["grep", "-rn", "-E", "^def cycle|def test_db", "tests", "--include=*.py"], text=True, capture_output=True)
print(r.stdout)
print("=== test_trade_cycle imports ===")
print("".join(Path("tests/engine/integration/test_trade_cycle.py").read_text(encoding="utf-8").splitlines(keepends=True)[:22]))
print("=== diffs of the DIFFERENT duplicate tests ===")
src = Path("tests/engine/safety/test_async_error_race.py").read_text(encoding="utf-8").splitlines(keepends=True)
tree = ast.parse("".join(src))
cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "TestAsyncErrorRace")
first: dict[str, list[str]] = {}
for node in cls.body:
    if isinstance(node, ast.AsyncFunctionDef):
        seg = src[node.lineno - 1: node.end_lineno]
        if node.name in first:
            if first[node.name] != seg:
                print(f"##### {node.name}")
                print("".join(difflib.unified_diff(first[node.name], seg, "first", "second", n=1)))
        else:
            first[node.name] = seg

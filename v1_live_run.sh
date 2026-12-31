#!/bin/bash
# One full paper cycle at real thresholds on the refactor/cleanup worktree.
# Gate for the v1 merge: no traceback, batch complete, queues drained.
set -u
ROOT=/c/Users/jrrah/Projects/kalshi-phone
LOG=/c/Users/jrrah/Projects/kalshi-trading-team/v1_live_run.log
PY=$ROOT/.venv311/Scripts/python.exe
cd "$ROOT" || exit 1

# free the port if a stale engine holds it
for pid in $(netstat -ano | grep ':3002' | grep LISTENING | awk '{print $5}' | sort -u); do
  taskkill //PID "$pid" //F >/dev/null 2>&1
done

: > "$LOG"
PYTHONPATH=engine PYTHONIOENCODING=utf-8 "$PY" engine/main.py >> "$LOG" 2>&1 &
ENGINE_PID=$!
echo "engine pid $ENGINE_PID"

# wait for health
for i in $(seq 1 60); do
  if curl -s localhost:3002/health | grep -q healthy; then break; fi
  sleep 2
done
echo "=== health ==="; curl -s localhost:3002/health; echo
echo "=== trigger ==="
curl -s -X POST localhost:3002/trigger -H "Content-Type: application/json" -d '{"isPaperTrading": true}'; echo

# wait for cycle 1 to finish and the Brain to drain its batch (max 12 min)
for i in $(seq 1 144); do
  sleep 5
  if curl -s localhost:3002/health | grep -q '"cycle": 1' && grep -q "Batch complete" "$LOG"; then
    sleep 10
    break
  fi
done

echo "=== tracebacks / errors ==="
grep -c "Traceback" "$LOG"
grep -n "Traceback\|\[ERROR\]\|CRITICAL" "$LOG" | head -20
echo "=== selection ==="
grep -n "Selected .* tradeable" "$LOG" | head
echo "=== decisions ==="
grep -n "VETOED\|APPROVED" "$LOG" | head -20
echo "=== fills ==="
grep -n "ORDER EXECUTED\|PAPER-" "$LOG" | head -20
echo "=== batch ==="
grep -n "Batch complete" "$LOG" | head -3
echo "=== queues ==="
curl -s localhost:3002/synapse/queues; echo
echo "=== health at end ==="
curl -s localhost:3002/health; echo

kill $ENGINE_PID >/dev/null 2>&1
sleep 3
for pid in $(netstat -ano | grep ':3002' | grep LISTENING | awk '{print $5}' | sort -u); do
  taskkill //PID "$pid" //F >/dev/null 2>&1
done
echo "engine stopped"

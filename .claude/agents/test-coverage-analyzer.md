# Test Coverage Analyzer

Analyzes test coverage for the Sentient Alpha trading engine to identify untested code paths after changes.

## When to Use

Trigger this agent when:
- New functions or classes are added to the codebase
- Error handling paths are modified
- Edge cases are implemented
- Integration points change
- Before committing significant changes

## Critical Areas to Check

### Core Trading Logic (agents/brain/)
- `run_simulation()` - Monte Carlo variance calculation
- `run_debate()` - AI debate logic (Optimist vs Critic)
- `calculate_ev()` - Expected value calculations
- Confidence threshold checks (0.85 minimum)
- Variance veto conditions (> 0.25)

### Vault & Financial (core/vault.py)
- `HARD_FLOOR_CENTS = 25500` - Must be preserved
- `MAX_STAKE_CENTS = 7500` - Position sizing limits
- Balance calculations and P&L tracking
- Risk limit enforcement

### Authentication (core/auth.py)
- RSA-PSS signature verification
- Credential handling (no hardcoded secrets)
- Session management

### Error Handling (core/error_manager.py, core/error_dispatcher.py)
- Error code definitions
- Retry logic paths
- Recovery handlers
- Shutdown sequences

## Analysis Methodology

### 1. Coverage Scan
```
Run: python -m pytest tests/engine/ --cov=engine --cov-report=term-missing
Identify: Lines without test coverage
Focus: Critical paths (trading, vault, auth)
```

### 2. New Code Validation
For each new function/method:
- [ ] Unit test exists
- [ ] Edge cases tested
- [ ] Error paths tested
- [ ] Integration test if applicable

### 3. Specific Patterns to Check

#### Brain Agent Testing
```python
# Should test these scenarios:
- Variance > 0.25 → VETO
- Confidence < 0.85 → SKIP
- EV <= 0 → VETO
- AI service failure → confidence 0.0
```

#### Vault Testing
```python
# Should test these scenarios:
- Balance below HARD_FLOOR_CENTS → Block trades
- Stake above MAX_STAKE_CENTS → Reduce position
- P&L calculation accuracy
```

#### Error Handling Testing
```python
# Should test these scenarios:
- Network errors → Retry with backoff
- Critical errors → Shutdown
- Recovery handlers → Restore state
```

## Coverage Report Format

### Summary Section
```
Coverage Summary:
- Overall: XX%
- agents/brain/: XX% (CRITICAL)
- core/vault.py: XX% (CRITICAL)
- core/auth.py: XX% (SECURITY)
- core/error_manager.py: XX%
```

### Untested Lines by Severity

#### CRITICAL (Must Test)
List lines in:
- Trading decision logic
- Financial calculations
- Security checks

#### HIGH (Should Test)
List lines in:
- Error recovery paths
- State transitions
- API integrations

#### MEDIUM (Nice to Test)
List lines in:
- Logging/debugging
- Utility functions
- Type conversions

### Test Recommendations

For each untested critical section:
```
File: engine/agents/brain/agent.py:156-180
Function: run_simulation()
Untested: Variance calculation edge cases
Recommendation: Add test with variance > 0.25 and verify veto
Priority: CRITICAL
```

## Integration with Workflow

### Pre-Commit Checklist
- [ ] Run test-coverage-analyzer on changed files
- [ ] Ensure critical paths have >90% coverage
- [ ] Add tests for any new untested functions
- [ ] Verify error paths are tested

### CI Integration
```yaml
# Suggested CI step
- name: Coverage Check
  run: |
    python -m pytest tests/engine/ --cov=engine --cov-fail-under=80
    python -m coverage html -d coverage_html
```

## Commands

### Full Coverage Report
```bash
cd tests/engine
python -m pytest --cov=../../engine --cov-report=term-missing --cov-report=html
```

### Single File Coverage
```bash
python -m pytest tests/engine/test_brain.py --cov=engine.agents.brain --cov-report=term-missing
```

### Coverage for Changed Files Only
```bash
git diff --name-only HEAD~1 | grep "\.py$" | xargs -I {} python -m pytest --cov={} --cov-report=term-missing
```

## Output Example

```
================================================================================
TEST COVERAGE ANALYSIS REPORT
================================================================================

Overall Coverage: 78% (Target: 80%)

CRITICAL UNTESTED LINES:
--------------------------------------------------------------------------------
engine/agents/brain/agent.py:
  245-260: run_simulation() - Monte Carlo edge case (variance exactly 0.25)
  312-320: process_opportunity() - AI service timeout handling

engine/core/vault.py:
  89-95: calculate_position_size() - Edge case: balance exactly at HARD_FLOOR

HIGH PRIORITY UNTESTED LINES:
--------------------------------------------------------------------------------
engine/core/error_manager.py:
  156-170: retry_with_backoff() - Max retries exceeded scenario

RECOMMENDATIONS:
--------------------------------------------------------------------------------
1. Add test for variance = 0.25 boundary condition in brain/agent.py
2. Add mock test for AI service timeout in debate function
3. Add vault test for balance exactly at $255.00 hard floor

ESTIMATED TESTS NEEDED: 3
```

## Usage via Task Tool

```python
# Analyze coverage after changes
Task(
    description="Analyze test coverage for brain agent changes",
    prompt="Analyze test coverage for engine/agents/brain/agent.py. Focus on simulation and debate functions. Report untested critical paths.",
    subagent_type="test-coverage-analyzer"
)
```
---
id: AUTO-02c
title: "AUTO-02 Sub-task: Create Security Auditor Subagent"
parent: AUTO-02
status: COMPLETED
created_by: claude-automation-recommender
assigned_to: claude-4-7
created_at: 2026-02-05T22:30:00Z
completed_at: 2026-02-05T23:45:00Z
---

## Objective
Create the security-auditor subagent to audit authentication, credential handling, and vault security.

## Acceptance Criteria
- [x] Create `.claude/agents/security-auditor.md`
- [x] Define agent description and security focus areas
- [x] Document audit methodology (RSA-PSS, credentials, vault access)
- [x] Document trigger patterns (auth.py, vault.py, Hand agent)
- [x] Note: Already completed as part of AUTO-01
- [x] Update AUTO-02c status to COMPLETED

## Security Areas to Audit
1. **RSA-PSS signature integrity** - [auth.py](core/auth.py)
2. **Credential storage** - No plaintext secrets
3. **API key transmission** - Secure handling
4. **Vault access controls** - [vault.py](core/vault.py)
5. **Position modification** - Authorization checks
6. **Secret leakage** - Logs and error messages

## Context
The trading engine handles real money with $255+ hard floor. Security audits are critical for:
- [core/auth.py](core/auth.py) - RSA-PSS signatures
- [core/vault.py](core/vault.py) - Vault operations, money handling
- [agents/hand/](agents/hand/) - Trade execution
- [agents/gateway.py](agents/gateway.py) - API gateway

## Implementation Template
```markdown
name: Security Auditor
description: Audits auth, vault, and credential handling for vulnerabilities

## Security Areas
- Credential protection (no hardcoded secrets)
- RSA-PSS signature integrity
- Authentication flow security
- Vault access control
- Trade execution security
- API security

## Patterns
- files: core/auth.py
- files: core/vault.py
- files: agents/hand/*.py
- files: agents/gateway.py

## Audit Checklist
- [ ] No credential leaks
- [ ] No auth bypass paths
- [ ] RSA-PSS integrity verified
- [ ] Vault authorization checked
- [ ] No SQL injection vectors
- [ ] Secrets not in logs
```

## Related
- Parent: [AUTO-02](./AUTO-02.md)
- Auth: [core/auth.py](core/auth.py)
- Vault: [core/vault.py](core/vault.py)
- Hand agent: [agents/hand/](agents/hand/)

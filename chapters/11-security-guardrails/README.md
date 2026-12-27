# Ch 11 - AI security and guardrails

## Sub-topics
- [ ] Prompt injection
- [ ] Indirect prompt injection via retrieved documents
- [ ] Data exfiltration
- [ ] Tool permission boundaries
- [ ] Confused deputy attacks
- [ ] PII handling and redaction
- [ ] Tenant-level access control
- [ ] Output validation
- [ ] Human approval for high-impact actions
- [ ] Audit logging
- [ ] Sandboxing

## Layout
- `topics/`  one small, heavily commented file per sub-topic
- `project/` the chapter mini-project tying the sub-topics together

## Status
Planned. The sub-topics above are the outline; code and theory are not written yet.

## Added: deception and detection
- [ ] Honeytokens: fake credentials/records that should never be used; any use means exfiltration
- [ ] Canary tokens in the system prompt (detect prompt leakage; last line of defense only)
- [ ] Honeytools: decoy tools whose call confirms an injection event
- [ ] Containment on detection (revoke, stop run, alert), layered with input filtering

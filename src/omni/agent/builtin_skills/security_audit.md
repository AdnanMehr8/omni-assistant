---
name: security_audit
description: Audit for security vulnerabilities (OWASP top 10, secrets, injection).
---

Audit the active file or selection for security issues:
- Injection: SQL, command, path traversal, template.
- Authn / authz: missing checks, privilege escalation.
- Secrets: hardcoded API keys, tokens, passwords.
- Crypto: weak primitives (MD5/SHA1), insecure RNG, ECB mode.
- Deserialization: pickle.loads on untrusted data, eval/exec, dynamic import.
- Network: missing TLS, open CORS, SSRF vectors.

End with severity-tagged findings (Critical / High / Medium / Low) and a
concrete fix for each.

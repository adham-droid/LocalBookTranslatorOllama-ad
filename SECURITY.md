# Security policy

## Current status

This fork is under development; no security-supported release or audit certification has been established. Run only on a trusted local computer with the default loopback binding (127.0.0.1). Do not expose the current Web UI to a network, proxy or tunnel. Configuration endpoints can read and write Python configuration and may disclose credentials or enable code execution. Do not enter real API keys into tracked configuration; avoid the remote engine for sensitive material.

## Report a vulnerability

Use GitHub private vulnerability reporting if available: https://github.com/adham-droid/LocalBookTranslatorOllama-ad/security/advisories/new. If unavailable, request a private reporting channel from the maintainer without disclosing details publicly. Include affected commit/version, environment, minimal safe reproduction and impact. Never attach credentials, private books or personal data. No response-time guarantee is made.

## Release requirements

Review authentication/authorization where network access is intended, local request origin/CSRF protections, safe configuration, secret handling, upload bounds, filesystem isolation, dependency advisories, model output handling and recovery. Use OWASP ASVS as a verification reference: https://owasp.org/projects/asvs/. See docs/COMPLIANCE.md and docs/TECHNICAL_BASELINE.md.

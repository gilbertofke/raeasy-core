# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :--- |
| `0.1.x` | Yes |

## Security & Privacy Architecture
- `raeasy-core` is designed for local execution (`127.0.0.1` binding by default) with local Ollama inference.
- Incoming text is deterministically masked before reaching the model, and model outputs pass through `raeasy.review.evaluate_review` before downstream CRM writes.
- Do not expose the FastAPI server directly to the public internet without an authenticating reverse proxy and TLS.

## Reporting a Vulnerability
If you discover a PII redaction bypass, Review Gate bug, or security issue, please open a private security advisory on GitHub or contact the maintainer directly rather than posting real sensitive data in a public issue.

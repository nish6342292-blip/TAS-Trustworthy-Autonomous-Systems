# Security Notes

- Secrets only via environment variables (`.env` never committed)
- Private keys never accepted by the API
- Evidence document bodies stored off-chain; only hashes registered on-chain
- Self-verification of assessments is rejected
- Duplicate evidence hashes within an investigation are rejected
- Input validation on all public endpoints
- Rate limiting recommended at reverse-proxy layer for production
- AI outputs are labeled as non-authoritative
- On-chain confirmation is only recorded when the client supplies a real transaction hash

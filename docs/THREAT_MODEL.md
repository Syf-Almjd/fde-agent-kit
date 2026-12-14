# Threat model

**Assets:** customer profiles, orders, tickets, the API key, the database.
**Untrusted:** the user's message, ticket text, every model output.
**Trusted:** the host application that authenticates the user, the data access layer, the database.

| Threat | Mitigation | What remains |
| --- | --- | --- |
| Cross-customer access | Shopper id set by the host, row-level security, ownership check | A wrong customer id from the host app defeats it |
| Prompt injection | Ravel checks, plus controls that do not depend on detection | Detection misses some phrasings |
| Unwanted writes | Read-only database role, human approval | A careless approver |
| Data leak in a reply | Email filter; only the customer's own data is reachable | Other kinds of personal data are not filtered |
| Audit log exposure | Stores hashes, not text | Tool names and timing are visible |
| Cost or denial of service | Six-step limit, request timeouts | No rate limit here; add one at the edge |

The model provider sees the data the assistant retrieves. Choose where it runs accordingly.

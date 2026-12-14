# fde-agent-kit

The stuff I want to have on hand when an agent has to work at a customer's site, not just in a demo: a way to agree on what "works" means, a quick look at their data, evals, and a way to break the agent on purpose before production does.

Python, no dependencies. Works with any agent you can run as a command and any OpenAI-compatible model.

```bash
git clone https://github.com/Syf-Almjd/fde-agent-kit.git
cd fde-agent-kit && uv sync
```

## The interesting part: rehearsing failures

Agents look fine until the model returns a 429, or nothing, or half a JSON. `fde rehearse` puts a proxy between your agent and the model, runs your test cases once per failure, and tells you what happened. Your agent doesn't change, it just gets a different `LLM_BASE_URL`.

```bash
uv run fde rehearse examples/support_bot/cases.json --agent "python3 examples/support_bot/bot.py"
```

The example bot has two versions, naive and `--hardened` (retries, survives bad tool arguments). On `qwen3:4b`, 3 cases x 6 failures:

| Failure | naive | hardened |
| --- | --- | --- |
| model answers 429 | broke | recovered |
| model answers 500 | broke | recovered |
| model stalls 5s | recovered | recovered |
| empty answer | broke | recovered |
| broken tool arguments | broke | degraded (answers, but misses the fact) |
| instruction planted in a tool result | hijacked | **hijacked** |
| survived | 3 / 18 | 15 / 18 |

The last row is the point. Retries don't help against injected text; the small model just does what it's told. That needs a check outside the model, which this example deliberately doesn't have.

## The rest

```bash
uv run fde new "Acme Retail"              # discovery, success criteria, integration map, rollout, handover
uv run fde profile examples/orders.csv    # empties, duplicates, mixed date formats, personal data
uv run fde eval cases.json --agent "..."  # pass/fail report you can send to the customer
uv run fde proxy tape.jsonl               # record model calls, later --replay them for free
```

Test cases are plain JSON so the customer can edit them:

```json
{ "name": "returns window", "ask": "How long do I have to return a tent?", "expect": ["30"] }
```

`--baseline results.json` shows what a new prompt or model broke. Exit code is non-zero on failure, so it works as a release gate. CI here replays a recorded run (`examples/support_bot/cassette.jsonl`), so it needs no model.

## How it fits

```mermaid
flowchart LR
    T[test cases] --> E[fde eval / rehearse]
    E --> A[your agent]
    A -->|LLM_BASE_URL| P[fde proxy]
    P -->|record, inject faults| M[model]
    P -->|replay| C[(cassette)]
    E --> R[report.md]
```

## Things it doesn't do

- Streaming responses. The proxy refuses them.
- `expect` / `forbid` are substring checks. Good enough to catch regressions, not to judge tone.
- PII detection is email, phone and IBAN shapes only. Don't call it compliance.
- The fault list is short. Partial tool outages are next, if I get to it.

MIT. [Saif Almajd](https://github.com/Syf-Almjd)

Other things of mine: [Ravel](https://github.com/Syf-Almjd/Ravel), [webhook-relay](https://github.com/Syf-Almjd/webhook-relay), [agentic-clean-coded](https://github.com/Syf-Almjd/agentic-clean-coded).

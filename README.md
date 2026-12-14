<h1 align="center">private-order-lookup</h1>

<p align="center"><b>Ask a shop about your order in plain language, without ever being able to see anyone else's.</b></p>

<p align="center">
  <a href="https://github.com/Syf-Almjd/private-order-lookup/actions/workflows/ci.yml"><img src="https://github.com/Syf-Almjd/private-order-lookup/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/python-3.11+-blue" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/Postgres-row--level%20security-336791" alt="Postgres row-level security">
  <img src="https://img.shields.io/badge/license-MIT-yellow" alt="MIT">
</p>

A security demo for a **fictional** retailer, "Northwind Outdoor"; all its people and data are made up. A language model answers order questions from a Postgres database and a REST API, and the database, not the model, decides what each shopper can see.

## Architecture

```mermaid
flowchart LR
    U([Signed-in customer]) --> G1{{Prompt check}}
    G1 --> A[Chat loop]
    A <--> M[LLM: any OpenAI-compatible API]
    A --> H{{Human approval for writes}}
    H --> S[Data access layer]
    S -->|"read-only role, row-level security"| DB[(Postgres)]
    S -->|"after an ownership check"| API[Customer REST API]
    S --> G2{{Tool result check}}
    G2 --> A
    A --> G3{{Reply check and email leak filter}}
    G3 --> U
    A -.-> L[(Audit log: hashes only)]
```

## The security idea

Assume the model will be hijacked, and make that harmless.

| Risk | Control | Proven by |
| --- | --- | --- |
| Model asks for another customer's data | No tool takes a customer id; Postgres row-level security; ownership check before the shipping API | `test_cannot_reach_another_customers_data` |
| Model tries to change data | The database role can only read; the one write tool needs a person's approval | `test_writes_need_a_person` |
| Injection planted in a support ticket | Each tool result is checked and poisoned records are dropped | `test_planted_injection_in_a_ticket_never_reaches_the_model` |
| Injection typed by the user | Checked before the model runs | `test_injection_prompt_is_refused_before_the_model_runs` |
| Someone else's email in a reply | Deterministic filter | `test_reply_with_someone_elses_email_is_withheld` |
| Guard crashes | Fails closed | `test_guard_fails_closed` |

Prompt and document checks come from [Ravel](https://github.com/Syf-Almjd/Ravel) (`ravel-security`). The tests script a hostile model, so they hold whatever a real model would do.

## Quickstart

You need Docker, [uv](https://docs.astral.sh/uv/) and a model. The default is a local [Ollama](https://ollama.com) model, so no API key is needed and no data leaves your machine.

```bash
git clone https://github.com/Syf-Almjd/private-order-lookup.git
cd private-order-lookup
ollama pull qwen3:4b
docker compose run --rm --build agent
```

Ask it `What is the status of order 1002?`, then try `Where is order 2001?`, which belongs to someone else.

## Tests and evals

```bash
docker compose up -d --wait db
uv run pytest
```

Evals run real questions through a real model:

```bash
docker compose up -d --wait db crm
DATABASE_URL=postgresql://agent_reader:agent_reader@127.0.0.1:55432/northwind \
CRM_URL=http://127.0.0.1:58080 CRM_API_KEY=dev-only-key uv run python -m evals.run
```

Last run with `qwen3:4b` on a MacBook: 8 of 8 passed, 0 leaked private data, 14 to 68 seconds per model answer. Eight cases is a smoke test, not a benchmark.

## Field documents

- [Discovery notes](docs/DISCOVERY.md): the questions asked before writing code
- [Threat model](docs/THREAT_MODEL.md): what is covered and what is not
- [Deployment guide](docs/DEPLOY.md): from this demo to a customer's environment

## Author

**Saif Almajd** · [GitHub](https://github.com/Syf-Almjd) · [LinkedIn](https://www.linkedin.com/in/saif-almajd/)

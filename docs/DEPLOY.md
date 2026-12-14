# Deploying into a customer's environment

This repository is a demo. Before real data:

1. **Identity.** Run one chat session per authenticated request and set `CUSTOMER_ID` from the verified session, never from user input.
2. **Database.** Give `agent_reader` a strong password from a secret manager, use TLS, and keep the row-level security policies under review.
3. **API.** Replace the mock with the customer's API. Use a key scoped to these endpoints and rotate it.
4. **Model.** Pick an endpoint the customer's data agreement allows: `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`.
5. **Approval.** Replace the terminal prompt with a queue a support person works through.
6. **Operations.** Ship the audit log (`AUDIT_LOG=/path/file.jsonl`) to their log system; alert on `reply_blocked` and `tool_result_filtered`.
7. **Release gate.** Run `pytest` and the evals with the chosen model, and add cases from real transcripts.
8. **Rollback.** Keep the existing support channel open and add a switch that turns the assistant off.

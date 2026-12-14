# Discovery notes (fictional engagement)

## The problem, in the customer's words
"Most support mail is *where is my order*. We want an assistant for that. It must never show one customer another's order."

## Questions to settle before building

| Question | Answer assumed here | What it changed |
| --- | --- | --- |
| How is the user identified? | The website already authenticates them | The host app sets the customer id; the model never does |
| What may the assistant change? | Only open a ticket | One write tool, behind human approval |
| Where may customer data go? | Not to a third party without a contract | Local model by default, endpoint configurable |
| Does the existing API check who is asking? | No, it trusts its API key | The data layer checks ownership first |
| Who can file ticket text? | Anyone, through a public form | Tickets are treated as hostile input |

## Success measures to agree
- Share of order questions answered without a person
- Zero cross-customer disclosures, tested before each release
- Time to a correct answer

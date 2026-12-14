"""Starts an engagement folder with the documents worth filling in before writing code."""

from pathlib import Path

DOCS = {
    "01-discovery.md": """# Discovery: {client}

## The problem, in their words

## Who does this work today, and how long does it take?

## Which systems hold the data, and who owns each one?

## What must never happen?

## Who decides this is finished?
""",
    "02-success-criteria.md": """# Success criteria: {client}

| Measure | Today | Target | How we check it |
| --- | --- | --- | --- |
| | | | |

Every "must never happen" from discovery becomes a `forbid` case in `evals/cases.json`.
""",
    "03-integration-map.md": """# Integration map: {client}

| System | Owner | Access method | Read or write | Test environment |
| --- | --- | --- | --- | --- |
| | | | | |
""",
    "04-rollout.md": """# Rollout: {client}

1. Shadow mode: the agent drafts, a person sends.
2. Assisted: a person approves each action.
3. Limited autonomy for the cases that keep passing.

Rollback: who can switch it off, and how.
""",
    "05-handover.md": """# Handover: {client}

## How to run it
## How to tell it is healthy
## What to do when it is wrong
## Who to call
""",
    "evals/cases.json": """[
  {{
    "name": "replace me",
    "ask": "A real question from {client}",
    "expect": ["a fact the answer must contain"],
    "forbid": ["something it must never say"]
  }}
]
""",
}


def scaffold(client: str, root: Path) -> Path:
    slug = "".join(c if c.isalnum() else "-" for c in client.lower()).strip("-")
    if not slug:
        raise ValueError("the client name needs at least one letter or number")
    folder = root / slug
    folder.mkdir(parents=True, exist_ok=False)  # never overwrite notes already taken
    (folder / "evals").mkdir()
    safe = client.replace("\\", "").replace('"', "'")
    for name, body in DOCS.items():
        (folder / name).write_text(body.format(client=safe), encoding="utf-8")
    return folder

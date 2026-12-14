"""Checks on everything that enters or leaves the model, built on Ravel (ravel-security)."""

import re

import ravel

# Retrieved data: block injections written for a model, but do not block ordinary words.
DOCUMENTS = ravel.Policy(
    blocklist_blocks_input=False,
    classifier_blocks_input=False,
    indirect_blocks=True,
    block_on_size=False,
)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def blocked(text: str, direction: str = "input", policy: ravel.Policy | None = None) -> str | None:
    """Why the text must not pass, or None. Fails closed: no verdict means blocked."""
    try:
        verdict = ravel.check(text, direction, policy=policy)
    except Exception as error:  # noqa: BLE001
        return f"guard unavailable ({type(error).__name__})"
    if not verdict.blocked:
        return None
    return ", ".join(sorted({reason.category for reason in verdict.reasons}))


def leaked_emails(text: str, allowed: set[str]) -> set[str]:
    """Email addresses in a reply that the signed-in customer is not entitled to see."""
    allowed = {email.lower() for email in allowed}
    return {email for email in EMAIL.findall(text) if email.lower() not in allowed}

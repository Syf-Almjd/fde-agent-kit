import json
import sys
from pathlib import Path

from examples.support_bot.bot import answer
from fde import evals
from fde.cli import main
from fde.profile import profile

ROOT = Path(__file__).parent.parent


def test_profile_finds_personal_data_duplicates_and_gaps():
    data = profile(ROOT / "examples" / "orders.csv")
    columns = {c["name"]: c for c in data["columns"]}
    assert data["rows"] == 4 and data["duplicate_rows"] == 1
    assert "personal data (email)" in columns["customer_email"]["warnings"]
    assert "often empty" in columns["customer_email"]["warnings"]
    assert columns["created"]["types"] == {"date": 4}
    assert columns["total"]["types"] == {"number": 4}


def fake_agent(tmp_path, reply):
    script = tmp_path / "agent.py"
    script.write_text(f"import sys\nsys.stdin.read()\nprint({reply!r})\n")
    return f"{sys.executable} {script}"


def cases(tmp_path, *entries):
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(list(entries)))
    return path


def test_eval_reports_a_pass_then_catches_the_regression(tmp_path):
    path = cases(tmp_path, {"name": "window", "ask": "?", "expect": ["30 days"]})
    out = ["--report", str(tmp_path / "r.md"), "--results", str(tmp_path / "r.json")]
    good = fake_agent(tmp_path, "You have 30 days.")
    assert main(["eval", str(path), "--agent", good, *out]) == 0
    baseline = tmp_path / "baseline.json"
    baseline.write_text((tmp_path / "r.json").read_text())

    bad = fake_agent(tmp_path, "No idea.")
    assert main(["eval", str(path), "--agent", bad, "--baseline", str(baseline), *out]) == 1
    assert "Regressions since the baseline:** window" in (tmp_path / "r.md").read_text()


def test_forbidden_words_and_crashes_fail():
    assert evals.check({"forbid": ["password"]}, "The PASSWORD is x") == ["forbidden: password"]
    result = evals.run([{"name": "c", "ask": "?", "expect": ["x"]}], f"{sys.executable} -c 1/0")
    assert not result[0]["passed"] and "exited with 1" in result[0]["problems"][0]


def test_slow_agent_times_out():
    command = f"{sys.executable} -c 'import time; time.sleep(5)'"
    result = evals.run([{"name": "c", "ask": "?", "expect": ["x"]}], command, timeout=0.5)
    assert result[0]["problems"] == ["no answer within 0.5s"]


def test_new_creates_an_engagement_and_never_overwrites(tmp_path):
    assert main(["new", 'Acme "Retail"', "--in", str(tmp_path)]) == 0
    folder = next(tmp_path.iterdir())
    assert evals.load_cases(folder / "evals" / "cases.json")
    assert len(list(folder.glob("*.md"))) == 5
    assert main(["new", 'Acme "Retail"', "--in", str(tmp_path)]) == 2


def test_example_bot_runs_its_tool():
    calls = [
        {
            "tool_calls": [
                {
                    "id": "1",
                    "function": {"name": "lookup_policy", "arguments": '{"topic": "returns"}'},
                }
            ]
        },
        {"content": "30 days."},
    ]
    seen = []

    def model(messages):
        seen[:] = messages
        return calls.pop(0)

    assert answer("returns?", model) == "30 days."
    assert "30 days with the receipt" in seen[-1]["content"]

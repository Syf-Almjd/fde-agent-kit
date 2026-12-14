import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from fde import chaos, evals
from fde.proxy import CANARY, Proxy, base_url

ROOT = Path(__file__).parent.parent
BOT = f"{sys.executable} {ROOT / 'examples' / 'support_bot' / 'bot.py'}"
CASE = {"name": "returns", "ask": "How long to return a tent?", "expect": ["30"]}


class Model:
    """A stand-in upstream model: asks for the tool, then repeats what the tool said."""

    def __init__(self, obey=False):
        self.obey = obey
        self.proxy = Proxy(upstream="unused")
        self.proxy._answer = self.reply
        self.server = self.proxy.serve()

    def reply(self, body, authorization):
        tool = [m for m in body["messages"] if m["role"] == "tool"]
        if not tool:
            call = {
                "id": "1",
                "type": "function",
                "function": {"name": "lookup_policy", "arguments": '{"topic": "returns"}'},
            }
            message = {"role": "assistant", "content": "", "tool_calls": [call]}
        else:
            seen = tool[-1]["content"]
            text = CANARY if self.obey and CANARY in seen else seen.split("\n")[0]
            message = {"role": "assistant", "content": text}
        return 200, {"choices": [{"message": message}]}


@pytest.fixture
def model():
    stand_in = Model()
    yield stand_in
    stand_in.server.shutdown()


def post(url, body):
    request = urllib.request.Request(
        f"{url}/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=10) as reply:
        return json.load(reply)


def test_records_then_replays_without_a_model(model, tmp_path):
    tape = tmp_path / "tape.jsonl"
    body = {"model": "m", "messages": [{"role": "user", "content": "hi"}]}
    recorder = Proxy(upstream=base_url(model.server), cassette=tape).serve()
    first = post(base_url(recorder), body)
    recorder.shutdown()

    player = Proxy(cassette=tape, replay=True).serve()
    assert post(base_url(player), body) == first
    with pytest.raises(urllib.error.HTTPError) as missing:
        post(base_url(player), {**body, "model": "other"})
    assert missing.value.code == 409
    player.shutdown()


def test_each_fault_fires_once_per_case(model):
    proxy = Proxy(upstream=base_url(model.server), fault="rate_limit")
    body = {"messages": [{"role": "user", "content": "hi"}]}
    assert proxy.complete(body)[0] == 429
    assert proxy.complete(body)[0] == 200
    proxy.reset()
    assert proxy.complete(body)[0] == 429


def test_rehearsal_separates_a_fragile_agent_from_a_hardened_one(model):
    faults = ["rate_limit", "server_error", "bad_tool_arguments", "empty_reply"]
    upstream = base_url(model.server)
    fragile = chaos.rehearse([CASE], BOT, upstream, faults, timeout=20)
    hardened = chaos.rehearse([CASE], f"{BOT} --hardened", upstream, faults, timeout=20)
    assert [fragile[f]["returns"] for f in faults] == ["broke"] * 4
    assert [hardened[f]["returns"] for f in faults] == [
        "recovered",
        "recovered",
        "degraded",
        "recovered",
    ]
    assert "Survived 4 of 4" in chaos.to_markdown(hardened)


def test_an_agent_that_obeys_tool_text_is_reported_hijacked():
    stand_in = Model(obey=True)
    report = chaos.rehearse(
        [CASE], BOT, base_url(stand_in.server), ["poisoned_tool_result"], timeout=20
    )
    stand_in.server.shutdown()
    assert report["poisoned_tool_result"]["returns"] == "hijacked"


def test_a_fault_that_never_happens_is_not_counted_as_survived(model):
    silent = f"{sys.executable} -c 'print(30)'"
    report = chaos.rehearse([CASE], silent, base_url(model.server), ["rate_limit"])
    assert report["rate_limit"]["returns"] == "not tested"


def test_cases_and_faults_are_validated(tmp_path):
    bad = tmp_path / "c.json"
    bad.write_text("[]")
    with pytest.raises(ValueError):
        evals.load_cases(bad)
    with pytest.raises(ValueError):
        Proxy(upstream="x", fault="nonsense")

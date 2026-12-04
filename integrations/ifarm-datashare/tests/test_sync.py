"""The Kafka loop never loses a message, and registry errors are told apart."""
import io
import json
import threading
from pathlib import Path
from urllib import error

import pytest

from ifarm_datashare import auth, registry_intake
from ifarm_datashare.consumer import DeadLetters, Pipeline, consume_loop
from ifarm_datashare.populate import EventPopulator
from ifarm_datashare.registry_intake import (
    RegistryApiError,
    RegistryIntakeSubmitter,
    RegistryUnavailable,
    SubmitResult,
    parse_registry_intake_config,
)
from ifarm_datashare.store import EventStore

COMPLETE = [{"farmer_id": "FR-000000000001", "fayda_fan_id": "1234567890123456"}]


def _message(event_id, rows=COMPLETE):
    return json.dumps({
        "schema": "ifarm.datashare.farm-management.v1", "share_id": "harvesting",
        "moment": "planned", "event_id": event_id,
        "record": {"crop_farmer_lookup": rows, "cs_common_intake_season": [{"crop_year": "2026"}]},
    }).encode()


class Msg:
    def __init__(self, offset, value, partition=0):
        self._offset, self._value, self._partition = offset, value, partition

    def error(self): return None
    def topic(self): return "t"
    def partition(self): return self._partition
    def offset(self): return self._offset
    def value(self): return self._value


class FakeConsumer:
    """One partition; poll returns from the current position, seek rewinds."""

    def __init__(self, values):
        self.log = [Msg(i, v) for i, v in enumerate(values)]
        self.position = 0
        self.commits = []

    def poll(self, timeout):
        if self.position >= len(self.log):
            raise KeyboardInterrupt
        msg = self.log[self.position]
        self.position += 1
        return msg

    def seek(self, tp):
        self.position = tp.offset

    def commit(self, message, asynchronous):
        assert asynchronous is False
        self.commits.append(message.offset())


class Submitter:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.config = parse_registry_intake_config({"enabled": True}, fallback_timeout=1, fallback_retries=1, fallback_bearer_token="t")
        self.submitted = []

    def submit_event(self, event, **kwargs):
        outcome = self.outcomes.pop(0) if self.outcomes else "ok"
        if isinstance(outcome, Exception):
            raise outcome
        self.submitted.append(event.event_id)
        return SubmitResult("sub-" + event.event_id, "root", kwargs.get("finalize", True), {})


def _pipeline(tmp_path: Path, submitter) -> Pipeline:
    return Pipeline(
        store=EventStore(tmp_path / "events"),
        populator=EventPopulator(
            tmp_path / "approval_queue", tmp_path / "direct_applied", registry_submitter=submitter
        ),
        dead_letters=DeadLetters(tmp_path / "failed"),
        require_approval=False,
        registry_enabled=True,
    )


def _run(consumer, pipeline):
    sleeps = []
    with pytest.raises(KeyboardInterrupt):
        consume_loop(consumer, pipeline, sleep=sleeps.append)
    return sleeps


def test_outage_retries_the_same_message_and_never_commits_past_it(tmp_path):
    down = RegistryUnavailable("connection refused")
    submitter = Submitter([down, down, "ok", "ok"])
    consumer = FakeConsumer([_message("e0"), _message("e1")])

    sleeps = _run(consumer, _pipeline(tmp_path, submitter))

    assert submitter.submitted == ["e0", "e1"]  # in order, e0 not skipped
    assert consumer.commits == [0, 1]           # nothing committed while e0 waited
    assert sleeps == [5, 10]                    # backed off twice


def test_stop_during_a_message_finishes_and_commits_it_then_exits(tmp_path):
    stop = threading.Event()

    class StopMidSubmit(Submitter):
        def submit_event(self, event, **kwargs):
            stop.set()  # SIGTERM arrives while the intake is being saved
            return super().submit_event(event, **kwargs)

    submitter = StopMidSubmit([])
    consumer = FakeConsumer([_message("e0"), _message("e1")])

    consume_loop(consumer, _pipeline(tmp_path, submitter), sleep=stop.wait, stop=stop)

    assert submitter.submitted == ["e0"]  # e0 completed, e1 left for the next pod
    assert consumer.commits == [0]
    assert any((tmp_path / "direct_applied").rglob("e0.json"))


def test_stop_during_backoff_exits_without_committing(tmp_path):
    stop = threading.Event()
    consumer = FakeConsumer([_message("e0")])

    def sleep(delay):
        stop.set()

    consume_loop(
        consumer, _pipeline(tmp_path, Submitter([RegistryUnavailable("down")])), sleep=sleep, stop=stop
    )

    assert consumer.commits == []  # e0 is redelivered on restart


def test_refused_message_is_set_aside_and_committed(tmp_path):
    refused = RegistryApiError("/save", 200, "REQ-VAL-001", "Commodity: choose a value")
    submitter = Submitter([refused, "ok"])
    consumer = FakeConsumer([_message("e0"), _message("e1")])

    _run(consumer, _pipeline(tmp_path, submitter))

    assert consumer.commits == [0, 1]
    assert submitter.submitted == ["e1"]
    note = json.loads((tmp_path / "failed" / "harvesting" / "e0.json").read_text(encoding="utf-8"))
    assert note["error_type"] == "RegistryApiError"
    assert "REQ-VAL-001" in note["error"]
    assert note["message"]["event_id"] == "e0"


def test_unreadable_message_is_set_aside_by_position(tmp_path):
    consumer = FakeConsumer([b"not json", _message("e1")])
    _run(consumer, _pipeline(tmp_path, Submitter([])))
    assert consumer.commits == [0, 1]
    note = json.loads((tmp_path / "failed" / "_unreadable" / "p0-o0.json").read_text(encoding="utf-8"))
    assert note["message"] == "not json"


def test_missing_farmer_id_is_held_and_committed(tmp_path):
    consumer = FakeConsumer([_message("e0", [{"farmer_id": None, "fayda_fan_id": "1234567890123456"}])])
    submitter = Submitter([])
    _run(consumer, _pipeline(tmp_path, submitter))
    assert consumer.commits == [0]
    assert submitter.submitted == []
    assert (tmp_path / "approval_queue" / "harvesting" / "e0.json").is_file()


class Reply:
    def __init__(self, status, body):
        self.status, self._body = status, json.dumps(body).encode()

    def read(self): return self._body
    def __enter__(self): return self
    def __exit__(self, *_): return False


def _http_error(code, body=b"{}"):
    return error.HTTPError("http://r", code, "x", {}, io.BytesIO(body))


SUCCESS = {"response_header": {"response_status": "SUCCESS"},
           "response_body": {"response_payload": {"farmer_id": "FR-1"}}}


def _submitter(monkeypatch, replies, *, client_credentials=False):
    raw = {"enabled": True, "base_url": "http://r", "retry_attempts": 2}
    if client_credentials:
        raw["auth"] = {"token_url": "http://kc/token", "client_id": "ifarm-datashare"}
        monkeypatch.setenv("IFARM_REGISTRY_CLIENT_SECRET", "s")
    cfg = parse_registry_intake_config(raw, fallback_timeout=1, fallback_retries=1,
                                       fallback_bearer_token=None if client_credentials else "static")
    sent = []

    def urlopen(req, timeout):
        if req.full_url == "http://kc/token":
            sent.append(("token", None))
            return Reply(200, {"access_token": f"tok{len(sent)}", "expires_in": 300})
        sent.append(("api", req.get_header("Authorization")))
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(registry_intake.request, "urlopen", urlopen)
    monkeypatch.setattr(auth.request, "urlopen", urlopen)
    monkeypatch.setattr(registry_intake.time, "sleep", lambda s: None)
    return RegistryIntakeSubmitter(cfg), sent


def test_envelope_error_is_a_refusal(monkeypatch):
    body = {"response_header": {"response_status": "FAILURE", "response_error_code": "REQ-VAL-001"}}
    sub, _ = _submitter(monkeypatch, [Reply(200, body)])
    with pytest.raises(RegistryApiError) as raised:
        sub._post("/p", {}, once=False)
    assert raised.value.code == "REQ-VAL-001"


def test_422_is_a_refusal_not_retried(monkeypatch):
    sub, sent = _submitter(monkeypatch, [_http_error(422, b'{"detail":"bad"}')])
    with pytest.raises(RegistryApiError):
        sub._post("/p", {}, once=False)
    assert len(sent) == 1


@pytest.mark.parametrize("failure", [_http_error(503), error.URLError("refused"), _http_error(404)])
def test_outage_or_missing_route_is_unavailable(monkeypatch, failure):
    sub, _ = _submitter(monkeypatch, [failure, failure])
    with pytest.raises(RegistryUnavailable):
        sub._post("/p", {}, once=False)


def test_static_token_401_is_unavailable(monkeypatch):
    sub, _ = _submitter(monkeypatch, [_http_error(401)])
    with pytest.raises(RegistryUnavailable):
        sub._post("/p", {}, once=True)


def test_client_credentials_token_is_fetched_reused_and_renewed_on_401(monkeypatch):
    sub, sent = _submitter(
        monkeypatch, [Reply(200, SUCCESS), _http_error(401), Reply(200, SUCCESS)], client_credentials=True
    )
    assert sub._post("/p", {}, once=True) == {"farmer_id": "FR-1"}
    assert sub._post("/p", {}, once=True) == {"farmer_id": "FR-1"}
    assert sent == [("token", None), ("api", "Bearer tok1"),
                    ("api", "Bearer tok1"), ("token", None), ("api", "Bearer tok4")]


def test_token_renewed_before_expiry(monkeypatch):
    provider = auth.TokenProvider(token_url="http://kc/token", client_id="c", client_secret="s")
    calls = []
    monkeypatch.setattr(auth.request, "urlopen",
                        lambda req, timeout: calls.append(1) or Reply(200, {"access_token": "t", "expires_in": 300}))
    clock = [1000.0]
    monkeypatch.setattr(auth.time, "time", lambda: clock[0])
    provider.token()
    clock[0] += 200          # 100 s left: still used
    provider.token()
    clock[0] += 50           # 50 s left, inside the margin: renewed
    provider.token()
    assert len(calls) == 2


def test_bad_client_secret_is_unavailable_not_a_refusal(monkeypatch):
    sub, _ = _submitter(monkeypatch, [], client_credentials=True)
    monkeypatch.setattr(auth.request, "urlopen", lambda req, timeout: (_ for _ in ()).throw(_http_error(401)))
    with pytest.raises(RegistryUnavailable):
        sub._post("/p", {}, once=True)

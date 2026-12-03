"""Independent zoom-capacity counterexamples: strict mocks, no browser or network."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from scripts import management_browser_zoom as zoom


NORMAL = dict(innerWidth=1424, innerHeight=805, outerWidth=1440, outerHeight=900,
              devicePixelRatio=1, cssZoom="1", bodyZoom="1", visualScale=1)
ENLARGED = dict(innerWidth=712, innerHeight=402, outerWidth=1440, outerHeight=900,
                devicePixelRatio=2, cssZoom="1", bodyZoom="1", visualScale=1)


@pytest.mark.parametrize("profile", ["normal", "enlarged"])
def test_visual_scale_boolean_is_not_numeric_zoom_evidence(profile):
    normal, enlarged = copy.deepcopy(NORMAL), copy.deepcopy(ENLARGED)
    (normal if profile == "normal" else enlarged)["visualScale"] = True
    with pytest.raises(ValueError):
        zoom.qualify_zoom(normal, enlarged, [])


@pytest.mark.asyncio
async def test_browser_terminate_timeout_escalates_to_bounded_kill(monkeypatch, tmp_path):
    class OwnedProcess:
        def __init__(self):
            self.terminated = False
            self.killed = False
            self.waits = []

        def poll(self):
            raise RuntimeError("synthetic startup failure")

        def terminate(self):
            self.terminated = True

        def wait(self, timeout):
            self.waits.append(timeout)
            if not self.killed:
                raise zoom.subprocess.TimeoutExpired("owned synthetic browser", timeout)
            return 0

        def kill(self):
            self.killed = True

    appdata = tmp_path / "AppData"
    approved = appdata / "Temp/opencode"
    approved.mkdir(parents=True)
    token = tmp_path / "synthetic-token"
    token.write_text("synthetic-once-only")
    monkeypatch.setenv("LOCALAPPDATA", str(appdata))
    process = OwnedProcess()
    launch = Mock(return_value=process)
    monkeypatch.setattr(zoom.subprocess, "Popen", launch)
    # Do not retain a second harness audit hook between tests. This does not
    # remove or alter the already-installed safe_pytest audit guard.
    monkeypatch.setattr(zoom.sys, "addaudithook", Mock())
    args = SimpleNamespace(url="http://127.0.0.1:18765", stage=approved / "owned-stage",
                           token_file=token, browser=Path("owned-synthetic-browser"))
    with pytest.raises(Exception):
        await zoom.run(args)
    launch.assert_called_once()
    assert process.terminated
    assert process.killed, "Timed-out owned browser must not be left running."
    assert len(process.waits) == 2
    assert all(0 < timeout <= 15 for timeout in process.waits)


@pytest.mark.asyncio
async def test_recorded_emulation_is_checked_before_success(monkeypatch, tmp_path):
    """A completed mocked run must reject forbidden methods in its own record."""
    appdata = tmp_path / "AppData"
    approved = appdata / "Temp/opencode"
    approved.mkdir(parents=True)
    token = tmp_path / "synthetic-token"
    token.write_text("synthetic-once-only")
    monkeypatch.setenv("LOCALAPPDATA", str(appdata))
    monkeypatch.setattr(zoom.sys, "addaudithook", Mock())

    def launch(command, **kwargs):
        profile = Path(next(arg.split("=", 1)[1] for arg in command
                            if arg.startswith("--user-data-dir=")))
        (profile / "DevToolsActivePort").write_text("18998\nsynthetic\n")
        return SimpleNamespace(terminate=Mock(), wait=Mock(return_value=0))

    monkeypatch.setattr(zoom.subprocess, "Popen", launch)

    class Context:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

    class Response(Context):
        status = 200

        async def json(self):
            return [{"type": "page", "webSocketDebuggerUrl":
                     "ws://127.0.0.1:18998/devtools/page/synthetic"}]

        async def read(self):
            return b"synthetic installed asset"

    class Session(Context):
        def get(self, *args, **kwargs):
            return Response()

        def ws_connect(self, *args, **kwargs):
            return Context()

    monkeypatch.setattr(zoom.aiohttp, "ClientSession", lambda **kwargs: Session())

    class CDP:
        instances = 0

        def __init__(self, socket, base):
            type(self).instances += 1
            self.factor = type(self).instances
            self.base, self.blocked, self.methods = base, 0, []

        async def call(self, method, **params):
            self.methods.append(method)
            if method == "Browser.getVersion":
                # Inject a recorded forbidden method, not an actual command.
                self.methods.append("Emulation.setPageScaleFactor")
            if method == "Page.captureScreenshot":
                return {"data": "c3ludGhldGlj"}
            if method == "Page.navigate" and params["url"] != self.base:
                self.blocked += 1
                return {"errorText": "net::ERR_BLOCKED_BY_CLIENT"}
            return {}

        async def settle(self, expression):
            pass

        async def evaluate(self, expression):
            if expression == zoom.METRICS:
                return copy.deepcopy(NORMAL if self.factor == 1 else ENLARGED)
            if expression == zoom.LAYOUT:
                return json.dumps({"controls": [], "pageOverflow": False})
            if "fetch('http://127.0.0.1:" in expression:
                self.blocked += 1
                return True
            return "synthetic-session"

    monkeypatch.setattr(zoom, "RecordedCDP", CDP)
    args = SimpleNamespace(url="http://127.0.0.1:18765", stage=approved / "owned-stage",
                           token_file=token, browser=Path("owned-synthetic-browser"))
    with pytest.raises(ValueError, match="emulation"):
        await zoom.run(args)

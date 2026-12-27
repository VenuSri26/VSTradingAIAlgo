import http.client
import sys
import time
from http.cookies import SimpleCookie
from urllib.parse import parse_qs, urlsplit
from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.desktop_login import CALLBACK, COOKIE, DASHBOARD, DesktopLogin, Vault, install


def test_same_browser_one_use(tmp_path):
    vault = Mock()
    vault.read.return_value = None
    exchange = Mock(return_value="synthetic-session")
    login = DesktopLogin(vault, exchange, port=0)
    app = FastAPI()
    install(app, login)
    client = TestClient(app, base_url=DASHBOARD, follow_redirects=False)
    form = {"key":"fixturekey", "secret":"fixturesecret"}
    for origin in ("http://example.org", "null"):
        result = client.post("/_desktop/kite/start", data=form, headers={"Origin":origin})
        assert result.headers["location"].endswith("login=denied")
        assert not login.pending
    result = client.post("/_desktop/kite/start", data=form, headers={"Origin":DASHBOARD})
    assert result.status_code == 303
    url = result.headers["location"]
    assert urlsplit(url).hostname == "kite.zerodha.com" and "fixturesecret" not in url
    state = parse_qs(parse_qs(urlsplit(url).query)["redirect_params"][0])["vst_state"][0]
    cookie = SimpleCookie(result.headers["set-cookie"])[COOKIE].value
    port = login.server.server_port

    def callback(verifier, nonce):
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=4)
        try:
            connection.request("GET", CALLBACK + "?status=success&request_token=fixture&vst_state=" + verifier,
                               headers={"Cookie": f"{COOKIE}={nonce}"})
            res = connection.getresponse()
            assert res.status == 303
            return res.getheader("Location")
        finally:
            connection.close()

    assert "unmatched" in callback("other", cookie)
    assert "unmatched" in callback(state, "other")
    exchange.assert_not_called()
    assert callback(state, cookie) == DASHBOARD + "/settings"
    assert not login.finish({"vst_state":[state],"request_token":["fixture"]}, cookie)
    exchange.assert_called_once_with("fixturekey", "fixturesecret", "fixture")
    vault.save.assert_called_once_with("fixturekey", "fixturesecret", "synthetic-session")
    assert login.status() == {"configured":True, "result":"SAVED"}
    for _ in range(40):
        if login.server is None:
            break
        time.sleep(.05)
    assert login.server is None


def test_bad_or_expired_callback_preserves_previous_session():
    vault = Mock()
    vault.read.return_value = {"key":"testkey", "secret":"testsecret"}
    exchange = Mock(side_effect=RuntimeError("private error"))
    login = DesktopLogin(vault, exchange, port=0)
    login.pending = ("state", "nonce", time.monotonic()-1, "key", "secret")
    query = {"vst_state":["state"],"request_token":["fixture"]}
    assert not login.finish(query, "nonce")
    exchange.assert_not_called()
    login.pending = ("state", "nonce", time.monotonic()+10, "key", "secret")
    assert login.finish(query, "nonce")
    assert login.status()["result"] == "EXCHANGE_FAILED"
    vault.save.assert_not_called()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows user protection")
def test_windows_vault_roundtrip(tmp_path):
    vault = Vault(tmp_path)
    assert vault.read() is None
    vault.save("testkey", "fixture-secret", "first-token")
    assert vault.session(tmp_path) == ("testkey","first-token")
    assert b"fixture-secret" not in vault.path.read_bytes()
    vault.save("testkey", "fixture-secret", "second-token")
    assert vault.session(tmp_path) == ("testkey","second-token")
    assert len(list(tmp_path.iterdir())) == 1

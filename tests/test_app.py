"""Tests for the Streamlit app (app.py).

Focus areas:
  * Bug B fix — login must work when APP_PASSWORD is configured
    (the old code used ``st.secrets.get()``, which does not exist and
    raised AttributeError, silently breaking login entirely).
  * Login throttling — repeated wrong passwords lock the user out.
  * Constant-time password comparison.
  * Bug C fix — token-usage display de-duplicates shared model instances.
  * Bug D fix — run_async executes coroutines cleanly.
"""

import asyncio

import pytest
from streamlit.testing.v1 import AppTest

import app


APP_FILE = app.__file__


# --------------------------------------------------------------------------
# run_async (Bug D)
# --------------------------------------------------------------------------

def test_run_async_returns_coroutine_result():
    async def coro():
        await asyncio.sleep(0)
        return 42

    assert app.run_async(coro()) == 42


def test_run_async_can_be_called_repeatedly():
    # The old implementation closed the loop each call; asyncio.run must
    # cope with being invoked many times in a row.
    async def coro(n):
        return n * 2

    assert [app.run_async(coro(i)) for i in range(4)] == [0, 2, 4, 6]


def test_run_async_propagates_exceptions():
    async def boom():
        raise ValueError("kaboom")

    with pytest.raises(ValueError, match="kaboom"):
        app.run_async(boom())


# --------------------------------------------------------------------------
# get_configured_password — Bug B (st.secrets.get() does not exist)
# --------------------------------------------------------------------------

class _LegacySecrets:
    """A Streamlit-Secrets-like mapping WITHOUT a .get() method.

    Older Streamlit releases (within this project's streamlit>=1.30.0
    floor) shipped a Secrets object that supported ``in`` and ``[]`` but
    not ``.get()``. The original ``st.secrets.get("APP_PASSWORD", "")``
    raised AttributeError against such an object, silently breaking
    login. This double models that object so the fix has a real
    regression guard regardless of the installed Streamlit version.
    """

    def __init__(self, data):
        self._data = dict(data)

    def __contains__(self, key):
        return key in self._data

    def __getitem__(self, key):
        return self._data[key]

    # Deliberately NO .get() — accessing it raises AttributeError,
    # exactly like the old Streamlit Secrets object.


def test_get_configured_password_reads_value():
    secrets = _LegacySecrets({"APP_PASSWORD": "s3cret"})
    assert app.get_configured_password(secrets) == "s3cret"


def test_get_configured_password_missing_key_returns_empty():
    secrets = _LegacySecrets({"OTHER": "x"})
    assert app.get_configured_password(secrets) == ""


def test_get_configured_password_does_not_call_dot_get():
    # Regression guard for Bug B: the implementation must use the
    # membership pattern, not ``.get()``. With a Secrets object that
    # lacks ``.get()``, the old code raised AttributeError; the fix must
    # return the value cleanly.
    secrets = _LegacySecrets({"APP_PASSWORD": "via-membership"})
    assert not hasattr(secrets, "get")  # sanity: the double has no .get
    assert app.get_configured_password(secrets) == "via-membership"


def test_get_configured_password_coerces_to_str():
    # A non-string secret value must still come back as a string so
    # hmac.compare_digest does not choke.
    secrets = _LegacySecrets({"APP_PASSWORD": 12345})
    result = app.get_configured_password(secrets)
    assert result == "12345"
    assert isinstance(result, str)


# --------------------------------------------------------------------------
# check_password — Bug B end-to-end + throttling
# --------------------------------------------------------------------------

def test_login_succeeds_with_correct_password():
    # Bug B regression guard: with APP_PASSWORD set, a correct password
    # must authenticate (previously st.secrets.get() broke this path).
    at = AppTest.from_file(APP_FILE)
    at.secrets["APP_PASSWORD"] = "correct-horse"
    at.run()

    assert at.session_state["authenticated"] is False
    at.text_input(key="password_input").set_value("correct-horse").run()
    at.button(key="login").click().run()

    assert at.session_state["authenticated"] is True


def test_login_fails_with_wrong_password():
    at = AppTest.from_file(APP_FILE)
    at.secrets["APP_PASSWORD"] = "correct-horse"
    at.run()

    at.text_input(key="password_input").set_value("wrong").run()
    at.button(key="login").click().run()

    assert at.session_state["authenticated"] is False
    assert len(at.error) >= 1


def test_login_reports_when_password_not_configured():
    # An empty / unset APP_PASSWORD must yield a friendly "not configured"
    # error, never authentication. (We use an empty string because the
    # repo ships a local .streamlit/secrets.toml that AppTest would
    # otherwise pick up.)
    at = AppTest.from_file(APP_FILE)
    at.secrets["APP_PASSWORD"] = ""
    at.run()

    at.text_input(key="password_input").set_value("anything").run()
    at.button(key="login").click().run()

    assert at.session_state["authenticated"] is False
    assert any("APP_PASSWORD" in e.value or "未設定" in e.value or "not configured" in e.value
               for e in at.error)


def test_empty_password_input_never_authenticates():
    # Submitting a blank password against a configured APP_PASSWORD must
    # not authenticate (hmac.compare_digest of "" vs real password fails).
    at = AppTest.from_file(APP_FILE)
    at.secrets["APP_PASSWORD"] = "correct-horse"
    at.run()

    at.text_input(key="password_input").set_value("").run()
    at.button(key="login").click().run()

    assert at.session_state["authenticated"] is False


def test_login_locks_out_after_repeated_failures():
    at = AppTest.from_file(APP_FILE)
    at.secrets["APP_PASSWORD"] = "correct-horse"
    at.run()

    # Exhaust the allowed attempts with wrong passwords.
    for _ in range(app.MAX_LOGIN_ATTEMPTS):
        at.text_input(key="password_input").set_value("wrong").run()
        at.button(key="login").click().run()

    # Now locked: even the correct password is refused.
    assert at.session_state["login_locked_until"] > 0
    at.text_input(key="password_input").set_value("correct-horse").run()
    at.button(key="login").click().run()
    assert at.session_state["authenticated"] is False


def test_successful_login_resets_failure_counter():
    at = AppTest.from_file(APP_FILE)
    at.secrets["APP_PASSWORD"] = "correct-horse"
    at.run()

    # A couple of failures, then a success.
    for _ in range(app.MAX_LOGIN_ATTEMPTS - 1):
        at.text_input(key="password_input").set_value("wrong").run()
        at.button(key="login").click().run()
    assert at.session_state["login_failures"] == app.MAX_LOGIN_ATTEMPTS - 1

    at.text_input(key="password_input").set_value("correct-horse").run()
    at.button(key="login").click().run()

    assert at.session_state["authenticated"] is True
    assert at.session_state["login_failures"] == 0


# --------------------------------------------------------------------------
# display_token_usage — Bug C (shared instances de-duplicated)
# --------------------------------------------------------------------------

def _shared_instance_script():
    """Streamlit script: one model instance assigned to several roles."""
    import app as app_module

    class _M:
        def __init__(self, name, tok):
            self._name, self._tok = name, tok

        def get_token_usage(self):
            return self._tok

        def format_header(self):
            return self._name

    shared = _M("Shared", (10, 20))
    other = _M("Other", (30, 40))
    app_module.display_token_usage(
        {"china": shared, "taiwan": shared, "usa": other, "referee": shared}
    )


def _distinct_models_script():
    """Streamlit script: a plain list of two distinct models."""
    import app as app_module

    class _M:
        def __init__(self, name, tok):
            self._name, self._tok = name, tok

        def get_token_usage(self):
            return self._tok

        def format_header(self):
            return self._name

    app_module.display_token_usage([_M("A", (1, 2)), _M("B", (3, 4))])


def test_display_token_usage_handles_shared_model_instances():
    # Bug C hardening: a single model instance can be assigned to several
    # wargame roles. The fixed code de-duplicates by identity *once*
    # before allocating columns (the old code derived the column count
    # and the iteration from two separate de-dup passes). The total must
    # count each unique model exactly once.
    at = AppTest.from_function(_shared_instance_script)
    at.run()

    assert not at.exception
    # Total reflects each *unique* model once: (10+20) + (30+40) = 100.
    assert any("100" in info.value for info in at.info)


def test_display_token_usage_with_distinct_models():
    at = AppTest.from_function(_distinct_models_script)
    at.run()

    assert not at.exception
    # 1+2+3+4 = 10 total tokens.
    assert any("10" in info.value for info in at.info)

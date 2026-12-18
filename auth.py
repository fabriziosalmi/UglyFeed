"""Who may use the GUI: whoever knows its password.

The GUI changes the configuration, runs scripts and holds API keys, so it does
not open without a password. UGLYFEED_GUI_PASSWORD chooses it. Without it, one is
generated when the GUI is first opened and printed on the standard error of the
server, which `docker logs` shows. UGLYFEED_GUI_NO_PASSWORD=1 opens the GUI to anyone
who reaches it: only for a GUI behind an authenticating proxy of your own.
"""

import hmac
import os
import secrets
import sys
import time

ENV_PASSWORD = "UGLYFEED_GUI_PASSWORD"
ENV_OPEN = "UGLYFEED_GUI_NO_PASSWORD"
SESSION_KEY = "uglyfeed_authenticated"
SECRET_WORDS = ("key", "token", "secret", "password")

_generated = None


def gui_is_open():
    """True when the operator chose to run the GUI without a password."""
    return os.environ.get(ENV_OPEN, "") == "1"


def chosen_password():
    """The password set in the environment, or an empty string."""
    return os.environ.get(ENV_PASSWORD, "")


def generated_password():
    """The password of this process when none was chosen, printed once."""
    global _generated  # pylint: disable=global-statement
    if _generated is None:
        _generated = secrets.token_urlsafe(18)
        print(f"UglyFeed GUI password: {_generated} (set {ENV_PASSWORD} to choose one)",
              file=sys.stderr, flush=True)
    return _generated


def password_matches(candidate):
    """Compare in constant time with the password in force."""
    expected = chosen_password() or generated_password()
    return hmac.compare_digest(candidate.encode("utf-8"), expected.encode("utf-8"))


def require_login(st):
    """Stop the page here until this session has given the password."""
    if gui_is_open() or st.session_state.get(SESSION_KEY):
        return
    if not chosen_password():
        generated_password()
    st.title("UglyFeed")
    with st.form("login"):
        candidate = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in")
    if chosen_password():
        st.caption(f"The password is the one set in {ENV_PASSWORD}.")
    else:
        st.caption("The password is printed in the log of the server "
                   f"(`docker logs` of the container). Set {ENV_PASSWORD} to choose one.")
    if submitted:
        if password_matches(candidate):
            st.session_state[SESSION_KEY] = True
            st.rerun()
        time.sleep(1)  # slows down guessing
        st.error("Wrong password.")
    st.stop()


def mask_secrets(data):
    """A copy of data where the values of keys that name a secret are hidden."""
    if isinstance(data, dict):
        masked = {}
        for key, value in data.items():
            if isinstance(value, str) and value and any(w in str(key).lower() for w in SECRET_WORDS):
                masked[key] = "****" + (value[-4:] if len(value) > 12 else "")
            else:
                masked[key] = mask_secrets(value)
        return masked
    if isinstance(data, list):
        return [mask_secrets(item) for item in data]
    return data

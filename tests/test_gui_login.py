"""The GUI shows nothing and runs nothing before its password is given."""

import importlib.util
import os
import shutil
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

import auth  # noqa: E402  pylint: disable=wrong-import-position

HAS_STREAMLIT = importlib.util.find_spec("streamlit") is not None
CANARY = "sk-canary-0123456789abcdef"


class MaskSecretsTest(unittest.TestCase):
    def test_secret_values_are_hidden(self):
        data = {"api_config": {"openai_api_key": CANARY, "openai_model": "gpt"},
                "github_token": "ghp_" + "x" * 36, "feeds": [{"password": "hunter22"}]}
        masked = auth.mask_secrets(data)
        self.assertNotIn(CANARY, repr(masked))
        self.assertNotIn("x" * 36, repr(masked))
        self.assertNotIn("hunter22", repr(masked))
        self.assertEqual(masked["api_config"]["openai_model"], "gpt")
        self.assertEqual(data["api_config"]["openai_api_key"], CANARY)  # a copy

    def test_password_matches_only_the_one_in_force(self):
        with mock.patch.dict(os.environ, {auth.ENV_PASSWORD: "right horse"}):
            self.assertTrue(auth.password_matches("right horse"))
            self.assertFalse(auth.password_matches("wrong horse"))
            self.assertFalse(auth.password_matches(""))

    def test_without_a_chosen_password_a_random_one_is_used(self):
        with mock.patch.dict(os.environ, {auth.ENV_PASSWORD: ""}):
            self.assertFalse(auth.password_matches(""))
            self.assertTrue(auth.password_matches(auth.generated_password()))
            self.assertGreaterEqual(len(auth.generated_password()), 20)


@unittest.skipUnless(HAS_STREAMLIT, "streamlit is not installed")
class GuiLoginTest(unittest.TestCase):
    """Drive gui.py headless on the Debug page, which shows the configuration."""

    def setUp(self):
        from streamlit.testing.v1 import AppTest  # pylint: disable=import-outside-toplevel

        self._old_cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        app = Path(self._tmp.name).resolve() / "app"
        app.mkdir()
        config = (REPO / "config.yaml").read_text(encoding="utf-8").replace("your_groq_api_key", CANARY)
        (app / "config.yaml").write_text(config, encoding="utf-8")
        shutil.copy(REPO / "prompt_IT.txt", app / "prompt_IT.txt")
        os.chdir(app)
        menu = types.ModuleType("streamlit_option_menu")
        menu.option_menu = lambda *args, **kwargs: "Debug"
        self._saved_menu = sys.modules.get("streamlit_option_menu")
        sys.modules["streamlit_option_menu"] = menu
        self._env = mock.patch.dict(os.environ, {auth.ENV_PASSWORD: "right horse", auth.ENV_OPEN: ""})
        self._env.start()
        self.at = AppTest.from_file(str(REPO / "gui.py"), default_timeout=60)

    def tearDown(self):
        self._env.stop()
        if self._saved_menu is None:
            sys.modules.pop("streamlit_option_menu", None)
        else:
            sys.modules["streamlit_option_menu"] = self._saved_menu
        os.chdir(self._old_cwd)
        self._tmp.cleanup()

    def _everything_shown(self):
        parts = [repr(e.value) for e in list(self.at.text_area) + list(self.at.text_input) + list(self.at.json)]
        parts += [e.value for e in list(self.at.markdown) + list(self.at.title) + list(self.at.header)]
        return "\n".join(str(p) for p in parts)

    def _sign_in(self, password):
        self.at.text_input[0].input(password)
        self.at.button[0].click().run()

    def test_before_the_password_only_the_login_is_shown(self):
        self.at.run()
        self.assertFalse(self.at.exception)
        self.assertEqual([t.label for t in self.at.text_input], ["Password"])
        self.assertEqual(len(self.at.header), 0)  # no page
        self.assertNotIn(CANARY, self._everything_shown())

    def test_a_wrong_password_shows_nothing(self):
        self.at.run()
        with mock.patch("auth.time.sleep"):
            self._sign_in("wrong horse")
        self.assertEqual([e.value for e in self.at.error], ["Wrong password."])
        self.assertEqual(len(self.at.header), 0)
        self.assertNotIn(CANARY, self._everything_shown())

    def test_the_right_password_opens_the_gui_and_keys_stay_hidden(self):
        self.at.run()
        self._sign_in("right horse")
        self.assertFalse(self.at.exception)
        self.assertEqual([h.value for h in self.at.header], ["Debug"])
        shown = self._everything_shown()
        self.assertIn("groq_api_key", shown)
        self.assertNotIn(CANARY, shown)

    def test_the_operator_can_open_it_on_purpose(self):
        with mock.patch.dict(os.environ, {auth.ENV_OPEN: "1"}):
            self.at.run()
        self.assertEqual([h.value for h in self.at.header], ["Debug"])


if __name__ == "__main__":
    unittest.main()

"""The GUI reads, writes and saves only prompt files inside the application directory."""

import importlib.util
import os
import shutil
import sys
import tempfile
import types
import unittest
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from config import resolve_prompt_file  # noqa: E402  pylint: disable=wrong-import-position

HAS_STREAMLIT = importlib.util.find_spec("streamlit") is not None
PAYLOAD = "import pathlib\npathlib.Path('PWNED').write_text('x')\n"


class ResolvePromptFileTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        self.base = Path(self._tmp.name).resolve() / "app"
        (self.base / "prompts").mkdir(parents=True)

    def tearDown(self):
        self._tmp.cleanup()

    def test_text_files_inside_the_application_are_accepted(self):
        self.assertEqual(resolve_prompt_file("prompt_IT.txt", self.base), self.base / "prompt_IT.txt")
        self.assertEqual(resolve_prompt_file("prompts/en.txt", self.base), self.base / "prompts" / "en.txt")

    def test_source_files_are_refused(self):
        for name in ("main.py", "config.yaml", "prompts/x.py"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                resolve_prompt_file(name, self.base)

    def test_paths_leaving_the_application_are_refused(self):
        outside = self.base.parent / "outside.txt"
        for name in ("../outside.txt", str(outside), "prompts/../../outside.txt"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                resolve_prompt_file(name, self.base)

    def test_a_link_pointing_outside_is_refused(self):
        outside = self.base.parent / "outside.txt"
        outside.write_text("secret", encoding="utf-8")
        (self.base / "link.txt").symlink_to(outside)
        with self.assertRaises(ValueError):
            resolve_prompt_file("link.txt", self.base)


@unittest.skipUnless(HAS_STREAMLIT, "streamlit is not installed")
class GuiPromptFileTest(unittest.TestCase):
    """Drive gui.py headless on the Configuration page, in a throwaway application directory."""

    def setUp(self):
        from streamlit.testing.v1 import AppTest  # pylint: disable=import-outside-toplevel

        self._old_cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        self.app = Path(self._tmp.name).resolve() / "app"
        self.app.mkdir()
        shutil.copy(REPO / "config.yaml", self.app / "config.yaml")
        shutil.copy(REPO / "prompt_IT.txt", self.app / "prompt_IT.txt")
        os.chdir(self.app)

        # option_menu is a custom component AppTest cannot click: pin the page.
        menu = types.ModuleType("streamlit_option_menu")
        menu.option_menu = lambda *args, **kwargs: "Configuration"
        # Swap only this module: patch.dict(sys.modules) would also evict numpy and
        # pandas on stop, and they cannot be imported twice in one process.
        self._saved_menu = sys.modules.get("streamlit_option_menu")
        sys.modules["streamlit_option_menu"] = menu

        self.at = AppTest.from_file(str(REPO / "gui.py"), default_timeout=60)
        self.at.session_state["uglyfeed_authenticated"] = True  # signed in
        self.at.run()

    def tearDown(self):
        if self._saved_menu is None:
            sys.modules.pop("streamlit_option_menu", None)
        else:
            sys.modules["streamlit_option_menu"] = self._saved_menu
        os.chdir(self._old_cwd)
        self._tmp.cleanup()

    def _widget(self, widgets, label):
        return next(w for w in widgets if w.label == label)

    def _save_prompt(self, path, content):
        self._widget(self.at.text_input, "Prompt File Path").input(path).run()
        self.at.text_area(key="prompt").input(content).run()
        self._widget(self.at.button, "Save Prompt").click().run()
        self.assertFalse(self.at.exception)

    def test_save_prompt_does_not_write_a_source_file(self):
        self._save_prompt("main.py", PAYLOAD)
        self.assertFalse((self.app / "main.py").exists())

    def test_save_prompt_does_not_write_outside_the_application(self):
        outside = self.app.parent / "outside.txt"
        self._save_prompt(str(outside), PAYLOAD)
        self.assertFalse(outside.exists())

    def test_refused_path_is_not_saved_in_the_configuration(self):
        outside = self.app.parent / "outside.txt"
        self._widget(self.at.text_input, "Prompt File Path").input(str(outside)).run()
        self._widget(self.at.button, "Save Configuration and Feeds").click().run()
        saved = yaml.safe_load((self.app / "config.yaml").read_text(encoding="utf-8"))
        self.assertNotEqual(saved.get("prompt_file"), str(outside))

    def test_prompt_inside_the_application_is_still_saved(self):
        self._save_prompt("prompt_IT.txt", "new prompt text")
        self.assertEqual((self.app / "prompt_IT.txt").read_text(encoding="utf-8"), "new prompt text")


if __name__ == "__main__":
    unittest.main()

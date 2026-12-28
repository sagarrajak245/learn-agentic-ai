"""Fast tests without Docker, database or LLM. Run in project/:  python -m unittest"""
import tempfile
import unittest
from pathlib import Path

from app.settings import ConfigError, load


class SettingsTest(unittest.TestCase):
    def test_secret_is_read_from_a_file(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "password"
            path.write_text("abc123\n", encoding="utf-8")
            self.assertEqual(load({"DB_PASSWORD_FILE": str(path)}).db_password, "abc123")

    def test_all_problems_are_reported_together(self) -> None:
        with self.assertRaises(ConfigError) as error:
            load({"STEP_SECONDS": "fast"})
        self.assertIn("DB_PASSWORD", str(error.exception))
        self.assertIn("STEP_SECONDS", str(error.exception))

    def test_secrets_are_not_printed(self) -> None:
        self.assertNotIn("abc123", repr(load({"DB_PASSWORD": "abc123", "GROQ_API_KEY": "abc123"})))

    def test_step_must_be_shorter_than_the_grace_period(self) -> None:
        with self.assertRaises(ConfigError):
            load({"DB_PASSWORD": "x", "STEP_SECONDS": "35"})


if __name__ == "__main__":
    unittest.main()

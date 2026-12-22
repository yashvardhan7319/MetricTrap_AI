from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import os

from metrictrap import config


class ProjectLayoutTests(TestCase):
    def test_checkout_resources(self):
        self.assertTrue(config.IS_SOURCE_CHECKOUT)
        self.assertEqual(config.PACKAGE_ROOT.parent, config.ROOT_DIR / "backend")
        self.assertTrue(config.default_profiles_path().is_file())
        self.assertTrue(config.reference_report_path().is_file())

    def test_existing_database_and_new_location(self):
        with TemporaryDirectory() as folder, patch.dict(os.environ, {}, clear=True):
            root = Path(folder)
            with patch.object(config, "ROOT_DIR", root), patch.object(config, "IS_SOURCE_CHECKOUT", True):
                runtime = root / "runtime/database/runs.sqlite3"
                legacy = root / "artifacts/experiments/runs.sqlite3"
                self.assertEqual(config.default_db_path(), runtime)
                legacy.parent.mkdir(parents=True)
                legacy.touch()
                self.assertEqual(config.default_db_path(), legacy)
                runtime.parent.mkdir(parents=True)
                runtime.touch()
                self.assertEqual(config.default_db_path(), runtime)
                with patch.dict(os.environ, {"METRICTRAP_DB": str(root / "custom.sqlite3")}):
                    self.assertEqual(config.default_db_path(), root / "custom.sqlite3")

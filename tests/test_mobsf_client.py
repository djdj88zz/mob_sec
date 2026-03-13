import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import MagicMock

from app.mobsf_client import MobSFClient, MobSFConfig, run_pipeline


class TestMobSFClientPipeline(TestCase):
    def test_run_pipeline_saves_json(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp_path = Path(td)
            app_file = tmp_path / "sample.apk"
            app_file.write_bytes(b"apk")
            output_file = tmp_path / "result" / "mobsf.json"

            client = MobSFClient(MobSFConfig(base_url="http://localhost:8000", api_key="key"))
            client.upload_file = MagicMock(
                return_value={"hash": "abc", "scan_type": "apk", "file_name": "sample.apk"}
            )
            client.scan_file = MagicMock(return_value={"status": "ok"})
            client.download_report_json = MagicMock(
                return_value={"hash": "abc", "findings": []}
            )

            saved_path = run_pipeline(client, app_file, output_file)

            self.assertEqual(saved_path, output_file)
            self.assertTrue(output_file.exists())
            self.assertIn('"hash": "abc"', output_file.read_text(encoding="utf-8"))

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional


@dataclass
class MobSFConfig:
    base_url: str
    api_key: str
    verify_tls: bool = True
    timeout: int = 120


class MobSFClient:
    """Simple MobSF REST API client for upload -> scan -> JSON report."""

    def __init__(self, config: MobSFConfig) -> None:
        self.config = config
        self.base_url = config.base_url.rstrip("/")

    def _request(self, endpoint: str, data: bytes, content_type: str) -> Dict[str, Any]:
        url = f"{self.base_url}{endpoint}"
        req = urllib.request.Request(
            url,
            method="POST",
            data=data,
            headers={
                "Authorization": self.config.api_key,
                "Content-Type": content_type,
                "Accept": "application/json",
            },
        )

        context = None
        if not self.config.verify_tls:
            import ssl

            context = ssl._create_unverified_context()

        try:
            with urllib.request.urlopen(req, timeout=self.config.timeout, context=context) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"MobSF API error {exc.code} at {url}: {exc.read().decode('utf-8', errors='ignore')}") from exc

        if not isinstance(payload, dict):
            raise ValueError(f"Unexpected response payload from {url}: {payload!r}")
        return payload

    def upload_file(self, app_path: Path) -> Dict[str, Any]:
        boundary = f"----MobSFB{uuid.uuid4().hex}"
        mime_type = mimetypes.guess_type(app_path.name)[0] or "application/octet-stream"
        file_content = app_path.read_bytes()

        lines = [
            f"--{boundary}".encode(),
            (
                f'Content-Disposition: form-data; name="file"; filename="{app_path.name}"'
            ).encode(),
            f"Content-Type: {mime_type}".encode(),
            b"",
            file_content,
            f"--{boundary}--".encode(),
            b"",
        ]

        body = b"\r\n".join(lines)
        return self._request("/api/v1/upload", body, f"multipart/form-data; boundary={boundary}")

    def scan_file(self, upload_result: Dict[str, Any]) -> Dict[str, Any]:
        required_keys = ("hash", "scan_type", "file_name")
        missing = [key for key in required_keys if key not in upload_result]
        if missing:
            raise KeyError(
                "Upload response missing keys required for scan: " + ", ".join(missing)
            )

        data = urllib.parse.urlencode(
            {
                "hash": upload_result["hash"],
                "scan_type": upload_result["scan_type"],
                "file_name": upload_result["file_name"],
                "re_scan": 0,
            }
        ).encode("utf-8")

        return self._request("/api/v1/scan", data, "application/x-www-form-urlencoded")

    def download_report_json(self, app_hash: str) -> Dict[str, Any]:
        data = urllib.parse.urlencode({"hash": app_hash}).encode("utf-8")
        return self._request("/api/v1/report_json", data, "application/x-www-form-urlencoded")


def run_pipeline(
    mobsf: MobSFClient,
    app_path: Path,
    output_path: Path,
) -> Path:
    upload_result = mobsf.upload_file(app_path)
    mobsf.scan_file(upload_result)
    report_json = mobsf.download_report_json(upload_result["hash"])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report_json, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return output_path


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Upload mobile app to local MobSF, trigger scan, and download JSON report."
    )
    parser.add_argument("--app", required=True, help="Path to APK/IPA/ZIP file")
    parser.add_argument("--output", required=True, help="Path to save MobSF JSON report")
    parser.add_argument(
        "--base-url",
        default=os.getenv("MOBSF_BASE_URL", "http://127.0.0.1:8000"),
        help="MobSF base URL (default: MOBSF_BASE_URL or http://127.0.0.1:8000)",
    )
    parser.add_argument(
        "--api-key",
        default=os.getenv("MOBSF_API_KEY"),
        help="MobSF API key (default: MOBSF_API_KEY env)",
    )
    parser.add_argument(
        "--insecure",
        action="store_true",
        help="Disable TLS certificate verification",
    )
    return parser


def main() -> int:
    parser = build_arg_parser()
    args = parser.parse_args()

    if not args.api_key:
        parser.error("MobSF API key is required. Pass --api-key or set MOBSF_API_KEY.")

    app_path = Path(args.app)
    if not app_path.exists():
        parser.error(f"App file not found: {app_path}")

    output_path = Path(args.output)

    config = MobSFConfig(
        base_url=args.base_url,
        api_key=args.api_key,
        verify_tls=not args.insecure,
    )

    client = MobSFClient(config)
    saved_path = run_pipeline(client, app_path, output_path)
    print(f"MobSF JSON report saved to: {saved_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

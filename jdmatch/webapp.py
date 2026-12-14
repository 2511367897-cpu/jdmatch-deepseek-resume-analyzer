from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .deepseek_client import DEFAULT_MODEL, DeepSeekAPIError, DeepSeekClient
from .matcher import match_resume


ROOT_DIR = Path(__file__).resolve().parent.parent
INDEX_PATH = ROOT_DIR / "web" / "index.html"


class JDMatchHandler(BaseHTTPRequestHandler):
    server_version = "JDMatchLite/0.2"

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            self._send_bytes(INDEX_PATH.read_bytes(), "text/html; charset=utf-8")
            return
        if self.path == "/api/status":
            self._send_json(
                {
                    "configured": bool(os.environ.get("DEEPSEEK_API_KEY", "").strip()),
                    "provider": "DeepSeek",
                    "model": os.environ.get("DEEPSEEK_MODEL", DEFAULT_MODEL),
                }
            )
            return
        if self.path == "/health":
            self._send_json({"status": "ok", "service": "JDMatch Lite"})
            return
        self._send_json({"error": "页面不存在"}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        if self.path != "/api/analyze":
            self._send_json({"error": "接口不存在"}, HTTPStatus.NOT_FOUND)
            return
        try:
            payload = self._read_json()
            jd_text = str(payload.get("jd_text", "")).strip()
            resume_text = str(payload.get("resume_text", "")).strip()
            # Sending résumé text to a third party requires an explicit opt-in.
            use_ai = payload.get("use_ai", False)
            if type(use_ai) is not bool:
                self._send_json(
                    {"error": "use_ai 必须是 JSON 布尔值 true 或 false。"},
                    HTTPStatus.BAD_REQUEST,
                )
                return
            if not jd_text or not resume_text:
                self._send_json(
                    {"error": "岗位 JD 和简历文本都不能为空。"},
                    HTTPStatus.BAD_REQUEST,
                )
                return
            result = match_resume(resume_text, jd_text)
            response: dict = {"rule_result": result.to_dict(), "ai_analysis": None}
            if use_ai:
                client = DeepSeekClient.from_environment()
                response["model"] = client.model
                response["ai_analysis"] = client.analyse(resume_text, jd_text, result)
            self._send_json(response)
        except DeepSeekAPIError as exc:
            self._send_json({"error": str(exc)}, HTTPStatus.SERVICE_UNAVAILABLE)
        except (json.JSONDecodeError, ValueError):
            self._send_json({"error": "请求格式不正确。"}, HTTPStatus.BAD_REQUEST)
        except Exception:
            self._send_json(
                {"error": "分析过程中出现内部错误。"},
                HTTPStatus.INTERNAL_SERVER_ERROR,
            )

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 2_000_000:
            raise ValueError("invalid content length")
        payload = json.loads(self.rfile.read(length).decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("expected a JSON object")
        return payload

    def _send_json(self, data: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self._send_bytes(body, "application/json; charset=utf-8", status)

    def _send_bytes(
        self,
        body: bytes,
        content_type: str,
        status: HTTPStatus = HTTPStatus.OK,
    ) -> None:
        self.send_response(status.value)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        print("[JDMatch] " + (format % args))


def create_server(host: str, port: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), JDMatchHandler)

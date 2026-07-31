from __future__ import annotations

import json
import os
import ssl
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .matcher import MatchResult


DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-v4-flash"


class DeepSeekAPIError(RuntimeError):
    """A user-safe DeepSeek API error that never includes the API key."""


@dataclass(frozen=True)
class DeepSeekClient:
    api_key: str
    model: str = DEFAULT_MODEL
    base_url: str = DEFAULT_BASE_URL
    timeout: int = 60

    @classmethod
    def from_environment(cls) -> "DeepSeekClient":
        api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
        if not api_key:
            raise DeepSeekAPIError(
                "未找到 DEEPSEEK_API_KEY。请双击 start_macos.command 启动项目。"
            )
        return cls(
            api_key=api_key,
            model=os.environ.get("DEEPSEEK_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL,
            base_url=os.environ.get("DEEPSEEK_BASE_URL", DEFAULT_BASE_URL).rstrip("/"),
        )

    def analyse(self, resume_text: str, jd_text: str, rule_result: MatchResult) -> dict:
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "你是一名谨慎的中文求职材料顾问。请依据岗位JD、简历原文和"
                        "规则匹配结果给出可执行建议。不得捏造候选人未提供的经历、"
                        "技能、数字或成果。只输出合法 JSON，不要输出 Markdown。"
                    ),
                },
                {
                    "role": "user",
                    "content": self._build_prompt(resume_text, jd_text, rule_result),
                },
            ],
            "response_format": {"type": "json_object"},
            "thinking": {"type": "disabled"},
            "max_tokens": 1600,
            "stream": False,
        }
        data = self._post_json("/chat/completions", payload)
        try:
            content = data["choices"][0]["message"]["content"]
            parsed = json.loads(self._strip_code_fence(content))
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise DeepSeekAPIError("DeepSeek 返回内容无法解析为岗位分析结果。") from exc
        return self._validate_analysis(parsed)

    def _post_json(self, path: str, payload: dict) -> dict:
        request = Request(
            self.base_url + path,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(
                request,
                timeout=self.timeout,
                context=self._ssl_context(),
            ) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = self._safe_http_error(exc)
            raise DeepSeekAPIError(f"DeepSeek API 请求失败（HTTP {exc.code}）：{detail}") from exc
        except URLError as exc:
            raise DeepSeekAPIError("无法连接 DeepSeek API，请检查网络后重试。") from exc
        except TimeoutError as exc:
            raise DeepSeekAPIError("DeepSeek API 响应超时，请稍后重试。") from exc

    @staticmethod
    def _safe_http_error(exc: HTTPError) -> str:
        try:
            data = json.loads(exc.read().decode("utf-8"))
            return str(data.get("error", {}).get("message", "未知错误"))[:300]
        except Exception:
            return "未知错误"

    @staticmethod
    def _ssl_context() -> ssl.SSLContext:
        system_bundle = Path("/etc/ssl/cert.pem")
        if system_bundle.exists():
            return ssl.create_default_context(cafile=str(system_bundle))
        return ssl.create_default_context()

    @staticmethod
    def _strip_code_fence(content: str) -> str:
        text = content.strip()
        if text.startswith("```"):
            lines = text.splitlines()[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines)
        return text.strip()

    @staticmethod
    def _validate_analysis(data: object) -> dict:
        if not isinstance(data, dict):
            raise DeepSeekAPIError("DeepSeek 返回的岗位分析不是 JSON 对象。")
        list_fields = ("strengths", "gaps", "resume_rewrites", "learning_plan")
        for field in list_fields:
            value = data.get(field, [])
            if not isinstance(value, list):
                value = [str(value)]
            data[field] = [str(item) for item in value]
        for field in ("summary", "interview_pitch"):
            data[field] = str(data.get(field, ""))
        return data

    @staticmethod
    def _build_prompt(resume_text: str, jd_text: str, rule_result: MatchResult) -> str:
        return (
            "请根据以下材料输出 JSON 岗位匹配分析。\n\n"
            f"岗位 JD：\n{jd_text}\n\n"
            f"简历文本：\n{resume_text}\n\n"
            f"规则匹配结果：{json.dumps(rule_result.to_dict(), ensure_ascii=False)}\n\n"
            "JSON 必须严格包含：\n"
            "{\n"
            '  "summary": "2到3句话的匹配结论",\n'
            '  "strengths": ["有原文证据的优势"],\n'
            '  "gaps": ["确实缺失或表述不足的内容"],\n'
            '  "resume_rewrites": ["不捏造事实的简历改写建议"],\n'
            '  "learning_plan": ["按优先级排列的学习任务"],\n'
            '  "interview_pitch": "60秒以内的中文面试介绍"\n'
            "}\n"
            "如果某项能力在简历里没有证据，只能建议学习或补充真实证据，不能说候选人已经掌握。"
        )


def render_ai_markdown(analysis: dict) -> str:
    def bullets(items: list[str]) -> str:
        return "\n".join(f"- {item}" for item in items) if items else "- 无"

    return (
        "\n## DeepSeek AI 分析\n\n"
        f"{analysis.get('summary', '')}\n\n"
        "### 优势\n\n"
        f"{bullets(analysis.get('strengths', []))}\n\n"
        "### 差距\n\n"
        f"{bullets(analysis.get('gaps', []))}\n\n"
        "### 简历改写建议\n\n"
        f"{bullets(analysis.get('resume_rewrites', []))}\n\n"
        "### 学习顺序\n\n"
        f"{bullets(analysis.get('learning_plan', []))}\n\n"
        "### 面试介绍\n\n"
        f"{analysis.get('interview_pitch', '')}\n"
    )

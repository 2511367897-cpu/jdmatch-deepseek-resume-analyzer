"""Core matching logic for JDMatch Lite.

The project deliberately uses transparent dictionary and string matching so a
beginner can explain every score in an interview.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Iterable


SKILL_ALIASES: dict[str, tuple[str, ...]] = {
    "Python": ("python",),
    "C++": ("c++", "cpp"),
    "JSON/JSONL": ("json", "jsonl"),
    "Git/GitHub": ("git", "github"),
    "FastAPI": ("fastapi",),
    "REST API": ("rest api", "restful api", "restful"),
    "pytest": ("pytest",),
    "GitHub Actions": ("github actions",),
    "Prompt": ("prompt", "提示词"),
    "大模型评测": ("大模型评测", "llm evaluation", "模型评测"),
    "数据质量": ("数据质量", "数据质检", "质量检查", "质检"),
    "评分规则": ("评分规则", "评分标准", "rubric"),
    "Badcase分析": ("badcase", "低分样本", "错误样本", "错误分析"),
    "批量数据处理": ("批量处理", "批量评测", "批量数据", "数据处理"),
    "自动化测试": ("自动化测试", "单元测试", "测试用例"),
}


@dataclass(frozen=True)
class MatchResult:
    score: int
    matched: tuple[str, ...]
    missing: tuple[str, ...]
    resume_only: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _normalized(text: str) -> str:
    return " ".join(text.lower().replace("／", "/").split())


def extract_skills(text: str) -> set[str]:
    """Return canonical skill names found in Chinese or English text."""
    normalized = _normalized(text)
    found: set[str] = set()
    for canonical, aliases in SKILL_ALIASES.items():
        if any(alias in normalized for alias in aliases):
            found.add(canonical)
    return found


def _sorted(values: Iterable[str]) -> tuple[str, ...]:
    return tuple(sorted(values, key=str.casefold))


def match_resume(resume_text: str, jd_text: str) -> MatchResult:
    """Compare resume skills with JD skills using an explainable coverage score."""
    required = extract_skills(jd_text)
    present = extract_skills(resume_text)
    matched = required & present
    missing = required - present
    score = round(len(matched) / len(required) * 100) if required else 0
    return MatchResult(
        score=score,
        matched=_sorted(matched),
        missing=_sorted(missing),
        resume_only=_sorted(present - required),
    )


def render_markdown_report(result: MatchResult) -> str:
    """Create a readable report that explains the score and next actions."""
    def bullets(items: tuple[str, ...]) -> str:
        return "\n".join(f"- {item}" for item in items) if items else "- 无"

    return (
        "# JDMatch Lite 匹配报告\n\n"
        f"**关键词覆盖率：{result.score}%**\n\n"
        "## 已覆盖关键词\n\n"
        f"{bullets(result.matched)}\n\n"
        "## 待补充或待学习关键词\n\n"
        f"{bullets(result.missing)}\n\n"
        "## 简历中已有、但本岗位未重点要求\n\n"
        f"{bullets(result.resume_only)}\n\n"
        "> 分数只表示预设关键词覆盖情况，不代表候选人的真实能力或录用概率。\n"
    )

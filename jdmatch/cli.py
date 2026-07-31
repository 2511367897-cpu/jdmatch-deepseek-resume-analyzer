"""Command-line entry point for JDMatch Lite."""

from __future__ import annotations

import argparse
from pathlib import Path

from .deepseek_client import DeepSeekClient, render_ai_markdown
from .matcher import match_resume, render_markdown_report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Match resume keywords to a job description")
    parser.add_argument("--jd", type=Path, required=True, help="job description text file")
    parser.add_argument("--resume", type=Path, required=True, help="resume text file")
    parser.add_argument("--out", type=Path, required=True, help="output Markdown report")
    parser.add_argument(
        "--ai",
        action="store_true",
        help="use DeepSeek to add a structured resume review and learning plan",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    jd_text = args.jd.read_text(encoding="utf-8")
    resume_text = args.resume.read_text(encoding="utf-8")
    result = match_resume(resume_text, jd_text)
    report = render_markdown_report(result)
    if args.ai:
        client = DeepSeekClient.from_environment()
        report += render_ai_markdown(client.analyse(resume_text, jd_text, result))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(report, encoding="utf-8")
    print(f"匹配完成：{result.score}% -> {args.out}")


if __name__ == "__main__":
    main()

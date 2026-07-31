from jdmatch.matcher import extract_skills, match_resume, render_markdown_report


def test_extracts_chinese_and_english_aliases():
    skills = extract_skills("使用 Python、JSONL 和 pytest，参与大模型评测与质检")
    assert {"Python", "JSON/JSONL", "pytest", "大模型评测", "数据质量"} <= skills


def test_match_score_and_missing_keywords():
    result = match_resume(
        "掌握 Python、JSON、Git，参与数据质检",
        "要求 Python、JSON、Git、pytest 和大模型评测经验",
    )
    assert result.score == 60
    assert result.missing == ("pytest", "大模型评测")


def test_report_contains_explanation():
    result = match_resume("Python", "Python、pytest")
    report = render_markdown_report(result)
    assert "关键词覆盖率：50%" in report
    assert "不代表候选人的真实能力" in report

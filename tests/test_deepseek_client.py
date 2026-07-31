from jdmatch.deepseek_client import DeepSeekClient, render_ai_markdown


def test_validates_and_normalizes_analysis():
    data = DeepSeekClient._validate_analysis(
        {
            "summary": "匹配度一般",
            "strengths": ["Python"],
            "gaps": "FastAPI",
            "resume_rewrites": [],
            "learning_plan": ["先学接口"],
            "interview_pitch": "这是一个双层分析项目。",
        }
    )
    assert data["gaps"] == ["FastAPI"]


def test_renders_ai_markdown():
    report = render_ai_markdown(
        {
            "summary": "匹配度一般",
            "strengths": ["Python"],
            "gaps": ["FastAPI"],
            "resume_rewrites": ["补充真实项目证据"],
            "learning_plan": ["先学接口"],
            "interview_pitch": "这是一个双层分析项目。",
        }
    )
    assert "DeepSeek AI 分析" in report
    assert "FastAPI" in report

from pipeline import (
    JudgeResult,
    _extract_overall_score,
    _normalize_judge_result,
    _validate_with_retry,
)


class DummySchema(JudgeResult):
    pass


def test_extract_overall_score_handles_numeric_string():
    judgment = {"overall_score": "8.5"}
    assert _extract_overall_score(judgment) == 8.5


def test_extract_overall_score_handles_missing_value():
    assert _extract_overall_score({}) == 0.0


def test_normalize_judge_result_clamps_and_fills_keys():
    j = JudgeResult(scores={"coherence": 11.7}, overall_score=0)
    normalized = _normalize_judge_result(j)
    assert normalized.scores["coherence"] == 10.0
    assert "prompt_alignment" in normalized.scores
    assert 1.0 <= normalized.overall_score <= 10.0


def test_validate_with_retry_uses_second_response_if_first_invalid():
    calls = {"n": 0}

    def fake_call_model(prompt: str, temperature: float = 0.0) -> str:
        calls["n"] += 1
        if calls["n"] == 1:
            return "not-json"
        return '{"scores": {"coherence": 8.0}, "overall_score": 8.0, "issues": [], "revision_instructions": []}'

    fallback = JudgeResult(overall_score=1.0)
    result = _validate_with_retry(
        call_model=fake_call_model,
        prompt="test",
        schema=JudgeResult,
        fallback=fallback,
        temperature=0.1,
        stage="judge",
    )
    assert result.overall_score == 8.0
    assert calls["n"] == 2

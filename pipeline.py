"""Core story pipeline: parse -> plan -> draft -> judge -> revise once."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Type, TypeVar

from pydantic import BaseModel, Field, ValidationError

from prompts import (
    judge_prompt,
    parser_prompt,
    planner_prompt,
    reviser_prompt,
    storyteller_prompt,
)


PASS_THRESHOLD = 8.0


class ParsedRequest(BaseModel):
    age_band: str = "unknown"
    characters: List[str] = Field(default_factory=list)
    setting: str = "cozy town"
    theme: str = "kindness"
    constraints: List[str] = Field(default_factory=list)


class StoryPlan(BaseModel):
    title: str = "A Gentle Adventure"
    beginning: str = "A child meets a friend."
    middle: str = "They solve a small problem with kindness."
    ending: str = "Everyone feels safe and ready for sleep."
    moral: str = "Kindness helps everyone."
    vocabulary_level: str = "simple"
    length_target_words: int = 300


class JudgeResult(BaseModel):
    scores: Dict[str, float] = Field(default_factory=dict)
    overall_score: float = 0.0
    issues: List[str] = Field(default_factory=list)
    revision_instructions: List[str] = Field(default_factory=list)


@dataclass
class StoryResult:
    final_story: str
    draft_story: str
    revised_story: str | None
    draft_judgment: Dict[str, Any]
    revised_judgment: Dict[str, Any] | None
    used_revision: bool


T = TypeVar("T", bound=BaseModel)


def _correction_prompt(schema_name: str, original_prompt: str, bad_output: str) -> str:
    return (
        f"Your previous response could not be parsed as valid {schema_name} JSON.\\n"
        "Return ONLY valid JSON, with no markdown and no extra text.\\n\\n"
        f"Original prompt:\\n{original_prompt}\\n\\n"
        f"Previous output:\\n{bad_output}"
    )



def _validate_with_retry(
    call_model: Callable[..., str],
    prompt: str,
    schema: Type[T],
    fallback: T,
    temperature: float,
    stage: str,
) -> T:
    raw = call_model(prompt, temperature=temperature)
    try:
        return schema.model_validate_json(raw)
    except ValidationError:
        print(f"[{stage}] invalid JSON; retrying once")
        retry_raw = call_model(
            _correction_prompt(schema.__name__, prompt, raw),
            temperature=0.0,
        )
        try:
            return schema.model_validate_json(retry_raw)
        except ValidationError:
            print(f"[{stage}] invalid JSON after retry; using fallback")
            return fallback



def _clamp_score(value: float) -> float:
    value = max(1.0, min(10.0, value))
    return round(value, 1)



def _normalize_judge_result(judge: JudgeResult) -> JudgeResult:
    normalized_scores: Dict[str, float] = {}
    for key, value in judge.scores.items():
        normalized_scores[key] = _clamp_score(float(value))

    expected_keys = [
        "age_appropriateness",
        "bedtime_tone",
        "coherence",
        "creativity",
        "prompt_alignment",
    ]
    for key in expected_keys:
        normalized_scores.setdefault(key, 1.0)

    avg = sum(normalized_scores.values()) / len(normalized_scores)
    overall = _clamp_score(float(judge.overall_score))
    # Keep judge consistency: if drift is large, anchor overall to category mean.
    if abs(overall - avg) > 2.0:
        overall = round(avg, 1)

    return JudgeResult(
        scores=normalized_scores,
        overall_score=overall,
        issues=judge.issues,
        revision_instructions=judge.revision_instructions,
    )



def _extract_overall_score(judgment: Dict[str, Any]) -> float:
    score = judgment.get("overall_score", 0)
    try:
        return float(score)
    except (TypeError, ValueError):
        return 0.0



def run_pipeline(user_request: str, call_model: Callable[..., str]) -> StoryResult:
    parsed = _validate_with_retry(
        call_model=call_model,
        prompt=parser_prompt(user_request),
        schema=ParsedRequest,
        fallback=ParsedRequest(),
        temperature=0.1,
        stage="parser",
    )

    plan = _validate_with_retry(
        call_model=call_model,
        prompt=planner_prompt(parsed.model_dump_json()),
        schema=StoryPlan,
        fallback=StoryPlan(),
        temperature=0.2,
        stage="planner",
    )
    print("[planner] generated outline")

    draft_story = call_model(storyteller_prompt(plan.model_dump_json()), temperature=0.7)

    draft_judgment_raw = _validate_with_retry(
        call_model=call_model,
        prompt=judge_prompt(user_request, draft_story),
        schema=JudgeResult,
        fallback=JudgeResult(
            scores={
                "age_appropriateness": 1.0,
                "bedtime_tone": 1.0,
                "coherence": 1.0,
                "creativity": 1.0,
                "prompt_alignment": 1.0,
            },
            overall_score=1.0,
            issues=["Could not parse judge output"],
            revision_instructions=["Improve age fit, coherence, bedtime tone, and prompt alignment."],
        ),
        temperature=0.1,
        stage="judge",
    )
    draft_judgment = _normalize_judge_result(draft_judgment_raw).model_dump()

    draft_score = _extract_overall_score(draft_judgment)
    print(f"[judge] draft score: {draft_score}")
    if draft_score >= PASS_THRESHOLD:
        return StoryResult(
            final_story=draft_story,
            draft_story=draft_story,
            revised_story=None,
            draft_judgment=draft_judgment,
            revised_judgment=None,
            used_revision=False,
        )

    print("[reviser] applying revision pass")
    revised_story = call_model(reviser_prompt(draft_story, json.dumps(draft_judgment)), temperature=0.5)
    revised_judgment_raw = _validate_with_retry(
        call_model=call_model,
        prompt=judge_prompt(user_request, revised_story),
        schema=JudgeResult,
        fallback=JudgeResult(overall_score=1.0),
        temperature=0.1,
        stage="judge",
    )
    revised_judgment = _normalize_judge_result(revised_judgment_raw).model_dump()
    revised_score = _extract_overall_score(revised_judgment)

    final_story = revised_story if revised_score >= draft_score else draft_story
    return StoryResult(
        final_story=final_story,
        draft_story=draft_story,
        revised_story=revised_story,
        draft_judgment=draft_judgment,
        revised_judgment=revised_judgment,
        used_revision=True,
    )

"""Prompt templates for the bedtime story pipeline."""

SYSTEM_AGE_POLICY = (
    "You create bedtime stories for children ages 5 to 10. "
    "Keep content gentle, positive, and age-appropriate. "
    "Avoid scary, violent, or mature themes."
)


def parser_prompt(user_request: str) -> str:
    return f"""
You are a request parser for a bedtime story system.
Extract structured fields from the user's request.

Return plain JSON with keys:
- age_band: one of [\"5-7\", \"8-10\", \"unknown\"]
- characters: list of strings
- setting: short string
- theme: short string
- constraints: list of short strings

If unknown, use sensible defaults and do not fail.

User request:
{user_request}
""".strip()


def planner_prompt(parsed_request_json: str) -> str:
    return f"""
{SYSTEM_AGE_POLICY}

You are a story planner.
Given the parsed request JSON, produce a concise story outline.

Return plain JSON with keys:
- title
- beginning
- middle
- ending
- moral
- vocabulary_level: one of [\"simple\", \"moderate\"]
- length_target_words: integer between 220 and 420

Parsed request JSON:
{parsed_request_json}
""".strip()


def storyteller_prompt(plan_json: str) -> str:
    return f"""
{SYSTEM_AGE_POLICY}

Write one complete bedtime story from this plan JSON.
Requirements:
- Follow beginning, middle, ending arc
- Keep language clear for the indicated age range
- End with a calm bedtime-friendly closing
- 220 to 420 words
- Explicitly include all named characters, settings, relationships, and requested story elements from the original user request
- Include at least 2 vivid but gentle scene details and 1 small emotional challenge the characters overcome together
- Avoid summarizing important relationship moments in a single sentence

Plan JSON:
{plan_json}
""".strip()


def judge_prompt(user_request: str, story_text: str) -> str:
    return f"""
You are a strict but fair judge for children's bedtime stories.
Score the story from 1-10 on each category:
- age_appropriateness
- bedtime_tone
- coherence
- creativity
- prompt_alignment

For prompt_alignment scoring:
- Penalize if any named setting, character, relationship, or requested event from the user request is missing
- Penalize if these required elements are only vague or implied instead of clearly present in the story
- Do not reward stories that become overly brief, generic, or emotionally flat in exchange for safety or simplicity

Return plain JSON with keys:
- scores: object with numeric fields above
- overall_score: number
- issues: list of short strings
- revision_instructions: list of concrete, actionable edits

User request:
{user_request}

Story:
{story_text}
""".strip()


def reviser_prompt(story_text: str, judge_json: str) -> str:
    return f"""
{SYSTEM_AGE_POLICY}

Revise the story using the judge feedback.
Keep what works, fix listed issues, and preserve bedtime warmth.
Return only the revised story text.

Original story:
{story_text}

Judge JSON:
{judge_json}
""".strip()

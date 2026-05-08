# Bedtime Story Pipeline

## Overview
I built a bedtime story pipeline for ages 5-10 using `gpt-3.5-turbo` (model unchanged).  
The flow is: parse request -> plan story -> generate draft -> judge quality -> run one revision pass if needed.

I kept the scope intentionally tight so the system is reliable and easy to reason about in a 2-3 hour take-home.

## Files
- `main.py`: CLI entrypoint and orchestration
- `prompts.py`: prompt templates for parser/planner/storyteller/judge/reviser
- `pipeline.py`: pipeline logic, validation, scoring normalization, revision routing
- `tests/test_pipeline.py`: focused tests for validation and scoring behavior

## How To Run
1. Set API key: `export OPENAI_API_KEY="your_key_here"`
2. Install dependencies: `pip install -r requirements.txt`
3. Run: `python3 main.py`

## System Design
- `Parser`: extracts request fields (age band, characters, setting, theme, constraints)
- `Planner`: builds a structured outline (title, beginning/middle/ending, moral, length target)
- `Storyteller`: writes the full story with age and bedtime constraints
- `Judge`: scores age fit, bedtime tone, coherence, creativity, and prompt alignment
- `Reviser`: applies judge feedback once when score is below threshold

## Reliability Choices
- Pydantic schemas validate LLM JSON outputs before orchestration.
- Each structured step retries once with a strict “return only valid JSON” correction prompt.
- If retry still fails, constrained fallback defaults are used.
- Judge scores are normalized to `1.0-10.0`, rounded to 1 decimal, and checked for category/overall consistency.
- Lightweight telemetry logs make stage behavior visible during execution.

## Block Diagram

```mermaid
flowchart TD
  U[User Request] --> P[Request Parser]
  P --> SP[Story Planner Prompt]
  SP --> S[Storyteller Prompt]
  S --> D[Draft Story]
  D --> J[LLM Judge Prompt]
  J -->|Score >= Threshold| O[Output Story]
  J -->|Score &lt; Threshold| R[Reviser Prompt]
  R --> J
  O --> F["User Feedback (next iteration)"]
```

Diagram file: `diagrams/system_flow.svg`

## Testing
Run tests with:
- `PYTHONPATH=. pytest -q`

## Sample Run
```text
What kind of bedtime story do you want to hear? A bedtime story about Maya and her shy dragon learning to make friends at moonlight camp.

[planner] generated outline
[judge] draft score: 8.8

--- Final Story ---

Once upon a time, in a forest filled with twinkling stars, Maya, a kind-hearted girl, was camping under the moonlight. As she roamed around, she stumbled upon a shy dragon peeking out from behind a bush. The dragon, usually feared by others, seemed scared and lonely.

Approaching the dragon with a warm smile, Maya offered it some food. Sitting down beside the dragon, she spoke gently, "Don't be afraid, I'm here to be your friend." The dragon, surprised by Maya's kindness, slowly opened up. It shared stories of its past and why it was so shy. Maya listened attentively, showing understanding and compassion.

As the night went on, Maya and the dragon became good friends. They laughed together, played games, and shared their dreams under the twinkling stars. The dragon's shyness faded away, replaced by a newfound confidence. Maya and the dragon promised to meet again under the moonlight, knowing they had found a special bond.

In the end, Maya learned that true friendship can blossom when we show kindness, understanding, and acceptance towards others, even if they seem different or shy. And as the night grew darker, she whispered to the dragon, "Goodnight, my dear friend. I'll see you soon."

The forest was filled with a peaceful silence as Maya drifted off to sleep, knowing that she had made a new friend in the shy dragon. And under the watchful gaze of the twinkling stars, the dragon curled up beside Maya, feeling grateful for the kindness that had brought them together. Goodnight, sweet dreams.

Draft overall score: 8.8
```

## If I Had 2 More Hours
- Add a user feedback turn (for edits like shorter/funnier/less scary) without restarting the full pipeline.
- Add stronger safety handling for edge-case prompts.
- Add 2-3 simple story modes with tailored planning prompts.

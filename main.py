import os

from openai import OpenAI

from pipeline import run_pipeline

"""
If I had 2 more hours, I would add an interactive feedback turn so the user can request edits
(for example: shorter, funnier, or less scary) without restarting the whole pipeline.
I would also add stronger edge-case safety handling and a few simple story modes with
tailored planning prompts.
"""



def call_model(prompt: str, max_tokens: int = 1200, temperature: float = 0.3) -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set.")

    client = OpenAI(api_key=api_key)
    resp = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return resp.choices[0].message.content or ""



def main() -> None:
    user_input = input("What kind of bedtime story do you want to hear? ").strip()
    if not user_input:
        print("Please provide a short story request.")
        return

    result = run_pipeline(user_input, call_model)

    print("\n--- Final Story ---\n")
    print(result.final_story)

    draft_score = result.draft_judgment.get("overall_score", "N/A")
    print(f"\nDraft overall score: {draft_score}")
    if result.used_revision and result.revised_judgment is not None:
        revised_score = result.revised_judgment.get("overall_score", "N/A")
        print(f"Revised overall score: {revised_score}")


if __name__ == "__main__":
    main()

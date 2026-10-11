"""Planned hosted Gemini explanation generation, independent of ranking.

Input: existing ranked results and retrieved evidence. Output: supported statements
with validated citations or explicit abstention. Requires backend-only credentials,
versioned prompts, grounding checks and optional llm extra. Cannot assign scores.
"""

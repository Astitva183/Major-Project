"""Future versioned, grounded Gemini explanation prompts.

Inputs: scored careers, evidence IDs/excerpts and explicit unknown information.
Outputs: constrained explanation instructions with source attribution requirements.
Prerequisites: retrieval, provenance validation, prompt evaluation and backend keys.
Prompts must never generate ranking scores or invent evidence.
"""

from google import genai
from google.genai.types import GenerateContentConfig
from domain.post import Post
from pydantic import BaseModel, Field

from env import GEMINI_API_KEY, GEMINI_MODEL


class OSINTTriage(BaseModel):
    relevance_pass: bool = Field(..., description="True if the post explicitly details the critical event within the target domain.")
    source_pass: bool = Field(..., description="True if the author is a primary source, verified eyewitness, or established tier-one journalistic entity.")
    immediacy_pass: bool = Field(..., description="True if the post describes a current or breaking event.")
    objectivity_pass: bool = Field(..., description="True if the text is wholly devoid of punditry, historical reflection, hyperbole, and market speculation.")
    notify: bool = Field(..., description="True if all heuristic passes are true, indicating a valid signal to forward.")


class GeminiAnalyst:
    def __init__(self):
        self.client = genai.Client(api_key=GEMINI_API_KEY)
        self.model = GEMINI_MODEL

    async def should_notify_about_post(self, post: Post) -> bool:

        target_domain = "Strait of Hormuz, Iran"
        critical_event = "Ceasefire breakdown or military escalation"

        prompt = f"""
# OSINT Triage Directive

## Intelligence Requirement

- Target Domain: {target_domain}
- Critical Event: {critical_event}

## Input Data

- Post url: {post.url}
- Author/Handle: {post.author_id}
- Text: {post.content}

## Triage Heuristics

To be classified as a SIGNAL, the data must satisfy ALL the following criteria:

1. Relevance: Explicitly details the Critical Event occurring within the Target Domain.
2. Source Probative Value: The author must be a primary source (e.g., official state apparatus), verified eyewitness, or established tier-one journalistic entity.
3. Immediacy: Describes a current or breaking event. 
4. Objectivity: Wholly devoid of punditry, historical reflection, hyperbole, and market speculation.

## JSON Output Schema

Evaluate the input against the heuristics. You must return strictly valid JSON with no markdown formatting. Do not output any conversational text.

{{
  "relevance_pass": true,
  "source_pass": true,
  "immediacy_pass": true,
  "objectivity_pass": true,
  "notify": true
}}
"""

        try:
            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=prompt,
                config=GenerateContentConfig(
                    response_mime_type="application/json",
                    response_json_schema=OSINTTriage.model_json_schema(),
                )
            )
            if response.text is None: return False
            return OSINTTriage.model_validate_json(response.text).notify
        except Exception as e:
            print(f"Gemini Error: {e}")
            return False
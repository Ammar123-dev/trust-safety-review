"""
LLMProvider interface with two implementations:

- FixtureProvider (DEFAULT): returns deterministic, pre-baked structured output
  keyed by campaign_id and agent_name. The system runs fully on this with zero
  API cost or network dependency — a standard AI-prototyping pattern that lets
  the system be demoed, tested, and evaluated without crossing the API boundary.

- OpenAIProvider (OPTIONAL): activated when OPENAI_API_KEY is set. Identical
  interface; makes real GPT-4o-mini calls with JSON structured output.

The provider seam is the production design point: it shows exactly where real
LLM calls would be injected in production without paying for them in the demo.
"""
from __future__ import annotations

import json
import os
from typing import TypeVar

from pydantic import BaseModel

from fixtures import FIXTURE_ANALYSES

T = TypeVar("T", bound=BaseModel)


class FixtureProvider:
    """
    Deterministic fixture provider — returns pre-baked responses that match
    the exact Pydantic schema a real model would return, keyed by campaign_id.
    """

    mocked: bool = True

    def __init__(self, campaign_id: str) -> None:
        self._fixture = FIXTURE_ANALYSES.get(campaign_id)
        if self._fixture is None:
            raise ValueError(
                f"No fixture data for campaign '{campaign_id}'. "
                "Add an entry to fixtures.py or set OPENAI_API_KEY to use the live provider."
            )

    def complete(
        self,
        agent_name: str,
        system_prompt: str,
        user_message: str,
        response_model: type[T],
    ) -> T:
        if agent_name == "coordinator":
            # Coordinator gets the top-level merged recommendation from the fixture.
            data = {
                "risk_score": self._fixture["risk_score"],
                "risk_factors": self._fixture["risk_factors"],
                "recommended_action": self._fixture["recommended_action"],
                "confidence": self._fixture["confidence"],
                "summary": self._fixture["summary"],
                "policy_flags": self._fixture["policy_flags"],
                "duplicate_signals": self._fixture["duplicate_signals"],
                "fraud_signals": self._fixture["fraud_signals"],
            }
        else:
            data = self._fixture.get("agent_outputs", {}).get(agent_name, {})

        return response_model.model_validate(data)


class OpenAIProvider:
    """
    Live OpenAI provider. Activated when OPENAI_API_KEY is set.
    Uses gpt-4o-mini with JSON structured output mode.
    """

    mocked: bool = False

    def __init__(self) -> None:
        import openai  # lazy import — only required when live provider is used

        self._client = openai.OpenAI()

    def complete(
        self,
        agent_name: str,
        system_prompt: str,
        user_message: str,
        response_model: type[T],
    ) -> T:
        response = self._client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            response_format={"type": "json_object"},
            temperature=0.1,  # low temperature for consistent structured output
        )
        data = json.loads(response.choices[0].message.content)
        return response_model.model_validate(data)


def get_provider(campaign_id: str) -> FixtureProvider | OpenAIProvider:
    """Factory: returns the live provider if OPENAI_API_KEY is set, otherwise fixture."""
    if os.environ.get("OPENAI_API_KEY"):
        return OpenAIProvider()
    return FixtureProvider(campaign_id)

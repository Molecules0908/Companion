from dataclasses import dataclass


@dataclass
class LLMResponse:
    """
    Unified LLM response model.
    """

    content: str
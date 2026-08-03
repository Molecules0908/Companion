from enum import StrEnum


class MemoryType(StrEnum):
    """Stable categories for Companion memories."""

    PREFERENCE = "preference"
    FACT = "fact"
    EXPERIENCE = "experience"
    RELATIONSHIP = "relationship"
    INSTRUCTION = "instruction"
    IDENTITY = "identity"
    GOAL = "goal"
    HABIT = "habit"

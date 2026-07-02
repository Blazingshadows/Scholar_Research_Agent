from enum import Enum


class ClaimType(str, Enum):
    PERFORMANCE = "performance"
    NOVELTY = "novelty"
    GENERALIZATION = "generalization"
    PRACTICAL_IMPACT = "practical_impact"


class SupportStrength(str, Enum):
    STRONG = "Strong"
    MEDIUM = "Medium"
    WEAK = "Weak"


class LimitationType(str, Enum):
    EXPLICIT = "explicit"
    POTENTIAL = "potential"

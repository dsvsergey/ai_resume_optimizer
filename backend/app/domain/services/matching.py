"""Pure domain logic for skill matching — no framework dependencies."""


def simple_keyword_match(
    candidate_skills: list[str],
    required_skills: list[str],
) -> int:
    """
    Case-insensitive keyword match for FREE plan.
    Returns 0–100 percentage of required skills found in candidate's skills.
    """
    if not required_skills:
        return 0
    candidate_lower = {s.lower() for s in candidate_skills}
    matched = sum(
        1
        for s in required_skills
        if any(s.lower() in cs or cs in s.lower() for cs in candidate_lower)
    )
    return int(matched / len(required_skills) * 100)


def find_missing_skills(
    candidate_skills: list[str],
    required_skills: list[str],
) -> list[str]:
    """Return skills from required_skills absent in candidate_skills."""
    candidate_lower = {s.lower() for s in candidate_skills}
    return [
        s
        for s in required_skills
        if s.lower() not in candidate_lower
    ]

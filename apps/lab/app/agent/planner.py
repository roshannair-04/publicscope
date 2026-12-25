import re

from app.schemas import ResearchPlan


class ResearchPlanner:
    """Creates a bounded first-pass search plan without requiring an LLM."""

    def create_plan(self, question: str) -> ResearchPlan:
        normalized = re.sub(r"\s+", " ", question).strip()
        queries = [normalized]

        lower_question = normalized.lower()
        if "current" in lower_question or "latest" in lower_question:
            queries.append(f"{normalized} recent developments")
        elif "how" in lower_question or "why" in lower_question:
            queries.append(f"{normalized} analysis evidence")

        return ResearchPlan(
            question=normalized,
            search_queries=list(dict.fromkeys(queries))[:3],
        )

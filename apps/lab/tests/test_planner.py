from app.agent.planner import ResearchPlanner


def test_planner_creates_bounded_queries() -> None:
    plan = ResearchPlanner().create_plan(
        "How is Nvidia's AI chip dominance being challenged?"
    )

    assert plan.question.startswith("How is Nvidia")
    assert 1 <= len(plan.search_queries) <= 3
    assert "analysis evidence" in plan.search_queries[1]


def test_planner_normalizes_whitespace() -> None:
    plan = ResearchPlanner().create_plan("Latest   developments in AI regulation")

    assert plan.question == "Latest developments in AI regulation"
    assert len(plan.search_queries) == 2

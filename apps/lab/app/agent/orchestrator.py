from app.agent.evaluator import EvidenceEvaluator
from app.agent.planner import ResearchPlanner
from app.agent.profiling import measure
from app.agent.progress import emit
from app.schemas import AgentResearchResponse, ResearchRound, Source
from app.services.articles import ArticleService
from app.services.search import WebSearchService


class NoSourcesError(Exception):
    """The initial retrieval returned no sources."""


class ResearchAgent:
    MAX_ROUNDS = 3
    MAX_SOURCES = 20

    def __init__(
        self, search: WebSearchService, evaluator: EvidenceEvaluator,
        articles: ArticleService | None = None, *, max_rounds: int | None = None,
        max_sources: int | None = None,
    ) -> None:
        self.search = search
        self.evaluator = evaluator
        self.articles = articles or ArticleService()
        self.max_rounds = max_rounds if max_rounds is not None else self.MAX_ROUNDS
        self.max_sources = max_sources if max_sources is not None else self.MAX_SOURCES

    @staticmethod
    def _query_key(query: str) -> str:
        return " ".join(query.casefold().split()).rstrip("?.!")

    async def run(self, question: str) -> AgentResearchResponse:
        emit("planning", "Planning search queries")
        with measure("planning"):
            queries = ResearchPlanner().create_plan(question).search_queries
        previous_queries: list[str] = []
        sources: dict[str, Source] = {}
        rounds: list[ResearchRound] = []
        status = "round_limit"
        revision_used = False

        for round_number in range(1, self.max_rounds + 1):
            previous_queries.extend(queries)
            before = len(sources)
            emit("search", f"Round {round_number}: searching public sources", round=round_number, queries=queries)
            with measure("search"):
                found = await self.search.search_many(queries)
            for source in found:
                if len(sources) >= self.max_sources:
                    break
                sources.setdefault(str(source.url), source)
            current = list(sources.values())
            new_sources = len(sources) - before
            step = ResearchRound(
                round_number=round_number,
                search_queries=queries,
                new_sources=new_sources,
                total_sources=len(sources),
            )
            rounds.append(step)
            emit("sources", f"Found {new_sources} new sources ({len(current)} total)", round=round_number, sources=len(current))
            if not current:
                raise NoSourcesError()
            if not new_sources:
                status = "no_new_sources"
                break

            emit("articles", "Reading available articles", round=round_number)
            with measure("article_retrieval"):
                current = await self.articles.enrich(current, question)
            sources = {str(source.url): source for source in current}
            step.extracted_articles = sum(s.content_status == "extracted" for s in current)
            emit("articles", f"{step.extracted_articles} articles read so far", round=round_number, articles=step.extracted_articles)
            with measure("evaluation_including_claims"):
                assessment = await self.evaluator.evaluate(question, current, previous_queries)
            step.assessment = assessment
            emit("assessment", "Evidence judged sufficient" if assessment.sufficient else "Evidence remains incomplete", round=round_number)
            if assessment.sufficient:
                status = "sufficient"
                break
            if round_number == self.max_rounds:
                break
            follow_up = assessment.follow_up_query.strip()
            seen = {self._query_key(query) for query in previous_queries}
            if not follow_up or self._query_key(follow_up) in seen:
                if not revision_used:
                    revision_used = True
                    emit("revision", "Revising the follow-up search", round=round_number)
                    with measure("query_revision"):
                        follow_up = await self.evaluator.reformulate(
                            question, assessment.gaps, previous_queries
                        )
                    step.revised_query = follow_up or None
                if not follow_up or self._query_key(follow_up) in seen:
                    status = "no_novel_query"
                    break
            queries = [follow_up]

        return AgentResearchResponse(
            query=question, status=status, rounds=rounds, sources=list(sources.values())
        )

"""AgentOrchestrator — runs agents sequentially with fault tolerance."""

from __future__ import annotations

import logging

from app.agents.analyzer import AnalyzerAgent
from app.agents.base import AgentContext, BaseAgent
from app.agents.reviewer import ReviewerAgent
from app.agents.writer import WriterAgent

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """
    Runs the analyzer → writer → reviewer pipeline.
    The analyzer is mandatory; writer and reviewer are best-effort.
    """

    def __init__(self) -> None:
        self.agents: list[BaseAgent] = [
            AnalyzerAgent(),
            WriterAgent(),
            ReviewerAgent(),
        ]

    async def run(self, ctx: AgentContext) -> AgentContext:
        for agent in self.agents:
            try:
                ctx = await agent.run(ctx)
            except Exception as exc:
                logger.error("Agent %s failed: %s", agent.name, exc, exc_info=True)
                if agent.name == "analyzer":
                    # Analyzer is required — propagate failure
                    raise
                # Writer and reviewer are best-effort — continue
        return ctx

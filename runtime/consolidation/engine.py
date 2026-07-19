"""
runtime/consolidation/engine.py
ConsolidationEngine — orchestrates the full consolidation pipeline.

Pipeline:
1. Analyze historical episodes → PatternCandidates
2. Extract common patterns → PatternCandidates with metrics
3. Formalize into WorkflowTemplates → stored in LTM
4. Update existing templates with new data
5. Prune low-performing templates
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional, Set

from runtime.consolidation.analyzer import EpisodeAnalyzer, PatternCandidate
from runtime.consolidation.extractor import PatternExtractor
from runtime.consolidation.formalizer import TemplateFormalizer
from runtime.consolidation.result import ConsolidationResult
from runtime.memory.episodic import EpisodicMemory
from runtime.memory.graph import KnowledgeGraph
from runtime.memory.manager import MemoryManager
from runtime.memory.semantic import SemanticIndex
from runtime.memory.templates import WorkflowTemplate


class ConsolidationEngine:
    """
    Orchestrates the full consolidation pipeline (System 7 extension).

    Pipeline:
    1. Analyze historical episodes → PatternCandidates
    2. Extract common patterns → PatternCandidates with metrics
    3. Formalize into WorkflowTemplates → stored in LTM
    4. Update existing templates with new data
    5. Prune low-performing templates
    """

    def __init__(
        self,
        episodic_memory: EpisodicMemory,
        semantic_index: SemanticIndex,
        knowledge_graph: KnowledgeGraph,
        memory_manager: MemoryManager,
        min_episodes: int = 3,
        min_success_rate: float = 0.7,
    ) -> None:
        self._analyzer = EpisodeAnalyzer(
            episodic_memory, semantic_index,
            min_episodes=min_episodes,
            min_success_rate=min_success_rate,
        )
        self._extractor = PatternExtractor()
        self._formalizer = TemplateFormalizer(
            semantic_index,
            min_success_rate=min_success_rate,
        )
        self._graph = knowledge_graph
        self._memory = memory_manager

    def analyze(
        self,
        since: Optional[datetime] = None,
        tags: Optional[Set[str]] = None,
    ) -> List[PatternCandidate]:
        """Run episode analysis and return pattern candidates."""
        return self._analyzer.analyze(since=since, tags=tags)

    async def consolidate(
        self,
        since: Optional[datetime] = None,
        tags: Optional[Set[str]] = None,
    ) -> ConsolidationResult:
        """Run the full consolidation pipeline."""
        candidates = self._analyzer.analyze(since=since, tags=tags)

        patterns: List[PatternCandidate] = []
        for candidate in candidates:
            cluster_episodes = [
                self._analyzer._episodic.get_episode(eid)
                for eid in candidate.cluster_episodes
            ]
            cluster = [ep for ep in cluster_episodes if ep is not None]
            pattern = self._extractor.extract(cluster)
            if pattern:
                patterns.append(pattern)

        new_templates: List[WorkflowTemplate] = []
        updated_templates: List[WorkflowTemplate] = []

        for pattern in patterns:
            existing = await self._find_matching_template(pattern.task_pattern)
            if existing:
                updated = self._formalizer.update(existing, pattern)
                self._memory.ltm_store_template(updated)
                updated_templates.append(updated)
            else:
                template = self._formalizer.formalize(pattern)
                if template:
                    self._memory.ltm_store_template(template)
                    new_templates.append(template)

        for template in new_templates + updated_templates:
            self._register_in_graph(template)

        pruned = self._memory.ltm_prune_templates()

        return ConsolidationResult(
            candidates_analyzed=len(candidates),
            patterns_extracted=len(patterns),
            templates_created=len(new_templates),
            templates_updated=len(updated_templates),
            templates_pruned=len(pruned),
            new_template_ids=[t.template_id for t in new_templates],
            updated_template_ids=[t.template_id for t in updated_templates],
            pruned_template_ids=pruned,
        )

    async def _find_matching_template(
        self, task_pattern: str
    ) -> Optional[WorkflowTemplate]:
        """Find an existing template matching the task pattern."""
        templates = await self._memory.ltm_find_templates(
            task_pattern=task_pattern, top_k=1
        )
        if templates:
            return templates[0]
        return None

    def _register_in_graph(self, template: WorkflowTemplate) -> None:
        """Register template relationships in the knowledge graph."""
        from runtime.memory.graph import Entity, Relation, RelationType
        import uuid

        entity = Entity(
            entity_id=f"template-{template.template_id}",
            name=template.name,
            entity_type="workflow_template",
            attributes={
                "success_rate": template.success_rate,
                "usage_count": template.usage_count,
                "avg_duration_ms": template.avg_duration_ms,
            },
        )
        self._graph.add_entity(entity)

        for episode_id in template.source_episodes:
            ep_entity = self._graph.get_entity(f"episode-{episode_id}")
            if ep_entity:
                relation = Relation(
                    relation_id=f"rel-{uuid.uuid4().hex[:12]}",
                    source_id=entity.entity_id,
                    target_id=ep_entity.entity_id,
                    relation_type=RelationType.RELATED_TO,
                    confidence=template.success_rate,
                )
                self._graph.add_relation(relation)

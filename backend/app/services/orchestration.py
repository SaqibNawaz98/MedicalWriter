"""
Orchestration Service - Multi-Agent Coordination

Orchestrates multi-agent document generation with:
- Section mapping
- Confidence scoring
- Content lineage tracking
- Citation extraction
- Real-time progress events
"""

import logging
import json
from typing import Dict, List, Optional, Any, AsyncGenerator
from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4

from app.services.knowledge_base import get_knowledge_service
from app.services.compliance_verifier import get_compliance_verifier

logger = logging.getLogger(__name__)


@dataclass
class ExecutionResult:
    """Result of orchestration execution"""
    execution_id: str
    success: bool
    sections: Dict[str, Any]
    total_time_ms: int
    confidence_scores: Dict[str, float]
    lineage: Dict[str, List[str]]
    error: Optional[str] = None


class OrchestrationService:
    """
    Orchestrates multi-step agent execution for document generation.

    Key responsibilities:
    1. Prepare KB context for each section
    2. Call agent LLM with enriched prompts
    3. Parse and validate agent output
    4. Map output to document sections
    5. Calculate confidence scores
    6. Track content lineage
    7. Emit progress events
    """

    def __init__(self):
        self.knowledge_service = get_knowledge_service()

    async def orchestrate_content_generation(
        self,
        execution_id: str,
        plan: Dict[str, Any],
        document_id: Optional[str] = None,
        project_id: Optional[str] = None,
        context: Optional[Dict] = None
    ) -> ExecutionResult:
        """
        Execute multi-step agent orchestration for content generation.

        Plan structure:
        {
            "sections": [
                {
                    "name": "Executive Summary",
                    "prompt": "Generate a summary of...",
                    "agent_id": "agent-1",
                    "max_tokens": 500,
                    "temperature": 0.7
                },
                ...
            ]
        }

        Process for each section:
        1. Prepare context (KB search + task history)
        2. Call agent LLM with prompt
        3. Stream tokens (live progress)
        4. Parse LLM output (structure, confidence)
        5. Extract citations and sources
        6. Map to document section
        7. Calculate confidence score
        8. Track content lineage
        9. Store artifact

        Args:
            execution_id: Unique execution identifier
            plan: Orchestration plan with sections
            document_id: Associated document
            project_id: Associated project
            context: Additional context (previous sections, metadata, etc.)

        Returns:
            ExecutionResult with all sections, confidence, lineage
        """
        import time
        start_time = time.time()

        try:
            logger.info(f"Starting orchestration {execution_id}")
            await self._emit_event(execution_id, "orchestration_started", {
                "execution_id": execution_id,
                "sections": len(plan.get("sections", [])),
                "timestamp": datetime.utcnow().isoformat()
            })

            sections = plan.get("sections", [])
            results = {}
            confidence_scores = {}
            lineage = {}

            for step_num, section_plan in enumerate(sections, 1):
                section_name = section_plan.get("name")
                logger.info(f"Processing section {step_num}/{len(sections)}: {section_name}")

                # Step 1: Emit step started
                await self._emit_event(execution_id, "step_started", {
                    "step_number": step_num,
                    "step_name": section_name,
                    "timestamp": datetime.utcnow().isoformat()
                })

                # Step 2: Prepare KB context
                kb_context = await self._prepare_kb_context(
                    query=section_plan.get("prompt", ""),
                    project_id=project_id,
                    section_name=section_name
                )

                logger.info(f"KB context prepared: {len(kb_context.get('sources', []))} sources")

                # Step 3: Build enriched prompt
                enriched_prompt = self._build_enriched_prompt(
                    base_prompt=section_plan.get("prompt", ""),
                    kb_context=kb_context,
                    section_name=section_name
                )

                # Step 4: Call agent (mock for demo)
                agent_output = await self._call_agent(
                    execution_id=execution_id,
                    section_name=section_name,
                    prompt=enriched_prompt,
                    agent_id=section_plan.get("agent_id"),
                    max_tokens=section_plan.get("max_tokens", 2000),
                    temperature=section_plan.get("temperature", 0.7)
                )

                # Step 5: Extract content and metadata
                generated_content = agent_output.get("content", "")
                citations = self._extract_citations(generated_content)

                # Step 6: Calculate confidence
                confidence = self._calculate_confidence(
                    generated_content=generated_content,
                    kb_coverage=kb_context.get("sources", []),
                    citations=citations
                )

                confidence_scores[section_name] = confidence

                # Step 7: Track lineage
                source_ids = [s.get("id") for s in kb_context.get("sources", [])]
                lineage[section_name] = source_ids

                # Step 8: Store results
                results[section_name] = {
                    "content": generated_content,
                    "citations": citations,
                    "confidence": confidence,
                    "sources": [s.get("id") for s in kb_context.get("sources", [])]
                }

                # Step 9: Emit step completed
                await self._emit_event(execution_id, "step_completed", {
                    "step_number": step_num,
                    "step_name": section_name,
                    "confidence": confidence,
                    "content_length": len(generated_content),
                    "timestamp": datetime.utcnow().isoformat()
                })

                # Step 10: Emit artifact stored
                await self._emit_event(execution_id, "artifact_stored", {
                    "artifact_id": str(uuid4()),
                    "artifact_type": "section",
                    "section_name": section_name,
                    "confidence": confidence,
                    "timestamp": datetime.utcnow().isoformat()
                })

            total_time = int((time.time() - start_time) * 1000)

            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # COMPLIANCE VERIFICATION (Two-Pass System)
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

            # Run compliance verification on generated content
            await self._emit_event(execution_id, "compliance_verification_started", {
                "execution_id": execution_id,
                "timestamp": datetime.utcnow().isoformat()
            })

            verifier = get_compliance_verifier()
            full_content = "\n\n".join([results[s].get("content", "") for s in results])
            document_metadata = plan.get("metadata", {})
            document_type = plan.get("document_type", "Clinical Study Report")
            regulatory_standard = plan.get("regulatory_standard", "ICH E3")

            verification_result = await verifier.run_verification_workflow(
                document_id=str(document_id or execution_id),
                generated_content=full_content,
                document_metadata=document_metadata,
                document_type=document_type,
                regulatory_standard=regulatory_standard,
            )

            # Emit verification completed
            await self._emit_event(execution_id, "compliance_verification_completed", {
                "execution_id": execution_id,
                "final_compliance_score": verification_result.final_compliance_score,
                "improvement_percentage": verification_result.improvement_percentage,
                "total_corrections": verification_result.total_corrections,
                "verification_status": verification_result.verification_status,
                "timestamp": datetime.utcnow().isoformat()
            })

            # Emit orchestration completed
            await self._emit_event(execution_id, "orchestration_completed", {
                "execution_id": execution_id,
                "sections_generated": len(results),
                "total_time_ms": total_time,
                "average_confidence": sum(confidence_scores.values()) / len(confidence_scores) if confidence_scores else 0,
                "compliance_verification": verification_result.to_dict(),
                "timestamp": datetime.utcnow().isoformat()
            }, is_final=True)

            logger.info(
                f"Orchestration {execution_id} completed in {total_time}ms "
                f"with compliance score {verification_result.final_compliance_score:.1%}"
            )

            return ExecutionResult(
                execution_id=execution_id,
                success=True,
                sections=results,
                total_time_ms=total_time,
                confidence_scores=confidence_scores,
                lineage=lineage
            )

        except Exception as e:
            logger.error(f"Orchestration {execution_id} failed: {e}")
            await self._emit_event(execution_id, "orchestration_failed", {
                "execution_id": execution_id,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }, is_final=True)

            return ExecutionResult(
                execution_id=execution_id,
                success=False,
                sections={},
                total_time_ms=int((time.time() - start_time) * 1000),
                confidence_scores={},
                lineage={},
                error=str(e)
            )

    # =========================================================================
    # Internal Methods
    # =========================================================================

    async def _prepare_kb_context(
        self,
        query: str,
        project_id: Optional[str],
        section_name: str
    ) -> Dict[str, Any]:
        """
        Prepare knowledge base context for a section.

        Process:
        1. Semantic search for relevant documents
        2. Filter by metadata (regulation, document type, etc.)
        3. Sort by relevance
        4. Format excerpts for prompt
        """
        logger.info(f"Preparing KB context for section: {section_name}")

        if not project_id:
            return {"sources": [], "raw_context": ""}

        try:
            # Search knowledge base
            results = await self.knowledge_service.search(
                query=query,
                project_id=project_id,
                top_k=5
            )

            sources = [r.to_dict() for r in results]
            raw_context = self._format_kb_context(results)

            return {
                "sources": sources,
                "raw_context": raw_context,
                "query": query
            }

        except Exception as e:
            logger.error(f"Error preparing KB context: {e}")
            return {"sources": [], "raw_context": ""}

    def _build_enriched_prompt(
        self,
        base_prompt: str,
        kb_context: Dict[str, Any],
        section_name: str
    ) -> str:
        """
        Build an enriched prompt with KB context.

        Format:
        ```
        [SECTION: {section_name}]

        {base_prompt}

        [KNOWLEDGE BASE CONTEXT]
        {formatted_kb_results}

        [INSTRUCTIONS]
        - Use the KB context to inform your response
        - Cite sources when referencing KB documents
        - If KB doesn't cover the topic, indicate uncertainty
        ```
        """
        raw_context = kb_context.get("raw_context", "")

        enriched = f"""[SECTION: {section_name}]

{base_prompt}

[KNOWLEDGE BASE CONTEXT]
{raw_context}

[INSTRUCTIONS]
- Use the KB context to inform your response
- Reference specific KB sources when appropriate
- If KB doesn't fully cover the topic, indicate any gaps
- Focus on accuracy and compliance"""

        return enriched

    def _format_kb_context(self, results: List) -> str:
        """Format search results for inclusion in prompt"""
        if not results:
            return "No relevant KB documents found."

        formatted = "The following documents from the knowledge base are relevant:\n\n"

        for i, result in enumerate(results, 1):
            formatted += f"[Source {i}] {result.document_name}\n"
            formatted += f"Relevance: {result.relevance_score:.2%}\n"
            formatted += f"Excerpt: {result.excerpt[:200]}...\n\n"

        return formatted

    async def _call_agent(
        self,
        execution_id: str,
        section_name: str,
        prompt: str,
        agent_id: Optional[str],
        max_tokens: int = 2000,
        temperature: float = 0.7
    ) -> Dict[str, Any]:
        """
        Call an agent LLM to generate content.

        In production, this would:
        1. Call LiteLLM with the prompt
        2. Stream tokens and emit progress events
        3. Parse structured output
        4. Validate response

        Args:
            execution_id: Orchestration execution ID
            section_name: Section being generated
            prompt: Full enriched prompt
            agent_id: Agent identifier (if using multi-agent routing)
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature

        Returns:
            Agent output with content and metadata
        """
        logger.info(f"Calling agent for section: {section_name}")

        # Emit step progress
        await self._emit_event(execution_id, "step_progress", {
            "step_name": section_name,
            "status": "generating",
            "tokens_generated": 0,
            "timestamp": datetime.utcnow().isoformat()
        })

        try:
            # Mock agent response for demo
            # In production, call actual LLM
            mock_content = f"""# {section_name}

This is a generated section about {section_name}. In a production system, this would contain:
- Content generated by an LLM agent
- KB-informed response using retrieved documents
- Proper citations and references
- Compliance with document template

The system would stream tokens here for real-time display."""

            # Simulate token streaming
            await self._emit_event(execution_id, "step_progress", {
                "step_name": section_name,
                "status": "streaming",
                "tokens_generated": len(mock_content.split()),
                "timestamp": datetime.utcnow().isoformat()
            })

            return {
                "content": mock_content,
                "model": "claude-opus",
                "tokens": len(mock_content.split()),
                "stop_reason": "end_turn"
            }

        except Exception as e:
            logger.error(f"Error calling agent: {e}")
            return {
                "content": f"Error generating content for {section_name}: {str(e)}",
                "error": str(e)
            }

    def _extract_citations(self, content: str) -> List[str]:
        """
        Extract citations from generated content.

        Looks for patterns like:
        - [1], [2], etc.
        - @source_id
        - (Source: document_name)
        """
        import re

        citations = []

        # Match [1], [2], etc.
        citation_refs = re.findall(r'\[(\d+)\]', content)
        citations.extend(citation_refs)

        # Match @source_id
        source_refs = re.findall(r'@([\w-]+)', content)
        citations.extend(source_refs)

        return list(set(citations))

    def _calculate_confidence(
        self,
        generated_content: str,
        kb_coverage: List[Dict[str, Any]],
        citations: List[str]
    ) -> float:
        """
        Calculate confidence score (0-1) for generated content.

        Factors:
        - KB coverage: % of content supported by KB (0-100%)
        - Citation density: % of content with citations
        - Content length: Longer well-supported content = higher confidence

        Returns: 0.0 (low) to 1.0 (high confidence)
        """
        if not generated_content:
            return 0.0

        # KB coverage factor: 0.3 weight
        kb_factor = min(len(kb_coverage) / 5, 1.0) * 0.3  # Max 5 sources

        # Citation factor: 0.4 weight
        citation_factor = min(len(citations) / 3, 1.0) * 0.4  # Max 3 citations

        # Length factor: 0.3 weight
        content_length = len(generated_content)
        length_factor = min(content_length / 1000, 1.0) * 0.3  # Max 1000 chars

        confidence = kb_factor + citation_factor + length_factor
        return round(min(confidence, 1.0), 2)

    async def _emit_event(
        self,
        execution_id: str,
        event_type: str,
        data: Dict[str, Any],
        is_final: bool = False
    ) -> None:
        """
        Emit orchestration event to Redis Stream.

        Events flow to SSE clients for real-time updates.

        Args:
            execution_id: Orchestration execution ID
            event_type: Event type (orchestration_started, step_completed, etc.)
            data: Event data payload
            is_final: Mark as final event (orchestration_completed/failed)
        """
        try:
            stream_key = f"orchestration:{execution_id}:events"
            event_id = str(uuid4())

            event_payload = {
                "event_id": event_id,
                "event_type": event_type,
                "data": data,
                "timestamp": datetime.utcnow().isoformat(),
                "metadata": {"is_final": is_final} if is_final else {}
            }

            # In production, this would push to Redis Stream
            # For demo, just log
            logger.info(f"Event: {event_type} - {data}")

        except Exception as e:
            logger.error(f"Error emitting event: {e}")


# Singleton instance
_orchestration_service: Optional[OrchestrationService] = None


def get_orchestration_service() -> OrchestrationService:
    """Get or create orchestration service singleton"""
    global _orchestration_service
    if _orchestration_service is None:
        _orchestration_service = OrchestrationService()
    return _orchestration_service

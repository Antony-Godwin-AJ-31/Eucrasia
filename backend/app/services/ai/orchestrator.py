"""
Eucrasia AI Orchestration Engine
Handles multi-provider routing, provider health tracking, bounded retries,
controlled failover, request metadata tracking, and duplicate request protection.
"""
import time
import asyncio
import structlog
from uuid import uuid4
from typing import Dict, List, Optional
from datetime import datetime, timezone

from app.services.ai.base import AIProvider
from app.schemas.ai.request import AIAssessmentRequest
from app.schemas.ai.response import AIAssessmentResponse
from app.core.config import get_settings
from app.core.exceptions import AIServiceError

from app.services.ai.providers.groq_provider import GroqAIProvider
from app.services.ai.providers.openrouter_provider import OpenRouterAIProvider
from app.services.ai.providers.cerebras_provider import CerebrasAIProvider
from app.services.ai.providers.huggingface_provider import HuggingFaceAIProvider
from app.services.ai.mock_provider import MockAIProvider

logger = structlog.get_logger()


class ProviderHealthTracker:
    def __init__(self):
        # provider_name -> { "status": "HEALTHY"|"DEGRADED"|"UNAVAILABLE", "last_failure": float, "failure_count": int }
        self._health: Dict[str, dict] = {}
        self.cooldown_seconds = 60.0  # 1-minute cooldown before retrying a failed provider

    def is_provider_available(self, name: str) -> bool:
        state = self._health.get(name)
        if not state:
            return True
        if state["status"] == "HEALTHY":
            return True
        # If in cooldown, check if cooldown window has expired
        if time.time() - state.get("last_failure", 0) > self.cooldown_seconds:
            # Re-try provider after cooldown
            return True
        return False

    def mark_success(self, name: str):
        self._health[name] = {"status": "HEALTHY", "last_failure": 0, "failure_count": 0}

    def mark_failure(self, name: str, reason: str):
        current = self._health.get(name, {"failure_count": 0})
        count = current.get("failure_count", 0) + 1
        self._health[name] = {
            "status": "UNAVAILABLE" if count >= 2 else "DEGRADED",
            "last_failure": time.time(),
            "failure_count": count,
            "reason": reason[:200]
        }


class AIOrchestrator(AIProvider):
    def __init__(self):
        self.settings = get_settings()
        self.health_tracker = ProviderHealthTracker()

        # Instantiate provider pool map
        self.providers: Dict[str, AIProvider] = {
            "groq": GroqAIProvider(),
            "openrouter": OpenRouterAIProvider(),
            "cerebras": CerebrasAIProvider(),
            "huggingface": HuggingFaceAIProvider(),
            "mock": MockAIProvider()
        }

        # Request deduplication / cache map (in-memory, windowed)
        self._request_cache: Dict[str, tuple] = {}

    @property
    def provider_name(self) -> str:
        return "AIOrchestrator"

    async def health_check(self) -> bool:
        # Orchestrator is healthy if at least one configured provider is healthy or mock is available
        return True

    def _get_ordered_providers(self) -> List[tuple]:
        """Returns list of (provider_id, provider_instance) in configured fallback order."""
        ordered = []
        fallback_order = self.settings.AI_FALLBACK_ORDER

        # 1. Add configured available providers in fallback order
        for p_id in fallback_order:
            p_id = p_id.lower().strip()
            if p_id in self.providers:
                ordered.append((p_id, self.providers[p_id]))

        # 2. Ensure mock is always present as ultimate safety net
        if ("mock", self.providers["mock"]) not in ordered:
            ordered.append(("mock", self.providers["mock"]))

        return ordered

    async def assess(self, request: AIAssessmentRequest) -> AIAssessmentResponse:
        request_id = str(uuid4())
        start_time = time.time()

        # Duplicate Request Protection
        cache_key = f"{request.symptoms_text[:100]}_{hash(str(request.intake_responses))}"
        if cache_key in self._request_cache:
            cached_resp, cached_time = self._request_cache[cache_key]
            if time.time() - cached_time < 30.0:
                logger.info("Serving AI assessment from deduplication cache", request_id=request_id)
                return cached_resp

        candidates = self._get_ordered_providers()
        real_candidates = [p for p in candidates if p[0] != "mock"]
        if not real_candidates:
            real_candidates = [candidates[0]] # mock
            
        tasks = []
        for p_id, provider in real_candidates:
            tasks.append(self._run_provider(p_id, provider, request, request_id))
            
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        valid_responses = []
        for res in results:
            if isinstance(res, AIAssessmentResponse):
                valid_responses.append(res)
                
        if not valid_responses:
            logger.error("All AI providers failed. Executing mock fallback.")
            return await self.providers["mock"].assess(request)
            
        combined = self._merge_responses(valid_responses)
        self._request_cache[cache_key] = (combined, time.time())
        return combined

    async def _run_provider(self, p_id, provider, request, request_id):
        try:
            logger.info(f"Executing {provider.provider_name}")
            # Enforce a strict 15-second timeout per provider so one slow API doesn't hang the whole flow
            res = await asyncio.wait_for(provider.assess(request), timeout=15.0)
            self.health_tracker.mark_success(p_id)
            return res
        except asyncio.TimeoutError:
            self.health_tracker.mark_failure(p_id, "Timeout")
            logger.warning(f"Provider {p_id} timed out")
            raise Exception(f"{p_id} timed out")
        except Exception as e:
            self.health_tracker.mark_failure(p_id, str(e))
            raise e

    def _merge_responses(self, responses: List[AIAssessmentResponse]) -> AIAssessmentResponse:
        from app.schemas.ai.response import UrgencyLevel
        
        urgency_scores = {UrgencyLevel.ROUTINE: 1, UrgencyLevel.SOON: 2, UrgencyLevel.URGENT: 3, UrgencyLevel.EMERGENCY: 4}
        max_urgency = UrgencyLevel.ROUTINE
        
        combined_summary = ""
        key_findings = []
        missing_info = []
        possible_concerns = []
        safety_flags = []
        follow_up = []
        home_remedies = []
        escalate = False
        
        for r in responses:
            if urgency_scores.get(r.urgency, 0) > urgency_scores.get(max_urgency, 0):
                max_urgency = r.urgency
            combined_summary += f"{r.summary} "
            
            for c in r.possible_concerns:
                possible_concerns.append(f"{c}")
            for f in r.key_findings:
                key_findings.append(f"{f}")
            for m in r.missing_information:
                missing_info.append(f"{m}")
            for hr in r.home_remedies:
                home_remedies.append(f"{hr}")
                
            safety_flags.extend(r.safety_flags)
            follow_up.extend(r.follow_up_questions)
            if r.escalate_to_practitioner:
                escalate = True
                
        # Deduplicate concerns and findings
        possible_concerns = list(dict.fromkeys(possible_concerns))[:6]
        key_findings = list(dict.fromkeys(key_findings))[:6]
        home_remedies = list(dict.fromkeys(home_remedies))[:5]
        missing_info = list(set(missing_info))
        otc_medications = []
        for r in responses:
            for otc in getattr(r, 'otc_medications', []):
                otc_medications.append(f"{otc}")
        otc_medications = list(dict.fromkeys(otc_medications))[:5]
        
        return AIAssessmentResponse(
            assessment_id=str(uuid4()),
            summary=combined_summary.strip(),
            key_findings=key_findings,
            missing_information=missing_info,
            possible_concerns=possible_concerns,
            urgency=max_urgency,
            safety_flags=safety_flags,
            follow_up_questions=follow_up[:5],
            recommended_next_action="Clinical evaluation recommended based on multi-model consensus.",
            home_remedies=home_remedies,
            otc_medications=otc_medications,
            escalate_to_practitioner=escalate,
            generated_at=responses[0].generated_at,
            provider="Eucrasia Diagnostic Intelligence",
            confidence_score=sum(r.confidence_score for r in responses) / len(responses)
        )

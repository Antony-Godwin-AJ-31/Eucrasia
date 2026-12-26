import os
import re

path = 'd:/Eucrasia/backend/app/services/ai/orchestrator.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# Add asyncio import if missing
if 'import asyncio' not in content:
    content = content.replace('import time', 'import time\nimport asyncio')

new_assess = '''    async def assess(self, request: AIAssessmentRequest) -> AIAssessmentResponse:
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
            res = await provider.assess(request)
            self.health_tracker.mark_success(p_id)
            return res
        except Exception as e:
            self.health_tracker.mark_failure(p_id, str(e))
            raise e

    def _merge_responses(self, responses: List[AIAssessmentResponse]) -> AIAssessmentResponse:
        from app.schemas.ai.response import UrgencyLevel
        
        urgency_scores = {UrgencyLevel.ROUTINE: 1, UrgencyLevel.SOON: 2, UrgencyLevel.URGENT: 3, UrgencyLevel.EMERGENCY: 4}
        max_urgency = UrgencyLevel.ROUTINE
        
        combined_summary = "Multi-Model Consensus Summary:\\n"
        key_findings = []
        missing_info = []
        possible_concerns = []
        safety_flags = []
        follow_up = []
        escalate = False
        
        for r in responses:
            if urgency_scores.get(r.urgency, 0) > urgency_scores.get(max_urgency, 0):
                max_urgency = r.urgency
            combined_summary += f"- **{r.provider}**: {r.summary}\\n"
            
            for c in r.possible_concerns:
                possible_concerns.append(f"{c} ({r.provider})")
            for f in r.key_findings:
                key_findings.append(f"{f} ({r.provider})")
            for m in r.missing_information:
                missing_info.append(f"{m}")
                
            safety_flags.extend(r.safety_flags)
            follow_up.extend(r.follow_up_questions)
            if r.escalate_to_practitioner:
                escalate = True
                
        missing_info = list(set(missing_info))
        
        return AIAssessmentResponse(
            assessment_id=str(uuid4()),
            summary=combined_summary,
            key_findings=key_findings,
            missing_information=missing_info,
            possible_concerns=possible_concerns,
            urgency=max_urgency,
            safety_flags=safety_flags,
            follow_up_questions=follow_up[:5],
            recommended_next_action="Clinical evaluation recommended based on multi-model consensus.",
            home_remedies=[],
            escalate_to_practitioner=escalate,
            generated_at=responses[0].generated_at,
            provider="AI Consensus Engine (Groq, OpenRouter, Cerebras, HuggingFace)",
            confidence_score=sum(r.confidence_score for r in responses) / len(responses)
        )
'''

content = content[:content.find('    async def assess')] + new_assess

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated orchestrator')

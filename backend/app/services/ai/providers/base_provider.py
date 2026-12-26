"""
Eucrasia Base HTTP AI Provider Adapter
Provides HTTP execution, timeout management, JSON extraction, 
and schema normalization into validated AIAssessmentResponse models.
"""
import json
import time
import re
import httpx
from typing import Dict, Any, Optional
from uuid import uuid4
from datetime import datetime, timezone

from app.services.ai.base import AIProvider
from app.schemas.ai.request import AIAssessmentRequest
from app.schemas.ai.response import (
    AIAssessmentResponse, UrgencyLevel, SafetyFlag, FollowUpQuestion
)
from app.services.ai.prompts import SYSTEM_CLINICAL_ASSESSMENT_PROMPT, build_user_assessment_prompt
from app.services.ai.data_minimizer import DataMinimizer
from app.core.exceptions import AIServiceError


class BaseHTTPProvider(AIProvider):
    def __init__(self, name: str, api_key: str, base_url: str, model: str, timeout: float = 12.0):
        self._name = name
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout = timeout

    @property
    def provider_name(self) -> str:
        return self._name

    @property
    def is_configured(self) -> bool:
        return bool(self._api_key and not self._api_key.startswith("REPLACE_WITH"))

    async def health_check(self) -> bool:
        if not self.is_configured:
            return False
        try:
            # Short test probe
            test_req = AIAssessmentRequest(symptoms_text="routine health check")
            resp = await self.assess(test_req)
            return bool(resp and resp.summary)
        except Exception:
            return False

    async def assess(self, request: AIAssessmentRequest) -> AIAssessmentResponse:
        if not self.is_configured:
            raise AIServiceError(f"Provider {self._name} is not configured with an API key")

        # 1. Minimize data
        sanitized = DataMinimizer.prepare_assessment_context(request)

        # 2. Build prompts
        system_prompt = SYSTEM_CLINICAL_ASSESSMENT_PROMPT
        user_prompt = build_user_assessment_prompt(
            sanitized["symptoms_text"],
            sanitized["intake_data"],
            sanitized["vitals"]
        )

        start_time = time.time()

        # 3. Call API with timeout & SSL fallback
        raw_content = await self._execute_chat_completion(system_prompt, user_prompt)
        latency_ms = (time.time() - start_time) * 1000

        # 4. Parse & Normalize JSON output
        parsed_json = self._extract_json(raw_content)

        # 5. Schema validation into AIAssessmentResponse
        return self._normalize_to_response(parsed_json, latency_ms)

    async def _execute_chat_completion(self, system_prompt: str, user_prompt: str) -> str:
        url = f"{self._base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.2
        }

        # Try standard SSL verification first, fallback to verify=False if local CA fails
        try:
            async with httpx.AsyncClient(timeout=self._timeout, verify=True) as client:
                resp = await client.post(url, json=payload, headers=headers)
        except (httpx.ConnectError, httpx.RequestError, Exception):
            async with httpx.AsyncClient(timeout=self._timeout, verify=False) as client:
                resp = await client.post(url, json=payload, headers=headers)

        if resp.status_code != 200:
            raise AIServiceError(f"{self._name} API returned HTTP {resp.status_code}: {resp.text[:300]}")

        data = resp.json()
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as e:
            raise AIServiceError(f"Malformed response format from {self._name}: {str(e)}")

    def _extract_json(self, raw_text: str) -> Dict[str, Any]:
        """Extracts JSON object from text, handling markdown blocks if present."""
        if not raw_text or not raw_text.strip():
            raise AIServiceError(f"{self._name} returned empty content")

        text = raw_text.strip()
        # Remove markdown ```json ... ``` wrappers if model hallucinated them
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.MULTILINE)
        text = re.sub(r"\s*```$", "", text, flags=re.MULTILINE)
        text = text.strip()

        # Find first '{' and last '}'
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start:end+1]

        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise AIServiceError(f"Failed to parse JSON output from {self._name}: {str(e)}")

    def _normalize_to_response(self, data: Dict[str, Any], latency_ms: float) -> AIAssessmentResponse:
        """Coerces & validates raw parsed JSON into AIAssessmentResponse schema."""
        # Normalize Urgency
        raw_urgency = str(data.get("urgency", "routine")).lower()
        urgency_map = {
            "routine": UrgencyLevel.ROUTINE,
            "normal": UrgencyLevel.ROUTINE,
            "soon": UrgencyLevel.SOON,
            "urgent": UrgencyLevel.URGENT,
            "high": UrgencyLevel.URGENT,
            "emergency": UrgencyLevel.EMERGENCY,
            "crisis": UrgencyLevel.EMERGENCY
        }
        urgency = urgency_map.get(raw_urgency, UrgencyLevel.ROUTINE)

        # Normalize Safety Flags
        safety_flags = []
        raw_flags = data.get("safety_flags", [])
        if isinstance(raw_flags, list):
            for f in raw_flags:
                if isinstance(f, dict):
                    safety_flags.append(SafetyFlag(
                        flag_type=str(f.get("flag_type", "general_flag")),
                        severity=str(f.get("severity", "medium")),
                        indicator=str(f.get("indicator", "ai_flag"))
                    ))

        # Normalize Follow-up Questions
        follow_ups = []
        raw_fq = data.get("follow_up_questions", [])
        if isinstance(raw_fq, list):
            for i, q in enumerate(raw_fq):
                if isinstance(q, dict):
                    follow_ups.append(FollowUpQuestion(
                        question_id=str(q.get("question_id", f"q{i+1}")),
                        question_text=str(q.get("question_text", "")),
                        question_text_ta=str(q.get("question_text_ta", "")),
                        category=str(q.get("category", "symptom_detail"))
                    ))

        # Confidence Score
        try:
            conf = float(data.get("confidence_score", 0.85))
            conf = max(0.0, min(1.0, conf))
        except (ValueError, TypeError):
            conf = 0.85

        return AIAssessmentResponse(
            assessment_id=str(uuid4()),
            summary=str(data.get("summary", "Patient assessment completed.")),
            key_findings=[str(x) for x in data.get("key_findings", [])] if isinstance(data.get("key_findings"), list) else [],
            missing_information=[str(x) for x in data.get("missing_information", [])] if isinstance(data.get("missing_information"), list) else [],
            possible_concerns=[str(x) for x in data.get("possible_concerns", [])] if isinstance(data.get("possible_concerns"), list) else [],
            urgency=urgency,
            safety_flags=safety_flags,
            follow_up_questions=follow_ups,
            recommended_next_action=str(data.get("recommended_next_action", "Routine clinical review.")),
            home_remedies=[str(x) for x in data.get("home_remedies", [])] if isinstance(data.get("home_remedies"), list) else [],
            escalate_to_practitioner=bool(data.get("escalate_to_practitioner", urgency in (UrgencyLevel.URGENT, UrgencyLevel.EMERGENCY))),
            generated_at=datetime.now(timezone.utc),
            provider=f"{self._name} ({self._model})",
            confidence_score=conf
        )

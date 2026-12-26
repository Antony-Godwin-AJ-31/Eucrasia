from abc import ABC, abstractmethod
from app.schemas.ai.request import AIAssessmentRequest
from app.schemas.ai.response import AIAssessmentResponse

class AIProvider(ABC):
    @abstractmethod
    async def assess(self, request: AIAssessmentRequest) -> AIAssessmentResponse:
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        pass
    
    @property
    @abstractmethod
    def provider_name(self) -> str:
        pass

import logging
import random
import asyncio

logger = logging.getLogger(__name__)

class MockKYCProvider:
    @staticmethod
    async def send_sms_otp(phone_number: str, otp: str):
        # In a real system, this would call Twilio, AWS SNS, Msg91, etc.
        # For this mock, we log it to the console.
        print("\n" + "="*50)
        print(f"[LOCK] MOCK SMS PROVIDER")
        print(f"[PHONE] Sending OTP to: {phone_number}")
        print(f"[KEY] OTP Code: {otp}")
        print("="*50 + "\n")
        logger.info(f"Mock SMS sent to {phone_number}")
        return True

    @staticmethod
    async def verify_identity_and_liveness(
        document_type: str, 
        document_number: str, 
        document_image: str, 
        selfie_image: str
    ):
        # In a real system, this would call Onfido, SumSub, or DigiLocker
        # We simulate a processing delay
        print(f"[SEARCH] Analyzing {document_type} and checking liveness...")
        await asyncio.sleep(2.0)
        
        # Simulate a successful liveness and identity match
        return {
            "success": True,
            "liveness_score": 0.98,
            "document_valid": True,
            "face_match_score": 0.95
        }

    @staticmethod
    async def verify_professional_registration(council: str, reg_number: str):
        # In a real system, this calls a national medical registry API (like NMC in India)
        print(f"[HOSPITAL] Checking Medical Registry for {reg_number} at {council}...")
        await asyncio.sleep(1.5)
        
        # Simulate successful registry check if it looks valid
        is_valid = len(reg_number) >= 5
        return {
            "success": is_valid,
            "status": "active" if is_valid else "not_found",
            "message": "Registration verified" if is_valid else "Registration not found"
        }

kyc_provider = MockKYCProvider()

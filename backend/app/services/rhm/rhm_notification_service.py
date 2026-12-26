import structlog
import httpx
from xml.sax.saxutils import escape

from app.core.config import get_settings
from app.models.rhm_event import RHMEvent
from app.models.rhm_emergency_contact import RHMEmergencyContact
from app.models.rhm_sharing import RHMSharing, ShareType
from sqlalchemy import select

logger = structlog.get_logger(__name__)


class RHMNotificationService:
    @staticmethod
    async def send_emergency_alert(contact: RHMEmergencyContact, event: RHMEvent, ack_token: str | None = None) -> bool:
        return await RHMNotificationService.send_whatsapp(contact.phone, event, ack_token)

    @staticmethod
    async def send_whatsapp(phone: str, event: RHMEvent, ack_token: str | None = None) -> bool:
        settings = get_settings()
        sid = settings.RHM_TWILIO_ACCOUNT_SID
        auth_token = settings.RHM_TWILIO_AUTH_TOKEN
        sender = settings.RHM_TWILIO_WHATSAPP_FROM
        if not (sid and auth_token and sender):
            logger.warning("WhatsApp alert not sent; RHM Twilio WhatsApp credentials are not configured", event_id=str(event.id))
            return False

        base_url = settings.RHM_PUBLIC_BASE_URL.rstrip("/")
        ack_link = f"\nPlease confirm you have seen this alert: {base_url}/en/rhm/ack/{event.id}?token={ack_token}" if ack_token and base_url else ""
        message = (
            f"Eucrasia health alert for patient session {event.user_session_id}. "
            f"Severity: {event.severity.value}. {event.description}.{ack_link}"
        )
        url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(
                    url,
                    auth=(sid, auth_token),
                    data={"From": sender, "To": f"whatsapp:{phone}", "Body": message},
                )
                response.raise_for_status()
            logger.info("WhatsApp health alert sent", event_id=str(event.id))
            return True
        except httpx.HTTPError:
            logger.exception("WhatsApp health alert delivery failed", event_id=str(event.id))
            return False

    @staticmethod
    async def call_emergency_services(event: RHMEvent) -> bool:
        settings = get_settings()
        sid = settings.RHM_TWILIO_ACCOUNT_SID
        auth_token = settings.RHM_TWILIO_AUTH_TOKEN
        sender = settings.RHM_TWILIO_VOICE_FROM
        destination = settings.RHM_EMERGENCY_SERVICES_PHONE
        if not (sid and auth_token and sender and destination):
            logger.error("Emergency call not placed; dispatcher number and Twilio voice configuration are required", event_id=str(event.id))
            return False

        speech = (
            "Automated health monitoring emergency alert. A patient needs assistance. "
            f"Alert severity is {event.severity.value}. Event reference {event.id}. "
            f"Patient session reference {event.user_session_id}. Details: {event.description}. "
            "Please contact the registered caregiver or patient through your dispatch protocol."
        )
        twiml = f"<Response><Say>{escape(speech)}</Say></Response>"
        url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Calls.json"
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.post(
                    url,
                    auth=(sid, auth_token),
                    data={"From": sender, "To": destination, "Twiml": twiml},
                )
                response.raise_for_status()
            logger.info("RHM emergency dispatch call placed", event_id=str(event.id))
            return True
        except httpx.HTTPError:
            logger.exception("RHM emergency dispatch call failed", event_id=str(event.id))
            return False

    @staticmethod
    async def notify_caregivers(db, user_session_id: str, event: RHMEvent):
        result = await db.execute(select(RHMSharing).where(
            RHMSharing.user_session_id == user_session_id,
            RHMSharing.share_type == ShareType.CAREGIVER,
            RHMSharing.is_active.is_(True),
        ))
        for caregiver in result.scalars().all():
            if caregiver.recipient_contact and caregiver.recipient_contact.startswith("+"):
                await RHMNotificationService.send_whatsapp(caregiver.recipient_contact, event)

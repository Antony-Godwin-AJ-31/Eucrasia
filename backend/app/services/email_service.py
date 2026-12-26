import logging
import asyncio
from email.message import EmailMessage
import aiosmtplib
from app.core.config import get_settings

logger = logging.getLogger(__name__)

async def _send_email_with_retry(to_email: str, subject: str, html_content: str, max_retries: int = 3) -> bool:
    settings = get_settings()
    host = settings.SMTP_SERVER or settings.SMTP_HOST or "smtp.gmail.com"
    user = settings.SMTP_USER
    password = settings.SMTP_PASSWORD
    from_email = settings.SMTP_FROM_EMAIL or user or "noreply@eucrasia.app"
    
    if not host or not user or not password:
        logger.warning(f"SMTP credentials not fully configured. Skipping email to {to_email} with subject: {subject}")
        return False

    message = EmailMessage()
    message["From"] = from_email
    message["To"] = to_email
    message["Subject"] = subject
    message.add_alternative(html_content, subtype="html")

    delays = [1.0, 3.0, 7.0]

    for attempt in range(max_retries):
        try:
            await aiosmtplib.send(
                message,
                hostname=host,
                port=settings.SMTP_PORT or 587,
                username=user,
                password=password,
                use_tls=True if settings.SMTP_PORT == 465 else False,
                start_tls=True if (settings.SMTP_PORT or 587) == 587 else False,
                timeout=10.0
            )
            logger.info(f"Email sent successfully to {to_email} on attempt {attempt + 1}")
            return True
        except Exception as e:
            logger.warning(f"Email send attempt {attempt + 1} failed for {to_email}: {e}")
            if attempt < max_retries - 1:
                await asyncio.sleep(delays[attempt])

    logger.error(f"Exhausted all {max_retries} attempts to send email to {to_email}")
    return False

async def _send_email(to_email: str, subject: str, html_content: str) -> bool:
    return await _send_email_with_retry(to_email, subject, html_content)

async def send_otp_email(to_email: str, otp_code: str, role_title: str = "User") -> bool:
    subject = f"Your Eucrasia Login OTP: {otp_code}"
    html = f"""
    <html>
        <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; line-height: 1.6; color: #1e293b; background-color: #f8fafc; padding: 24px;">
            <div style="max-width: 520px; margin: 0 auto; background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 32px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
                <div style="margin-bottom: 24px;">
                    <h2 style="margin: 0; color: #0284c7; font-size: 24px; font-weight: 700;">Eucrasia Health</h2>
                    <p style="margin: 4px 0 0 0; color: #64748b; font-size: 14px;">Secure Portal Authentication ({role_title})</p>
                </div>
                <p style="font-size: 15px; color: #334155;">Hello,</p>
                <p style="font-size: 15px; color: #334155;">Use the one-time passcode below to verify your login. This code is valid for 10 minutes and can only be used once.</p>
                
                <div style="margin: 28px 0; text-align: center;">
                    <div style="display: inline-block; background: #f0f9ff; border: 2px dashed #0284c7; border-radius: 8px; padding: 14px 28px;">
                        <span style="font-size: 32px; font-weight: 800; letter-spacing: 6px; color: #0369a1; font-family: monospace;">{otp_code}</span>
                    </div>
                </div>

                <p style="font-size: 13px; color: #64748b;">A new code is generated every time you sign in. If you did not request this verification code, please ignore this email.</p>
                <hr style="border: none; border-top: 1px solid #f1f5f9; margin: 24px 0;" />
                <p style="font-size: 12px; color: #94a3b8; margin: 0;">Eucrasia Health System & Caregiver Alert Network</p>
            </div>
        </body>
    </html>
    """
    return await _send_email(to_email, subject, html)

async def send_booking_confirmation(to_email: str, practitioner_name: str, meeting_link: str, scheduled_time):
    if not to_email:
        return
        
    time_str = scheduled_time.strftime("%B %d, %Y at %I:%M %p") if scheduled_time else "as soon as possible"
    
    html = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #eaeaea; border-radius: 10px;">
                <h2 style="color: #2c3e50;">Booking Confirmed</h2>
                <p>Your consultation with <strong>Dr. {practitioner_name}</strong> has been confirmed.</p>
                <p><strong>Scheduled Time:</strong> {time_str}</p>
                <p>You can join the consultation using the link below:</p>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="{meeting_link}" style="background-color: #3498db; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; font-weight: bold;">Join Consultation</a>
                </div>
                <p>Or copy and paste this link in your browser:</p>
                <p style="background: #f8f9fa; padding: 10px; border-radius: 4px; word-break: break-all;">{meeting_link}</p>
                <p>Thank you for choosing Eucrasia.</p>
            </div>
        </body>
    </html>
    """
    await _send_email(to_email, f"Consultation Confirmed with Dr. {practitioner_name}", html)

async def send_prescription_summary(to_email: str, prescription_text: str, practitioner_name: str):
    if not to_email:
        return
        
    html = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #eaeaea; border-radius: 10px;">
                <h2 style="color: #2c3e50;">Consultation Summary & Prescription</h2>
                <p>Following your consultation with <strong>Dr. {practitioner_name}</strong>, please find your prescription and notes below:</p>
                
                <div style="background-color: #f8f9fa; padding: 20px; border-radius: 5px; border-left: 4px solid #3498db; margin: 20px 0; white-space: pre-wrap;">{prescription_text}</div>
                
                <p>If you have any questions, please contact your practitioner.</p>
                <p>Wishing you good health,<br>The Eucrasia Team</p>
            </div>
        </body>
    </html>
    """
    await _send_email(to_email, f"Prescription from Dr. {practitioner_name}", html)

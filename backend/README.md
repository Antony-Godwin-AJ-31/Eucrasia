# Eucrasia Backend
FastAPI backend for Eucrasia.

## Remote Health Monitoring alerts

RHM accepts validated wearable readings through `/api/v1/rhm/readings` and `/api/v1/rhm/readings/batch`. The active threshold monitor checks resting heart rate, SpO₂, complete daily step totals, complete weekly active-zone totals, daily stress/readiness scores, and complete sleep summaries. Age is saved per patient in RHM settings. Step, exercise, and sleep summaries must include `source_metadata.period` (`DAY`, `WEEK`, or `NIGHT`) and `source_metadata.period_complete: true`; resting heart-rate readings must include `source_metadata.context: "RESTING"`.

To deliver WhatsApp alerts, configure `RHM_TWILIO_ACCOUNT_SID`, `RHM_TWILIO_AUTH_TOKEN`, `RHM_TWILIO_WHATSAPP_FROM` (for example `whatsapp:+...`), and `RHM_PUBLIC_BASE_URL` (the public frontend origin used for the contact acknowledgement link). Emergency voice dispatch after two hours without acknowledgment additionally needs `RHM_TWILIO_VOICE_FROM` and `RHM_EMERGENCY_SERVICES_PHONE`. These values must point to an approved WhatsApp sender and the intended dispatch destination; no destinations are hard-coded.

Apply the database migration before starting the updated backend: `alembic upgrade head` from this directory. The Bluetooth browser client reads standard Bluetooth LE Heart Rate and Pulse Oximeter services. Wearables using private manufacturer services need a manufacturer or phone health-platform adapter.

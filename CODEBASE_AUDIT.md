# EUCRASIA APPLICATION - COMPREHENSIVE CODEBASE AUDIT

**Project Version:** 0.1.0  
**Audit Date:** 2026-08-23  
**Scope:** Full-stack application - Backend (FastAPI) + Frontend (Next.js)

---

## 1. BACKEND STRUCTURE

### 1.1 Main Entry Points and App Initialization

**File:** [app/main.py](app/main.py)

- **Framework:** FastAPI 0.115.0 with async/await
- **Lifespan Management:** Uses `@asynccontextmanager` for startup/shutdown logging
- **CORS Configuration:** Configurable origins via `settings.CORS_ORIGINS`
- **Security Headers:** Implements standard security headers:
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `X-XSS-Protection: 1; mode=block`
- **Exception Handling:** Centralized exception handlers for:
  - 401: `AuthenticationError`
  - 403: `AuthorizationError`
  - 404: `NotFoundError`
  - 422: `ValidationError`
  - 503: `AIServiceError`
  - 500: Default `EucrasiaException` and generic exceptions with logging

### 1.2 API Routes and Endpoints Structure

**File:** [app/api/v1/router.py](app/api/v1/router.py)

All routes prefixed with `/api/v1/`:

| Prefix | Module | Purpose |
|--------|--------|---------|
| `/health` | [health.py](app/api/v1/health.py) | Service health checks |
| `/auth` | [auth.py](app/api/v1/auth.py) | Practitioner authentication (login/register) |
| `/session` | [patient_session.py](app/api/v1/patient_session.py) | Patient session lifecycle |
| `/consultations` | [consultations.py](app/api/v1/consultations.py) | Consultation CRUD and intake processing |
| `/cases` | [cases.py](app/api/v1/cases.py) | Practitioner case management and clinical workflow |
| `/practitioners` | [practitioners.py](app/api/v1/practitioners.py) | Practitioner directory and management |
| `/discovery` | [discovery.py](app/api/v1/discovery.py) | Healthcare facility and ambulance discovery |
| `/pharmacy` | [pharmacy.py](app/api/v1/pharmacy.py) | Medicine order fulfillment and validation |

#### Key Endpoints Detail

**Authentication (`/auth`):**
- `POST /register` - Practitioner registration (email, password, name, specialty)
- `POST /login` - Practitioner login, returns access + refresh tokens
- `GET /current` - Get current practitioner from JWT token
- `POST /refresh` - Refresh access token using refresh token

**Patient Session (`/session`):**
- `POST /init` - Create new patient session, returns session cookie
- `GET /me` - Get current session details
- `DELETE` - Invalidate session

**Consultations (`/consultations`):**
- `POST /` - Create new consultation
- `GET /` - List consultations for patient
- `GET /{id}` - Get consultation details
- `POST /{id}/intake` - Save patient intake responses
- `POST /{id}/assessment` - Trigger AI assessment
- `POST /{id}/reports` - Upload medical reports (PDF)
- `GET /{id}/reports` - List attached reports
- `POST /{id}/finalize` - Finalize consultation for practitioner review

**Cases (Practitioner - Protected):**
- `GET /` - List cases with optional filters (status, urgency)
- `GET /{id}` - Get case with full clinical data
- `POST /{id}/assign` - Assign case to practitioner
- `POST /{id}/note` - Add practitioner clinical note
- `POST /{id}/assess` - Save clinical assessment
- `POST /{id}/follow-up` - Create follow-up plan
- `POST /{id}/prescription` - Create prescription
- `POST /{id}/complete` - Mark case as completed

**Discovery (`/discovery`):**
- `GET /hospitals` - Query nearby hospitals (lat, lng, radius_km, specialty)
- `GET /ambulances` - Query nearby ambulance services (lat, lng)

**Pharmacy (`/pharmacy`):**
- `GET /validate/{prescription_id}` - Validate prescription for ordering
- `POST /orders` - Create medicine order
- `GET /orders/{order_id}` - Get order status
- `POST /orders/{order_id}/cancel` - Cancel order

### 1.3 Database Models and Schema

**Location:** [app/models/](app/models/)

#### Core Patient Models

**PatientSession** ([patient_session.py](app/models/patient_session.py))
- Stateless session management for patients
- Token-based (HMAC-signed, hashed storage)
- Expiration: configurable (default 30 days)
- Tracks: `session_token_hash`, `last_active_at`, `locale`, `is_active`

**Consultation** ([consultation.py](app/models/consultation.py))
- Central case record linking patient session to all clinical data
- Status flow: `DRAFT → IN_PROGRESS → COMPLETED | CANCELLED`
- Case status flow: `NEW → UNDER_REVIEW → REVIEWED → FOLLOW_UP_REQUIRED | COMPLETED`
- Relationships: IntakeResponse, Symptoms, Vitals, MedicalReports, SafetyEvents, PractitionerNotes, ClinicalAssessment, FollowUpPlan, Prescriptions

**IntakeResponse** ([intake_response.py](app/models/intake_response.py))
- JSON blob storage for patient intake questionnaire responses
- One-to-one with consultation
- Immutable after creation

**Symptom** ([symptom.py](app/models/symptom.py))
- Patient-reported symptoms with severity (1-10) and duration
- Many-to-one with consultation

**Vitals** ([vitals.py](app/models/vitals.py))
- Heart rate, blood pressure (sys/dia), temperature, O₂ saturation
- One-to-one with consultation

**MedicalReport** ([medical_report.py](app/models/medical_report.py))
- Attached PDFs/documents from patient
- File path storage + metadata
- Many-to-one with consultation

**SafetyEvent** ([safety_event.py](app/models/safety_event.py))
- Immutable safety flags: `NORMAL | EMERGENCY | CRISIS`
- Stores reason and timestamp
- Audit trail for escalations

#### Clinical Workflow Models

**ClinicalAssessment** ([clinical_assessment.py](app/models/clinical_assessment.py))
- Practitioner clinical impression and treatment plan
- Tracks AI alignment: `ACCEPTED | MODIFIED | OVERRIDDEN | IGNORED`
- Stores override rationale if AI was not followed
- One-to-one with consultation

**FollowUpPlan** ([follow_up.py](app/models/follow_up.py))
- Follow-up instructions and timeline
- One-to-one with consultation

**Prescription** ([prescription.py](app/models/prescription.py))
- Status: `ACTIVE | DISPENSED | CANCELLED | EXPIRED`
- Validity period: `issued_at` to `valid_until`
- Many PrescriptionItems per prescription

**PrescriptionItem** ([prescription.py](app/models/prescription.py))
- Individual medication: name, dosage, frequency, duration, quantity
- Instructions for patient

**MedicineOrder** ([medicine_order.py](app/models/medicine_order.py))
- Order status: `PENDING | SUBMITTED | FULFILLING | DELIVERED | CANCELLED`
- Links prescription items to fulfillment
- Tracks: provider_ref, tracking_id, delivery_address
- DeliveryEvents for status updates

#### Practitioner Models

**Practitioner** ([practitioner.py](app/models/practitioner.py))
- Role: `PRACTITIONER | ADMIN`
- Fields: email, hashed_password, full_name, specialty, professional_info
- Timestamps: created_at, updated_at, last_login_at

**PractitionerNote** ([practitioner_note.py](app/models/practitioner_note.py))
- Clinical notes authored by practitioners
- Timestamped and linked to consultation

#### Audit Models

**AuditEvent** ([audit_event.py](app/models/audit_event.py))
- Immutable event log for sensitive actions
- Records: event_type, actor_id, actor_type, IP address, details JSON
- No PII or medical content stored

### 1.4 Services and Business Logic

**Location:** [app/services/](app/services/)

#### Authentication & Authorization

**auth_service.py** ([auth_service.py](app/services/auth_service.py))
- `authenticate_practitioner(db, login_req)` - Verify credentials, generate tokens
- `get_practitioner_by_id(db, id)` - Load practitioner from DB

**security.py** ([security.py](app/core/security.py))
- JWT token generation/verification (HS256)
- Password hashing/verification (bcrypt)
- Session token creation and HMAC verification
- Session token hashing (SHA256)

**rbac.py** ([rbac.py](app/services/rbac.py))
- Dependency injection helpers:
  - `require_practitioner()` - Enforce practitioner role
  - `require_admin()` - Enforce admin role
  - `require_case_access(case_id)` - Verify practitioner owns case

#### AI Integration Architecture

**ai_service.py** ([ai_service.py](app/services/ai/ai_service.py))
- Main entry point: `AIService` class
- Method: `process_assessment(request)` - Route through provider
- Method: `process_intake_async(intake_data, symptoms)` - High-level intake processing
- Returns structured response with urgency, safety_flags, follow_up_questions, summary, key_findings, etc.

**factory.py** ([factory.py](app/services/ai/factory.py))
- Provider instantiation: `get_ai_provider(override)`
- Supported providers:
  1. **orchestrator** (default) - Multi-provider with health tracking & failover
  2. **groq** - Groq API (compound-mini model)
  3. **openrouter** - OpenRouter API (meta-llama/llama-3.3-70b-instruct)
  4. **cerebras** - Cerebras API (gemma-4-31b)
  5. **huggingface** - HuggingFace Inference (Qwen/Qwen2.5-Coder-32B-Instruct)
  6. **mock** - Local mock responses (development/testing)

**orchestrator.py** ([orchestrator.py](app/services/ai/orchestrator.py))
- Multi-provider routing with health tracking
- Features:
  - Provider health state tracking (HEALTHY, DEGRADED, UNAVAILABLE)
  - Cooldown mechanism (60s) for failed providers
  - Bounded retry logic (max retries per provider configurable)
  - Request deduplication cache (in-memory)
  - Request metadata tracking (request IDs, timestamps)
  - Timeout enforcement (12s default)
  - Automatic failover to next provider in fallback order

**base.py** ([base.py](app/services/ai/base.py))
- Abstract `AIProvider` interface
- Methods: `assess(request)`, `health_check()`, `provider_name`

**prompts.py** ([prompts.py](app/services/ai/prompts.py))
- Centralized clinical assessment prompt templates
- System prompt enforces:
  - Preliminary triage only (no definitive diagnosis)
  - Practitioner as final decision-maker
  - Strict JSON output format
- User prompt builder: `build_user_assessment_prompt(symptoms, intake_data, vitals)`

**data_minimizer.py** ([data_minimizer.py](app/services/ai/data_minimizer.py))
- PII/PHI redaction before sending to AI providers
- Removes/masks: patient names, dates of birth, contact info, etc.

**mock_provider.py** ([mock_provider.py](app/services/ai/mock_provider.py))
- Deterministic mock responses for testing
- Returns realistic clinical assessment structures

**Provider Implementations:**
- [groq_provider.py](app/services/ai/providers/groq_provider.py)
- [openrouter_provider.py](app/services/ai/providers/openrouter_provider.py)
- [cerebras_provider.py](app/services/ai/providers/cerebras_provider.py)
- [huggingface_provider.py](app/services/ai/providers/huggingface_provider.py)

Each implements OpenAI-compatible chat API calling with JSON schema enforcement.

#### Safety Engine

**safety_engine.py** ([safety_engine.py](app/services/safety_engine.py))
- `analyze_safety(patient_input, symptoms, ai_flags, ai_urgency)` → SafetyState
- Keyword matching for: suicide, self-harm, chest pain, stroke, heart attack
- Flag analysis from AI (self-harm, suicide risk)
- Urgency escalation (AI-provided urgency level)
- Safety states: `NORMAL | EMERGENCY | CRISIS`

#### Case Lifecycle Management

**case_lifecycle.py** ([case_lifecycle.py](app/services/case_lifecycle.py))
- State machine validation: `transition_case_status(db, consultation, target_status)`
- Valid transitions defined:
  - NEW → {UNDER_REVIEW, REVIEWED, COMPLETED}
  - UNDER_REVIEW → {REVIEWED, FOLLOW_UP_REQUIRED, COMPLETED}
  - REVIEWED → {FOLLOW_UP_REQUIRED, COMPLETED, UNDER_REVIEW}
  - FOLLOW_UP_REQUIRED → {COMPLETED, UNDER_REVIEW}
  - COMPLETED → {} (terminal state)
- Logs audit events for each transition

#### Patient Session Management

**patient_session_service.py** ([patient_session_service.py](app/services/patient_session_service.py))
- `create_patient_session(db)` - Generate HMAC-signed token + DB record
- `get_valid_session(db, token)` - Verify token, check expiration
- `invalidate_session(db, token)` - Mark session as inactive

#### File Service

**file_service.py** ([file_service.py](app/services/file_service.py))
- `save_file(file)` / `upload_pdf(file)` - Persist uploaded PDFs
- Validations:
  - Content-type: application/pdf or application/octet-stream
  - Max size: 5MB
  - Generates UUID filename
- Configurable upload directory (env var: `UPLOAD_DIR`, default: `./uploads`)

#### Prescription Service

**prescription_service.py** ([prescription_service.py](app/services/prescription_service.py))
- `create_prescription(db, consultation_id, items, practitioner_id)` - Persist prescription
- Validates items and sets validity period

#### Discovery Service

**discovery/base.py** ([discovery/base.py](app/services/discovery/base.py))
- Abstract `BaseDiscoveryProvider` interface
- Methods: `get_nearby_hospitals(location, radius_km, specialty)`, `get_nearby_ambulances(location)`
- **Factory pattern** for pluggable providers (real vs. mock)

**discovery/factory.py** - Instantiate provider based on configuration

#### Pharmacy/Fulfillment Service

**pharmacy/base.py** ([pharmacy/base.py](app/services/pharmacy/base.py))
- Abstract `BaseFulfillmentProvider` interface
- Methods: `submit_order(order_id, items, address)`, `get_order_status(provider_ref)`, `cancel_order(provider_ref)`
- Provider-agnostic order management

**pharmacy/order_service.py** - Order creation and validation logic

**pharmacy/factory.py** - Instantiate provider

#### Audit Service

**audit_service.py** ([audit_service.py](app/services/audit_service.py))
- `log_audit_event(db, event_type, actor_id, details)` - Create immutable audit record
- No PII/medical content in logs

### 1.5 Error Handling Patterns

**Location:** [app/core/exceptions.py](app/core/exceptions.py)

**Exception Hierarchy:**
```
EucrasiaException (base)
├── AuthenticationError (401)
├── AuthorizationError (403)
├── NotFoundError (404)
├── ValidationError (422)
└── AIServiceError (503)
```

Each custom exception includes:
- `message` parameter
- `code` parameter (unique error code for frontend handling)
- Mapped to specific HTTP status codes
- Logged with full context

### 1.6 Configuration Management

**Location:** [app/core/config.py](app/core/config.py)

**Settings Class (Pydantic BaseSettings):**

| Setting | Type | Default | Purpose |
|---------|------|---------|---------|
| `APP_NAME` | str | 'Eucrasia' | Application name |
| `APP_VERSION` | str | '0.1.0' | Version string |
| `ENVIRONMENT` | Literal | 'development' | Env: development, staging, production |
| `DATABASE_URL` | str | Required | PostgreSQL connection string (async) |
| `SECRET_KEY` | str | Required | JWT signing key |
| `JWT_ALGORITHM` | str | 'HS256' | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | int | 15 | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | int | 7 | Refresh token lifetime |
| `SESSION_TOKEN_EXPIRE_DAYS` | int | 30 | Patient session lifetime |
| `SESSION_SECRET` | str | Required | HMAC secret for session tokens |
| `CORS_ORIGINS` | list[str] | [] | Allowed CORS origins |
| `AI_PROVIDER` | str | 'orchestrator' | Primary AI provider |
| `AI_FALLBACK_ORDER` | list[str] | [groq, openrouter, cerebras, huggingface, mock] | Provider fallback order |
| `AI_TIMEOUT_SECONDS` | float | 12.0 | AI request timeout |
| `AI_MAX_RETRIES_PER_PROVIDER` | int | 1 | Retry limit per provider |
| `AI_PROVIDER_1-4_NAME` | str | Provider name | Provider display names |
| `AI_PROVIDER_1-4_API_KEY` | str | Empty | Provider API keys |
| `AI_PROVIDER_1-4_BASE_URL` | str | Provider URL | Provider base URLs |
| `AI_PROVIDER_1-4_MODEL` | str | Model ID | Provider model IDs |
| `LOG_LEVEL` | str | 'INFO' | Logging level |

**Sources:** Environment file (.env) with fallback defaults

---

## 2. FRONTEND STRUCTURE

### 2.1 Framework & Dependencies

**Framework:** Next.js 14.2.15 (React 18.3.1)  
**Language:** TypeScript 5.6.3  
**Styling:** Tailwind CSS 3.4.14 + PostCSS  
**State Management:** Zustand 4.5.5  
**HTTP Client:** Axios 1.7.7  
**Internationalization:** next-intl 3.20.0  
**Animation:** Framer Motion 11.9.0  
**Testing:** Vitest 2.1.3 + React Testing Library 16.0.1

### 2.2 App Layout and Routing Structure

**Entry Point:** [src/app/layout.tsx](src/app/layout.tsx)
- Root layout with global CSS imports

**Localized Layout:** [src/app/[locale]/layout.tsx](src/app/[locale]/layout.tsx)
- Dynamic locale param from URL
- Wraps with `NextIntlClientProvider` for i18n
- `MotionConfig` provider for Framer Motion
- `AppShell` component (shell with nav, footer)

**Middleware:** [src/middleware.ts](src/middleware.ts)
- Handles locale routing
- Matcher: excludes `/api`, `/_next`, `/_vercel`, static files

**Supported Locales:** `en` (English), `ta` (Tamil)

### 2.3 App Routes

**Root Page:** [src/app/[locale]/page.tsx](src/app/[locale]/page.tsx)
- Landing page with hero, features, process flow, assessment panel
- Uses modular components with motion transitions

**Assessment Flow:** [src/app/[locale]/assessment/flow/page.tsx](src/app/[locale]/assessment/flow/page.tsx)
- Patient intake workflow (5-step form)
- Steps: reason, symptoms, medical history, vitals, reports
- Client component with `useIntakeStore`
- Submits consultation → triggers AI assessment

**Assessment Result:** [src/app/[locale]/assessment/result/](src/app/[locale]/assessment/result/)
- Display assessment outcomes
- Safety state indication (NORMAL/EMERGENCY/CRISIS)
- Next action recommendations

**Emergency Discovery:** [src/app/[locale]/emergency/page.tsx](src/app/[locale]/emergency/page.tsx)
- Geolocation-based discovery
- Tabs: Nearby Hospitals | Ambulance Services
- Specialty filtering for hospitals
- Mock location fallback (Chennai coordinates: 13.0827°N, 80.2707°E)
- Real-time location permission flow

**Pharmacy Orders:** [src/app/[locale]/pharmacy/orders/](src/app/[locale]/pharmacy/orders/)
- View and manage medicine orders
- Order status tracking
- Fulfillment provider integration

**Pharmacy Prescription Detail:** [src/app/[locale]/pharmacy/[prescriptionId]/](src/app/[locale]/pharmacy/[prescriptionId]/)
- View prescription details
- Initiate ordering

**Practitioner Login:** [src/app/[locale]/practitioner/login/page.tsx](src/app/[locale]/practitioner/login/page.tsx)
- Email + password authentication
- Sets access token in auth store
- Redirects to dashboard

**Practitioner Register:** [src/app/[locale]/practitioner/register/page.tsx](src/app/[locale]/practitioner/register/page.tsx)
- Practitioner account creation
- Fields: email, password, full name, specialty

**Practitioner Dashboard:** [src/app/[locale]/practitioner/dashboard/page.tsx](src/app/[locale]/practitioner/dashboard/page.tsx)
- Protected route (requires `withAuth` HOC)
- Case summary cards with statistics
- Urgent cases list
- Active cases list
- Case status breakdown

**Practitioner Cases:** [src/app/[locale]/practitioner/cases/](src/app/[locale]/practitioner/cases/)
- Case detail view
- Clinical assessment form
- Follow-up plan creation
- Prescription management
- Case lifecycle transitions

### 2.4 State Management (Zustand Stores)

**Location:** [src/stores/](src/stores/)

#### authStore.ts
- State: `practitioner`, `accessToken`, `isAuthenticated`
- Methods: `setAuth(practitioner, token)`, `clearAuth()`
- Persistence: localStorage (key: 'auth-storage')

#### sessionStore.ts
- State: `sessionId`, `locale`, `isInitialized`
- Methods: `initSession()`, `clearSession()`, `setLocale()`
- Async initialization via API

#### intakeStore.ts
- State: `consultationId`, `reason`, `symptoms[]`, `medicalHistory`, `medications`, `vitals`, `reports[]`
- Methods: symptom CRUD, vitals updates, report management, data export (`getIntakeData()`)
- Getters for step validation

#### toastStore.ts
- Global notification state
- Methods: `showToast(message, type)`, `dismissToast()`
- Auto-dismiss after configurable duration

#### uiStore.ts
- UI state: modals, sidebars, theme
- Methods: toggle/show/hide helpers

### 2.5 API Client Configuration

**Location:** [src/lib/api/client.ts](src/lib/api/client.ts)

**Axios Instance Setup:**
```typescript
const apiClient = axios.create({
  baseURL: `${API_BASE}/api/v1`,
  withCredentials: true,  // Include cookies (session)
  headers: { 'Content-Type': 'application/json' },
});
```

**Interceptors:**
- Request: Attach `Authorization: Bearer {accessToken}` if available
- Response: On 401, clear auth and redirect to login

**API Modules:**
- [src/lib/api/session.ts](src/lib/api/session.ts) - Session init (mock currently)
- [src/lib/api/auth.ts](src/lib/api/auth.ts) - Login, register, logout
- [src/lib/api/consultations.ts](src/lib/api/consultations.ts) - Consultation CRUD, assessment
- [src/lib/api/cases.ts](src/lib/api/cases.ts) - Case management API calls
- [src/lib/api/discovery.ts](src/lib/api/discovery.ts) - Hospitals, ambulances
- [src/lib/api/orders.ts](src/lib/api/orders.ts) - Medicine order API

### 2.6 UI Component Library

**Location:** [src/components/](src/components/)

#### UI Base Components ([components/ui/](src/components/ui/))
- `Button.tsx` - Accessible button with variants
- `Badge.tsx` - Status/label badges
- `Card.tsx` - Content container
- `Modal.tsx` - Dialog modals
- `Input.tsx` - Form input
- `Select.tsx` - Dropdown select
- `Skeleton.tsx` - Loading placeholder
- `Accordion.tsx` - Collapsible sections
- `Tabs.tsx` - Tab navigation

#### Module Components ([components/modules/](src/components/modules/))
- `HeroModule.tsx` - Hero section with CTA
- `FeatureRail.tsx` - Feature cards
- `SplitInfoModule.tsx` - Side-by-side info layout
- `ProcessFlow.tsx` - Step-by-step process visualization
- `AssessmentPanel.tsx` - Assessment overview panel
- `StatBar.tsx` - Statistics display
- `EmergencyScreen.tsx` - Emergency state UI
- `IntakeForm.tsx` - Patient intake form steps
- `CaseCard.tsx` - Case summary card
- `ClinicalAssessmentForm.tsx` - Practitioner assessment input

#### Motion Components ([components/motion/](src/components/motion/))
- `MotionConfig.tsx` - Framer Motion configuration provider
- `PageTransition.tsx` - Page fade-in animation
- `SectionReveal.tsx` - Section stagger reveal
- `MotionButton.tsx` - Animated button interactions
- `SlideIn.tsx` - Slide-in animation wrapper

#### Shell Components ([components/shell/](src/components/shell/))
- `AppShell.tsx` - Main app layout wrapper
- `TopBar.tsx` - Header with logo, user menu
- `NavRail.tsx` - Sidebar navigation
- `MobileNav.tsx` - Mobile navigation drawer
- `Footer.tsx` - Footer with links

### 2.7 Localization Implementation

**Configuration:** [src/i18n.ts](src/i18n.ts)
- Uses `next-intl/server` for server-side i18n
- Supported locales: `['en', 'ta']`
- Default locale: `'en'`
- Redirects invalid locales to 404

**Message Files:** [messages/](messages/)
- [messages/en.json](messages/en.json) - English translations
- [messages/ta.json](messages/ta.json) - Tamil translations

**Usage in Components:**
```typescript
const t = useTranslations('namespace');
t('key') // Looks up namespace.key in current locale
```

### 2.8 Authentication Flow

**Location:** [src/lib/auth/](src/lib/auth/)

#### useAuth Hook
- Returns: `{ practitioner, accessToken, isAuthenticated, login, logout }`
- Reads from `useAuthStore`

#### withAuth HOC
- Protects routes requiring authentication
- Redirects to login if not authenticated
- Props: `{ children, fallback }`

#### Login Flow
1. User navigates to `/[locale]/practitioner/login`
2. Submits email + password
3. Backend returns `{ access_token, refresh_token }`
4. Frontend stores tokens in `useAuthStore`
5. Sets `Authorization: Bearer` header for subsequent requests
6. Redirects to dashboard

#### Logout Flow
1. User clicks logout
2. Frontend clears `useAuthStore`
3. Deletes access token from headers
4. Redirects to login

### 2.9 Environment Configuration

**.env.local Variables:**
- `NEXT_PUBLIC_API_URL` - Backend API base URL (default: http://localhost:8000)

---

## 3. KEY FEATURES IMPLEMENTED

### 3.1 Patient Intake Workflow

**Flow:** Landing → Assessment Flow → Safety Evaluation → Result Display

**Step 1: Chief Complaint**
- Reason for visit (free text)
- Stored in `useIntakeStore.reason`

**Step 2: Symptoms**
- Multiple symptoms with description, severity (1-10), duration
- UI: Add/edit/remove symptom cards
- Stored in `useIntakeStore.symptoms[]`

**Step 3: Medical History & Medications**
- Past medical history (free text)
- Current medications (free text)
- Stored in store

**Step 4: Vitals**
- Optional: Heart rate, BP (sys/dia), temperature, O₂ sat
- Form with input validation
- Stored in `useIntakeStore.vitals`

**Step 5: Medical Reports**
- File upload (PDF only, max 5MB)
- Stores file paths in `useIntakeStore.reports[]`
- Backend: Persists to disk via FileService

**Assessment Trigger:**
- After intake completion, call `triggerAssessment(consultationId)`
- Sends to backend → AI pipeline
- Returns structured assessment with safety state

**Backend Processing:**
1. Consultation created with status `DRAFT`
2. IntakeResponse persisted (responses_json)
3. Symptoms, Vitals, MedicalReports linked to consultation
4. AI service called with intake data
5. Safety engine analyzes result
6. SafetyEvent created (state: NORMAL/EMERGENCY/CRISIS)
7. Assessment available for practitioner review

### 3.2 AI Integration and Safety Mechanisms

**Architecture:** Multi-provider orchestrator with health tracking

**AI Request Flow:**
```
Frontend (intake data)
    ↓
POST /consultations/{id}/assessment
    ↓
Backend AIService (ai_service.py)
    ↓
AIOrchestrator (orchestrator.py)
    ├─ Health check (all providers)
    ├─ Try primary provider with retries
    ├─ Failover to next available
    └─ Return response or error
    ↓
Safety Engine (analyze_safety)
    ├─ Keyword analysis (patient input + symptoms)
    ├─ AI flag parsing (self-harm, suicide)
    └─ Return SafetyState
    ↓
SafetyEvent created → Consultation marked
    ↓
Frontend receives assessment + safety classification
```

**Provider Configuration (settings):**
- **Groq:** compound-mini model
- **OpenRouter:** meta-llama/llama-3.3-70b-instruct
- **Cerebras:** gemma-4-31b
- **HuggingFace:** Qwen/Qwen2.5-Coder-32B-Instruct
- **Mock:** Deterministic responses (testing)

**Data Minimization:**
- Removes PII before sending to AI (data_minimizer.py)
- Redacts: names, DOB, contact info
- Preserves: clinical data (symptoms, vitals)

**Prompt Engineering:**
- System prompt (prompts.py): Clinical assessment instructions + JSON schema
- Enforces: preliminary triage only, practitioner decision-maker
- User prompt: symptoms + intake + vitals formatted

**AI Response Schema:**
```json
{
  "summary": "...",
  "key_findings": ["..."],
  "missing_information": ["..."],
  "possible_concerns": ["..."],
  "urgency": "routine | soon | urgent | emergency",
  "safety_flags": [{"flag_type": "...", "severity": "...", "indicator": "..."}],
  "follow_up_questions": [{"question_id": "q1", "question_text": "..."}],
  "recommended_next_action": "...",
  "escalate_to_practitioner": true/false,
  "confidence_score": 0.85
}
```

**Safety Escalation:**
- NORMAL: Routine follow-up instructions
- EMERGENCY: Immediate practitioner review + possible hospital referral
- CRISIS: Emergency alert + ambulance/suicide hotline resources

### 3.3 Consultation Management

**Practitioner Dashboard:**
- Lists assigned and unassigned cases
- Case filtering (status, urgency)
- Quick stats: pending review, under review, urgent flags, completed today

**Case Detail View:**
- Full patient intake summary
- AI assessment display
- Safety events log
- Practitioner notes timeline
- Clinical assessment section (diagnosis, observations, treatment plan)

**State Transitions:**
- NEW → UNDER_REVIEW (practitioner assigned)
- UNDER_REVIEW → REVIEWED (assessment completed)
- REVIEWED → FOLLOW_UP_REQUIRED (needs scheduled follow-up)
- Any → COMPLETED (case closed)
- Audit logged for each transition

**Practitioner Notes:**
- Add timestamped notes to consultation
- Visible in case timeline
- Linked to practitioner author

### 3.4 Prescription System

**Prescription Creation:** (practitioner-protected endpoint)
- Enter medication items: name, dosage, frequency, duration_days, quantity, instructions
- Set validity period (e.g., 30 days from issue)
- Status: ACTIVE (default) → DISPENSED or CANCELLED or EXPIRED
- Linked to consultation + practitioner

**Prescription Display:**
- Patient views prescriptions in dashboard
- Shows: medications, dosages, frequency, patient instructions

**Medicine Order Fulfillment:**
- Patient initiates order from prescription
- Pharmacy service validates prescription (active, not expired)
- Creates MedicineOrder with delivery address
- Submits to fulfillment provider (pharmacy API integration)
- Tracks order status via provider_ref

**Order Tracking:**
- Order status: PENDING → SUBMITTED → FULFILLING → DELIVERED
- DeliveryEvents log state changes
- Estimated delivery date
- Tracking ID from provider

### 3.5 Emergency and Crisis Handling

**Emergency Discovery Page:**
- Geolocation-based discovery of:
  - Nearby hospitals (with specialty filtering)
  - Ambulance services
  - Distance, address, phone contact
- Fallback mock location if permission denied
- Display as mapped list with contact buttons

**Emergency Safety State:**
- AI assessment triggers EMERGENCY or CRISIS flags
- Frontend displays prominent alert UI
- Provides:
  - Nearest hospital info with direct call button
  - Ambulance dispatch button
  - Crisis hotline numbers (varies by locale)
  - Quick action buttons

**Crisis Resources:** (localized by language)
- In Emergency/CRISIS state, display mental health support lines
- Crisis text line numbers
- Suicide prevention resources
- National health emergency number (varies by country)

**Backend Escalation:**
- SafetyEvent marked CRISIS logged to audit trail
- Consultation case_status set to FOLLOW_UP_REQUIRED or escalation flag
- Practitioner notified (via audit log) of critical cases

### 3.6 File/PDF Upload and Handling

**Upload Endpoint:**
- `POST /consultations/{id}/reports` (multipart/form-data)
- File validation:
  - Type: application/pdf or .pdf extension
  - Max size: 5MB
- Server-side storage: [uploads/](uploads/) directory
- Returns: file_id, file_name, upload_timestamp

**File Management:**
- List uploaded reports: `GET /consultations/{id}/reports`
- Download report: `GET /consultations/{id}/reports/{report_id}`
- Delete report: `DELETE /consultations/{id}/reports/{report_id}`

**Storage:**
- Files saved with UUID filename (preserves extension)
- Path tracked in MedicalReport model
- Accessible to practitioner for review

### 3.7 Practitioner Dashboard

**Layout:**
- Top bar: Logo, user menu (profile, logout)
- Sidebar: Navigation (Dashboard, Cases, Patients, Settings)
- Main area: Stats, urgent cases, active cases

**Statistics:**
- Pending Review: Cases in NEW status
- Under Review: Cases in UNDER_REVIEW status
- Urgent Flags: Cases with urgency=EMERGENCY or HIGH
- Completed Today: Cases in COMPLETED status with today's update_at

**Urgent Cases Section:**
- Displays up to 5 most urgent cases
- Shows: patient name, reason, urgency level, time since creation
- Click to view full case details

**Active Cases Section:**
- Displays cases in NEW or UNDER_REVIEW status
- Sortable by creation date, urgency
- Quick-assign to self action

**Case Actions:**
- View full consultation
- Add clinical assessment
- Create follow-up plan
- Issue prescription
- Transition status
- View patient safety events
- Access audit trail

---

## 4. CONFIGURATION

### 4.1 Backend Environment Setup

**Required Variables (.env file):**
```
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/eucrasia
SECRET_KEY=your-jwt-secret-key
SESSION_SECRET=your-session-hmac-secret
ENVIRONMENT=development|staging|production

# AI Provider Configuration (select one as AI_PROVIDER)
AI_PROVIDER=orchestrator  # or groq, openrouter, cerebras, huggingface, mock
AI_PROVIDER_1_API_KEY=groq_api_key
AI_PROVIDER_2_API_KEY=openrouter_api_key
AI_PROVIDER_3_API_KEY=cerebras_api_key
AI_PROVIDER_4_API_KEY=huggingface_api_key

# CORS Configuration
CORS_ORIGINS=http://localhost:3000,https://eucrasia.vercel.app

# Optional
LOG_LEVEL=INFO
UPLOAD_DIR=/path/to/uploads
```

### 4.2 Frontend Environment Setup

**.env.local file:**
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 4.3 Database Setup

**Provider:** PostgreSQL with asyncpg driver

**Initialization:**
```bash
cd backend
python create_tables.py  # Creates all tables
python -m app.db.seed  # Seeds test practitioner
```

**Seeding:**
- Creates test practitioner account
- Email: `test@eucrasia.local` (env: `TEST_PRACTITIONER_EMAIL`)
- Password: `Eucrasia@dev2024` (env: `TEST_PRACTITIONER_PASSWORD`)
- Role: ADMIN
- Used for local development

**Migrations:**
- Uses Alembic for schema versioning
- Migrations stored in [app/db/migrations/](app/db/migrations/)
- Applied on startup (render.yaml: `alembic upgrade head`)

### 4.4 AI Provider Configuration

**Orchestrator (Default - Production Recommended):**
- Automatically routes through providers in fallback order
- Health tracking prevents cascading failures
- 60-second cooldown for failed providers
- Retry limit: 1 per provider (configurable)
- Timeout: 12 seconds per request
- Request deduplication cache (in-memory)

**Individual Providers:**
- Each requires API key from provider
- Each has configurable model ID
- Each has fallback base URL (production endpoints)

**Mock Provider (Development):**
- Returns deterministic responses
- No API key required
- Used for testing without external calls

### 4.5 Deployment Configuration

**File:** [render.yaml](render.yaml)

**Render.com Deployment:**
```yaml
services:
  - name: eucrasia-backend
    type: web
    env: python
    buildCommand: pip install -r requirements.txt && alembic upgrade head
    startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT
    healthCheckPath: /api/v1/health
    envVars:
      ENVIRONMENT: production
      DATABASE_URL: from database property
      SECRET_KEY: generated
      SESSION_SECRET: generated
      CORS_ORIGINS: https://eucrasia.vercel.app
      AI_PROVIDER: mock (or configure API keys)

databases:
  - name: eucrasia-db
    databaseName: eucrasia
    user: eucrasia_user
```

**Frontend:** Vercel deployment (inferred from CORS_ORIGINS)

---

## 5. CURRENT STATE

### 5.1 Implementation Status by Phase

| Phase | Feature | Status | Notes |
|-------|---------|--------|-------|
| 1 | Landing page, routing | ✅ Complete | Hero, features, animations |
| 2 | Patient intake workflow | ✅ Complete | 5-step form, storage |
| 3 | AI integration, safety | ✅ Complete | Multi-provider, orchestration |
| 4 | Practitioner dashboard, cases | ✅ Complete | Case management, state machine |
| 5 | Prescription system | ✅ Complete | Issue, track, validate |
| 6 | Pharmacy fulfillment | ✅ Complete | Order management, provider integration |
| 7 | Emergency discovery | ✅ Complete | Hospitals, ambulances, geolocation |

### 5.2 TODOs and Incomplete Implementations

**Frontend:**
- Session initialization: Currently mocked (returns random ID) - Needs real backend integration
- Some API endpoints: Stubs exist, some return mock data during dev
- Accessibility: ARIA labels on some components need review

**Backend:**
- Discovery providers: Base classes defined, mock implementations exist, real provider integrations not included
- Pharmacy fulfillment: Base service defined, mock implementation exists, real pharmacy API integrations needed
- Health check endpoint: Route defined, may need comprehensive health checks
- Database logging: Audit events logged, but dashboard to view audit trail not implemented in frontend

**Integration:**
- Session init API: Frontend currently mocks, should call real endpoint
- Real AI provider credentials: render.yaml defaults to mock provider
- Real pharmacy provider: Mock implementation used, needs real adapter
- Real discovery provider: Mock implementation used, needs real adapter
- Ambulance dispatch: UI button exists, actual SMS/call dispatch not implemented

### 5.3 Mock Implementations

**Mock AI Provider:**
- Location: [app/services/ai/mock_provider.py](app/services/ai/mock_provider.py)
- Returns realistic assessment structures
- Used for: Development, testing, demo environments
- Set via: `AI_PROVIDER=mock` in config

**Mock Discovery Provider:**
- Hardcoded Chennai hospitals and ambulance services
- Used for: Demo of geolocation UI
- Real: Would call Google Maps API, hospital registry APIs

**Mock Fulfillment Provider:**
- Returns fake tracking IDs and status updates
- Used for: Demo of pharmacy ordering flow
- Real: Would integrate with actual pharmacy platform (Apollo, Mediline, etc.)

### 5.4 Configuration Requiring Credentials

| Component | Config Key | Required For | Fallback |
|-----------|-----------|--------------|----------|
| AI - Groq | AI_PROVIDER_1_API_KEY | LLM inference | Mock provider |
| AI - OpenRouter | AI_PROVIDER_2_API_KEY | LLM inference | Mock provider |
| AI - Cerebras | AI_PROVIDER_3_API_KEY | LLM inference | Mock provider |
| AI - HuggingFace | AI_PROVIDER_4_API_KEY | LLM inference | Mock provider |
| Database | DATABASE_URL | Schema storage | Would fail |
| JWT | SECRET_KEY | Token signing | Would fail |
| Session | SESSION_SECRET | HMAC verification | Would fail |

**For Production:** Must provide at least one AI provider key and all required secrets.

### 5.5 Real vs Mock Integrations

| Feature | Real Status | Notes |
|---------|-------------|-------|
| Patient intake | ✅ Real | Stored in PostgreSQL |
| Patient session | ✅ Real | Token-based, HMAC signed |
| Practitioner auth | ✅ Real | JWT + password hashing |
| AI assessment | ⚠️ Configurable | Mock by default, real if API keys provided |
| Safety engine | ✅ Real | Local keyword + AI flag analysis |
| Case lifecycle | ✅ Real | State machine in DB |
| Prescription mgmt | ✅ Real | Stored in DB |
| File uploads | ✅ Real | Saved to disk |
| Discovery (hospitals) | ❌ Mock | Hardcoded Chennai data |
| Pharmacy fulfillment | ❌ Mock | Fake tracking, no real order submission |
| Emergency dispatch | ❌ Mock | UI buttons exist, no actual SMS/call |

### 5.6 Known Limitations

1. **Session init endpoint:** Frontend currently mocks session creation (returns random ID), not calling real backend `/api/v1/session/init`
2. **Provider integrations:** Discovery and pharmacy use mock adapters; real APIs not integrated
3. **Emergency dispatch:** Crisis hotline resources hardcoded, ambulance dispatch not connected to real services
4. **Admin features:** No admin dashboard for practitioner management, audit trail viewing
5. **Patient deletion/export:** GDPR endpoints not yet implemented (routes exist, logic pending)
6. **Notification system:** No email/SMS notifications for case assignments or urgent events
7. **Real-time updates:** No WebSocket for live case status updates between practitioners
8. **File serving:** Medical reports uploaded but not yet served with proper access control
9. **Internationalization:** Tamil translations present but medical terminology may need review
10. **Test coverage:** Unit tests scaffolded (tests/ dir), but coverage incomplete

---

## 6. ARCHITECTURAL INSIGHTS

### 6.1 Technology Decisions

**Backend: FastAPI**
- Async-first design matches modern Python best practices
- Automatic OpenAPI documentation
- Pydantic for schema validation
- SQLAlchemy ORM for async database access

**Frontend: Next.js**
- Server-side rendering for SEO
- File-based routing intuitive for this multi-step workflow
- Edge middleware for i18n routing
- Built-in TypeScript support

**State Management: Zustand**
- Lightweight, no boilerplate compared to Redux
- Persistent storage via middleware
- Easy async actions for API calls

**AI: Multi-Provider Architecture**
- Hedge risk: Single provider failure doesn't crash service
- Cost optimization: Route to cheapest provider automatically
- Flexibility: Swap providers without code changes

### 6.2 Security Architecture

**Authentication:**
- JWT for practitioner endpoints (15-min expiry, refresh token)
- Session tokens for patients (HMAC-signed, hashed in DB)
- Password hashing with bcrypt

**Authorization:**
- Role-based: PRACTITIONER vs ADMIN
- Case-level: Practitioner can only access assigned cases
- Patient session: Can only access own consultations

**Data Protection:**
- No plaintext passwords
- No PII in audit logs
- File paths hashed
- CORS restricted by environment
- Security headers on all responses

**PII Minimization:**
- AI providers don't receive patient names/DOB
- Audit events don't store medical content
- File uploads stored with UUID names

### 6.3 Scalability Considerations

**Database:**
- PostgreSQL handles concurrent requests (async driver)
- Indexes on foreign keys, session tokens, emails
- Consider partitioning consultations by time for large datasets

**AI Orchestrator:**
- In-memory request cache (not distributed)
- Health tracking is local (consider Redis for multi-instance)
- Provider failures isolated (one failure doesn't block others)

**File Storage:**
- Currently on disk; consider S3 for scalability
- No CDN; consider CloudFront for serving

**Frontend:**
- Vercel: Automatic scaling, edge functions
- Can add Redis for session store if needed

### 6.4 Observability

**Logging:**
- Structured JSON logging via structlog
- Log level configurable
- All exceptions logged with traceback

**Audit Trail:**
- AuditEvent immutable table logs all sensitive actions
- Includes: event type, actor, timestamp, details
- No patient data in logs

**Health Check:**
- `/api/v1/health` endpoint (basic, can be expanded)
- Deployment uses this for readiness check

---

## 7. SUMMARY FOR AUDIT PURPOSES

### Key Strengths

1. **Clean Architecture:** Separation of concerns (models, services, schemas, API routes)
2. **Security-First:** JWT + session tokens, role-based access, password hashing, audit logging
3. **Flexible AI:** Multi-provider orchestrator with health tracking and failover
4. **Type Safety:** Full TypeScript frontend and Pydantic validation on backend
5. **I18n Ready:** Built-in support for multiple languages (English, Tamil)
6. **Error Handling:** Centralized exception handlers with custom codes
7. **Database Design:** Normalized schema with proper relationships and timestamps
8. **Patient Privacy:** PII redaction, session isolation, audit trails

### Areas for Enhancement

1. **Provider Integrations:** Implement real discovery and fulfillment providers
2. **Frontend Session:** Connect frontend session init to real backend endpoint
3. **Notifications:** Add email/SMS alerts for practitioner assignments
4. **Real-time:** WebSocket for live case updates
5. **Admin Dashboard:** Practitioner management, audit log viewing
6. **Test Coverage:** Expand unit and integration tests
7. **Performance:** Add caching (Redis), optimize queries, implement pagination
8. **Monitoring:** Add APM (Application Performance Monitoring)
9. **Documentation:** API documentation (Swagger), deployment runbooks
10. **Emergency Dispatch:** Integrate real SMS/call services for crisis response

### Critical Configuration for Production

```env
# Must be unique and secure
SECRET_KEY=<generate-uuid>
SESSION_SECRET=<generate-uuid>

# Must point to production PostgreSQL
DATABASE_URL=postgresql+asyncpg://prod_user:pwd@prod-host:5432/eucrasia_prod

# At least one AI provider API key required
AI_PROVIDER=orchestrator
AI_PROVIDER_1_API_KEY=groq_sk_...  # Or other provider
AI_PROVIDER_1_API_KEY=...            # At least one

# Frontend URL for CORS
CORS_ORIGINS=https://production-frontend.com

# Environment marker
ENVIRONMENT=production
LOG_LEVEL=INFO
```

---

## 8. APPENDIX: FILE TREE

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                              # FastAPI app entry
│   ├── api/
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── router.py                    # Route aggregator
│   │       ├── auth.py                      # Login/register endpoints
│   │       ├── patient_session.py           # Session endpoints
│   │       ├── consultations.py             # Consultation CRUD + intake
│   │       ├── cases.py                     # Case management endpoints
│   │       ├── practitioners.py             # Practitioner directory
│   │       ├── discovery.py                 # Hospital/ambulance discovery
│   │       ├── pharmacy.py                  # Medicine order endpoints
│   │       └── health.py                    # Health check
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py                        # Settings/environment config
│   │   ├── security.py                      # JWT, passwords, sessions
│   │   ├── exceptions.py                    # Custom exceptions
│   │   └── logging_config.py                # Structured logging setup
│   ├── db/
│   │   ├── __init__.py
│   │   ├── base.py                          # SQLAlchemy declarative base
│   │   ├── session.py                       # Database session factory
│   │   ├── seed.py                          # Test data seeding
│   │   └── migrations/                      # Alembic migrations
│   ├── models/
│   │   ├── __init__.py
│   │   ├── practitioner.py
│   │   ├── patient_session.py
│   │   ├── consultation.py
│   │   ├── intake_response.py
│   │   ├── symptom.py
│   │   ├── vitals.py
│   │   ├── medical_report.py
│   │   ├── safety_event.py
│   │   ├── practitioner_note.py
│   │   ├── clinical_assessment.py
│   │   ├── follow_up.py
│   │   ├── prescription.py
│   │   ├── medicine_order.py
│   │   ├── audit_event.py
│   │   └── __pycache__/
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── practitioner.py
│   │   ├── patient_session.py
│   │   ├── phase2.py                        # Intake schemas
│   │   ├── clinical.py                      # Assessment schemas
│   │   ├── pharmacy.py
│   │   ├── discovery.py
│   │   ├── health.py
│   │   ├── ai/
│   │   │   ├── request.py                   # AI request schema
│   │   │   └── response.py                  # AI response schema
│   │   └── __pycache__/
│   └── services/
│       ├── __init__.py
│       ├── auth_service.py
│       ├── patient_session_service.py
│       ├── file_service.py
│       ├── audit_service.py
│       ├── rbac.py                          # Role-based access control
│       ├── case_lifecycle.py                # State machine
│       ├── prescription_service.py
│       ├── safety_engine.py                 # Safety analysis
│       ├── ai/
│       │   ├── __init__.py
│       │   ├── base.py                      # Abstract AIProvider
│       │   ├── ai_service.py                # Main AI service
│       │   ├── factory.py                   # Provider factory
│       │   ├── orchestrator.py              # Multi-provider orchestrator
│       │   ├── mock_provider.py             # Mock implementation
│       │   ├── prompts.py                   # Clinical prompts
│       │   ├── data_minimizer.py            # PII redaction
│       │   ├── providers/
│       │   │   ├── base_provider.py
│       │   │   ├── groq_provider.py
│       │   │   ├── openrouter_provider.py
│       │   │   ├── cerebras_provider.py
│       │   │   ├── huggingface_provider.py
│       │   │   └── __init__.py
│       │   └── __pycache__/
│       ├── discovery/
│       │   ├── __init__.py
│       │   ├── base.py                      # Abstract discovery
│       │   ├── factory.py
│       │   ├── mock_provider.py
│       │   └── __pycache__/
│       ├── pharmacy/
│       │   ├── __init__.py
│       │   ├── base.py                      # Abstract fulfillment
│       │   ├── factory.py
│       │   ├── order_service.py
│       │   ├── mock_provider.py
│       │   └── __pycache__/
│       └── __pycache__/
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_ai_service.py
│   ├── test_ai_integration.py
│   ├── test_health.py
│   ├── test_patient_session.py
│   ├── test_phase2.py
│   ├── test_phase3.py
│   ├── test_phase4.py
│   ├── test_phase5.py
│   ├── test_phase6.py
│   └── __pycache__/
├── uploads/                                 # Uploaded file storage
├── .env                                     # Environment config (local)
├── alembic.ini                              # Migration config
├── create_tables.py                         # Table initialization script
├── requirements.txt                         # Python dependencies
├── requirements-dev.txt                     # Dev dependencies
├── render.yaml                              # Deployment config
├── README.md
└── venv/                                    # Virtual environment

frontend/
├── src/
│   ├── app/
│   │   ├── globals.css
│   │   ├── layout.tsx                       # Root layout
│   │   └── [locale]/
│   │       ├── layout.tsx                   # Localized layout
│   │       ├── page.tsx                     # Landing page
│   │       ├── not-found.tsx
│   │       ├── assessment/
│   │       │   ├── flow/
│   │       │   │   └── page.tsx             # Intake form
│   │       │   └── result/
│   │       │       └── page.tsx             # Assessment results
│   │       ├── emergency/
│   │       │   └── page.tsx                 # Emergency discovery
│   │       ├── pharmacy/
│   │       │   ├── orders/
│   │       │   │   └── page.tsx
│   │       │   └── [prescriptionId]/
│   │       │       └── page.tsx
│   │       └── practitioner/
│   │           ├── login/
│   │           │   └── page.tsx
│   │           ├── register/
│   │           │   └── page.tsx
│   │           ├── dashboard/
│   │           │   └── page.tsx
│   │           └── cases/
│   │               └── [caseId]/
│   │                   └── page.tsx
│   ├── components/
│   │   ├── ui/                              # Base UI components
│   │   │   ├── Button.tsx
│   │   │   ├── Badge.tsx
│   │   │   ├── Card.tsx
│   │   │   ├── Modal.tsx
│   │   │   ├── Input.tsx
│   │   │   ├── Select.tsx
│   │   │   ├── Skeleton.tsx
│   │   │   └── ...
│   │   ├── modules/                         # Feature modules
│   │   │   ├── HeroModule.tsx
│   │   │   ├── FeatureRail.tsx
│   │   │   ├── SplitInfoModule.tsx
│   │   │   ├── ProcessFlow.tsx
│   │   │   ├── AssessmentPanel.tsx
│   │   │   ├── StatBar.tsx
│   │   │   ├── EmergencyScreen.tsx
│   │   │   ├── IntakeForm.tsx
│   │   │   ├── CaseCard.tsx
│   │   │   └── ...
│   │   ├── motion/                          # Animation components
│   │   │   ├── MotionConfig.tsx
│   │   │   ├── PageTransition.tsx
│   │   │   ├── SectionReveal.tsx
│   │   │   ├── MotionButton.tsx
│   │   │   └── SlideIn.tsx
│   │   └── shell/                           # Layout components
│   │       ├── AppShell.tsx
│   │       ├── TopBar.tsx
│   │       ├── NavRail.tsx
│   │       ├── MobileNav.tsx
│   │       └── Footer.tsx
│   ├── lib/
│   │   ├── api/
│   │   │   ├── client.ts                    # Axios instance
│   │   │   ├── session.ts
│   │   │   ├── auth.ts
│   │   │   ├── consultations.ts
│   │   │   ├── cases.ts
│   │   │   ├── discovery.ts
│   │   │   ├── orders.ts
│   │   │   └── practitioners.ts
│   │   ├── auth/
│   │   │   ├── useAuth.ts                   # Auth hook
│   │   │   ├── withAuth.tsx                 # Auth HOC
│   │   │   └── ...
│   │   └── hooks/
│   │       ├── useToast.ts
│   │       └── ...
│   ├── stores/
│   │   ├── authStore.ts
│   │   ├── sessionStore.ts
│   │   ├── intakeStore.ts
│   │   ├── toastStore.ts
│   │   └── uiStore.ts
│   ├── types/
│   │   ├── patient.ts                       # Patient data types
│   │   ├── auth.ts                          # Auth types
│   │   ├── ai.ts                            # AI response types
│   │   └── ...
│   ├── styles/
│   │   └── design-tokens.css
│   ├── i18n.ts                              # i18n config
│   ├── middleware.ts                        # Next.js middleware
│   └── __pycache__/
├── messages/
│   ├── en.json                              # English translations
│   └── ta.json                              # Tamil translations
├── public/                                  # Static assets
├── tests/
│   ├── setup.ts
│   ├── EmergencyScreen.test.tsx
│   ├── intakeStore.test.ts
│   ├── components/
│   │   ├── AppShell.test.tsx
│   │   └── ...
│   └── pages/
│       └── ...
├── next.config.mjs                          # Next.js config
├── tsconfig.json                            # TypeScript config
├── tailwind.config.ts                       # Tailwind config
├── postcss.config.js                        # PostCSS config
├── vitest.config.ts                         # Vitest config
├── vercel.json                              # Vercel deployment
├── package.json
├── pnpm-lock.yaml
├── pnpm-workspace.yaml
├── next-env.d.ts
└── README.md
```

---

## End of Audit

**Document Version:** 1.0  
**Last Updated:** 2026-08-23  
**Status:** Ready for Phase 7 Testing and Beyond

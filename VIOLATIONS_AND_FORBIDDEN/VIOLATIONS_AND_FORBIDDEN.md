# EUCRASIA

## VIOLATIONS, FORBIDDEN ACTIONS & CHANGE-SAFETY RULES

**Document Type:** Mandatory Project-Level Engineering Rules
**Applies To:** Every Antigravity prompt, task, modification, refactor, bug fix, feature, migration, dependency change, UI change, API change, database change, and configuration change.
**Project:** Eucrasia Healthcare Assessment, Triage & Management Platform

---

# 1. PRIMARY DIRECTIVE

Before executing ANY user request, Antigravity MUST first evaluate the request against this document.

These rules are mandatory.

The requested task MUST NOT override these rules unless the user explicitly states that an existing rule is intentionally being changed.

The objective is:

> **Implement the requested change without unintentionally breaking, removing, weakening, bypassing, duplicating, or altering existing Eucrasia functionality.**

Antigravity must treat the existing application as a production-like system with interconnected dependencies.

A requested change is NOT permission to rewrite unrelated parts of the application.

---

# 2. NEVER MODIFY UNRELATED FUNCTIONALITY

When implementing a request:

* Modify only the functionality required for the requested task.
* Do not rewrite unrelated modules.
* Do not refactor unrelated code merely because it can be improved.
* Do not rename unrelated variables, functions, routes, components, tables, fields, or files.
* Do not reorganize the project structure unless explicitly requested.
* Do not replace working implementations with a different architecture unless explicitly requested.
* Do not remove existing functionality because a new implementation appears cleaner.
* Do not simplify existing workflows by deleting steps.
* Do not change existing behavior outside the requested scope.

### Forbidden:

```text
"I cleaned up the surrounding code while implementing the feature."
```

If the surrounding code is not necessary for the requested change, leave it alone.

---

# 3. ALWAYS INSPECT BEFORE MODIFYING

Before changing code, Antigravity MUST inspect the existing implementation relevant to the requested task.

At minimum inspect:

* Related frontend components
* Related backend routes
* Related services
* Related database models
* Related schemas
* Related API clients
* Related state management
* Authentication/authorization dependencies
* Existing tests
* Environment/configuration dependencies
* Existing integrations
* Existing error handling
* Existing workflows and state transitions

Do not assume that a feature is absent simply because it is not visible in one file.

Search the entire repository before creating:

* New endpoints
* New services
* New database fields
* New components
* New utilities
* New authentication mechanisms
* New state variables
* New integrations

---

# 4. DO NOT DUPLICATE EXISTING FUNCTIONALITY

Before implementing a feature, search for an existing implementation.

Never create:

* Duplicate API endpoints
* Duplicate services
* Duplicate database models
* Duplicate hooks
* Duplicate authentication logic
* Duplicate validation logic
* Duplicate state stores
* Duplicate utility functions
* Duplicate components
* Duplicate provider interfaces

If equivalent functionality already exists, extend or modify the existing implementation instead of creating a competing implementation.

---

# 5. API CONTRACT PROTECTION

Existing API contracts MUST NOT be changed casually.

Do not change:

* Endpoint paths
* HTTP methods
* Request schemas
* Response schemas
* Authentication requirements
* Status codes
* Error formats
* Field names
* Required/optional fields

unless the requested task explicitly requires the change.

If an API contract must change:

1. Identify every frontend caller.
2. Identify every backend dependency.
3. Identify tests.
4. Identify external integrations.
5. Update all affected consumers.
6. Preserve backwards compatibility where practical.

Never silently break an API.

---

# 6. DATABASE PROTECTION

Never delete, rename, or repurpose existing database fields or tables without explicit authorization.

Forbidden without explicit instruction:

* Dropping tables
* Dropping columns
* Renaming columns
* Changing existing field semantics
* Removing relationships
* Removing indexes
* Removing constraints
* Destroying existing data
* Reinitializing production-like data
* Replacing migrations with destructive recreation

Database changes MUST use proper Alembic migrations.

Never modify the database schema manually as a shortcut.

Never use destructive migration behavior merely to make development easier.

---

# 7. DATA PRESERVATION

Existing patient, practitioner, consultation, assessment, prescription, audit, and system data MUST be treated as valuable.

Never:

* Delete user records to fix a bug.
* Delete consultations to simplify testing.
* Reset the database automatically.
* Replace real records with mock records.
* Overwrite existing patient data.
* Remove historical clinical information.
* Remove audit records.
* Remove practitioner notes.
* Remove prescriptions.
* Remove case history.

If test data is required, create isolated test/demo data.

---

# 8. PATIENT SESSION PROTECTION

Eucrasia currently uses session-based patient access.

Do not replace the existing patient session architecture with standard authentication unless explicitly requested.

Do not:

* Expose raw session tokens.
* Store session secrets in frontend code.
* Remove HMAC signing.
* Disable session expiration.
* Bypass session validation.
* Trust client-provided patient/session identifiers.
* Allow one session to access another session's consultations.

All patient-owned resources MUST remain scoped to the authenticated/session context.

---

# 9. PRACTITIONER AUTHENTICATION PROTECTION

Practitioner authentication MUST remain protected.

Do not:

* Bypass JWT authentication.
* Remove authorization middleware.
* Expose practitioner endpoints publicly.
* Trust practitioner IDs supplied by the frontend.
* Store plaintext passwords.
* Disable password hashing.
* Remove refresh-token validation.
* Allow unauthenticated access to practitioner cases.

Never solve an authentication problem by weakening authentication.

---

# 10. ROLE-BASED ACCESS CONTROL

RBAC MUST remain enforced.

Existing roles:

```text
PATIENT / PATIENT SESSION
PRACTITIONER
ADMIN
```

Never allow a lower-privileged actor to access functionality belonging to a higher-privileged role.

Do not:

* Give patients practitioner privileges.
* Give practitioners admin privileges unless explicitly authorized.
* Expose administrative functionality through patient routes.
* Trust role information supplied by the frontend.

Authorization MUST be determined server-side.

---

# 11. CASE LIFECYCLE PROTECTION

The consultation/case state machine is a core business rule.

Do not bypass state validation.

Existing practitioner case progression includes:

```text
NEW
→ UNDER_REVIEW
→ REVIEWED
→ FOLLOW_UP_REQUIRED
→ COMPLETED
```

The exact valid transitions defined by the backend MUST remain authoritative.

Never:

* Directly modify status in the database to bypass the state machine.
* Allow arbitrary state transitions from the frontend.
* Skip required workflow states.
* Mark a case completed without required information.
* Reopen completed cases without an explicitly defined workflow.

All transitions MUST go through the existing lifecycle service.

---

# 12. AI SAFETY RULES

The AI system is a preliminary assessment/triage mechanism.

It MUST NOT be converted into an autonomous medical decision-maker.

Never:

* Present AI output as a confirmed diagnosis.
* Allow AI to independently prescribe medication.
* Allow AI to independently close clinical cases.
* Allow AI to override a practitioner.
* Remove practitioner review where practitioner review is required.
* Remove safety-engine evaluation.
* Treat AI confidence as clinical certainty.

AI output MUST remain distinguishable from practitioner-authored clinical decisions.

---

# 13. AI PROVIDER ORCHESTRATION PROTECTION

The existing multi-provider AI architecture MUST be preserved.

Providers include:

```text
Groq
OpenRouter
Cerebras
HuggingFace
Mock/Fallback
```

Do not:

* Hard-code a single provider unless explicitly requested.
* Remove fallback providers.
* Remove provider health tracking.
* Remove timeout handling.
* Remove failed-provider cooldown logic.
* Bypass the orchestrator.
* Call providers directly from frontend code.
* Expose provider API keys to the frontend.

All AI requests MUST continue through the backend orchestration layer.

---

# 14. AI DATA MINIMIZATION

The data minimization layer MUST NOT be bypassed.

Before sending information to external AI providers:

* Remove unnecessary PII.
* Remove unnecessary PHI.
* Minimize the payload.
* Do not send data that is not required for the AI task.

Never send the following to an external LLM unless explicitly required and appropriately protected:

* Patient name
* Phone number
* Email
* Aadhaar
* PAN
* Exact address
* Other unnecessary identifiers
* Unnecessary personally identifying clinical information

Do not disable or bypass `data_minimizer`.

---

# 15. SAFETY ENGINE PROTECTION

The Safety Engine is independent from ordinary AI output.

Never remove or weaken emergency/crisis detection merely because the AI provider already returns an urgency classification.

Safety evaluation MUST remain independently enforceable.

CRISIS and EMERGENCY conditions MUST continue to trigger the appropriate safety workflow.

Never downgrade an emergency condition merely to make a UI workflow easier.

---

# 16. EMERGENCY FUNCTIONALITY

Emergency discovery and emergency UI are safety-critical.

Do not:

* Remove emergency buttons.
* Hide emergency information.
* Replace emergency workflows with ordinary consultation workflows.
* Disable geolocation-based emergency discovery.
* Remove hospital/ambulance discovery.
* Remove crisis resources.
* Replace emergency handling with AI-only advice.

Emergency functionality must fail safely.

If an external emergency provider is unavailable, the UI must not falsely claim that emergency dispatch occurred.

---

# 17. GEOLOCATION PROTECTION

Location data must be handled deliberately.

Never:

* Collect location unnecessarily.
* Store exact location indefinitely without justification.
* Expose precise location to unrelated users.
* Send location to third-party services unless required.
* Log precise coordinates unnecessarily.

Use the minimum location precision necessary for the requested functionality.

---

# 18. PRIVACY PROTECTION

Privacy is a core architectural requirement.

Do not introduce functionality that unnecessarily exposes:

* Patient identity
* Medical records
* Reports
* Prescriptions
* Consultation history
* Location
* Contact information
* Practitioner information

Do not put medical data into:

* Console logs
* Debug logs
* Analytics events
* Error messages
* URLs
* Query parameters
* Browser local storage unless explicitly justified
* Public frontend state

Privacy controls must be designed with applicable privacy requirements in mind, including GDPR, India's DPDPA, HIPAA where applicable, and other relevant jurisdictional requirements.

Do not claim that Eucrasia is legally compliant merely because a feature was implemented.

---

# 19. AUDIT LOG PROTECTION

Audit events are immutable security records.

Never:

* Delete audit history.
* Modify historical audit events.
* Store unnecessary medical data in audit logs.
* Store plaintext PII/PHI in audit logs.
* Disable auditing for sensitive actions.

Sensitive actions such as:

* Case assignment
* Clinical assessment
* AI override
* Prescription creation
* Case completion
* Authentication/security events

must remain auditable.

---

# 20. CLINICAL NOTE IMMUTABILITY

Practitioner clinical notes are historical clinical records.

Do not overwrite an existing note.

If correction functionality is required, use an append-only correction/versioning mechanism.

Historical clinical information must remain traceable.

---

# 21. AI OVERRIDE TRACKING

If a practitioner disagrees with AI output, the system must preserve the distinction.

Do not erase AI output after practitioner modification.

Maintain the appropriate assessment relationship:

```text
ACCEPTED
MODIFIED
OVERRIDDEN
IGNORED
```

Where an override rationale is required, preserve it.

The system must remain capable of determining:

```text
What did the AI recommend?
What did the practitioner decide?
Did they differ?
Why did they differ, where required?
```

---

# 22. PRESCRIPTION PROTECTION

Prescription creation is practitioner-controlled.

Never allow the frontend to independently create a valid prescription without backend authorization.

Validate:

* Practitioner authorization
* Case association
* Prescription validity
* Medication data
* Dosage
* Frequency
* Duration
* Quantity
* Validity period

Do not allow expired prescriptions to be fulfilled.

Do not modify an issued prescription silently.

---

# 23. PHARMACY WORKFLOW PROTECTION

The pharmacy system must remain downstream of a valid practitioner-issued prescription.

Do not allow:

```text
Patient → arbitrary medicine → pharmacy
```

without the required prescription workflow.

Existing lifecycle:

```text
PENDING
→ SUBMITTED
→ FULFILLING
→ DELIVERED
→ CANCELLED
```

must remain consistent.

Never display fake fulfillment as real fulfillment.

Mock providers must be clearly separated from production integrations.

---

# 24. MOCK PROVIDER PROTECTION

Current mock systems exist for development.

Known mock interfaces include:

* Discovery
* Pharmacy fulfillment
* Emergency dispatch
* AI fallback
* Session initialization in the frontend

Do not accidentally represent mocked functionality as production functionality.

Never remove a production integration interface merely because the mock works.

Never hard-code mock data into production business logic.

Mock implementations must remain replaceable through their provider interfaces.

---

# 25. FRONTEND/BACKEND SOURCE OF TRUTH

The frontend MUST NOT become the authority for security or clinical business rules.

Frontend validation is for user experience.

Backend validation is authoritative.

Never trust frontend:

* Roles
* Permissions
* User IDs
* Practitioner IDs
* Prescription validity
* Case status
* Emergency status
* Clinical decisions
* Payment/order state
* Session ownership

---

# 26. STATE MANAGEMENT PROTECTION

Existing Zustand stores and application state must not be duplicated unnecessarily.

Before creating new state:

1. Search existing stores.
2. Determine whether the data already exists.
3. Reuse existing state where appropriate.
4. Extend the existing store rather than creating parallel state.

Avoid multiple sources of truth.

---

# 27. LOCALIZATION PROTECTION

Eucrasia supports:

```text
English
Tamil
```

Do not hard-code user-facing strings into components when the existing localization architecture supports them.

Do not remove translations.

Do not introduce English-only UI into a localized workflow without intentionally handling localization.

Do not alter translation keys unnecessarily.

---

# 28. FILE UPLOAD PROTECTION

Medical reports are sensitive files.

Existing PDF restrictions must remain enforced.

Current documented limit:

```text
PDF
Maximum size: 5 MB
```

Do not:

* Allow arbitrary executable uploads.
* Remove MIME/type validation.
* Remove size validation.
* Expose uploaded files publicly.
* Store medical documents in publicly accessible locations.
* Return internal filesystem paths to patients.

---

# 29. SECURITY HEADER PROTECTION

Existing security headers must not be removed merely because they interfere with a UI or integration.

Existing protections include:

```text
X-Content-Type-Options
X-Frame-Options
X-XSS-Protection
```

Any security-header change must be intentional and documented.

---

# 30. SECRET PROTECTION

Never place secrets in:

* Frontend source code
* Git
* Public configuration
* API responses
* Logs
* Client-side environment variables unless explicitly intended to be public

Examples:

```text
DATABASE_URL
SECRET_KEY
SESSION_SECRET
AI API KEYS
PHARMACY API KEYS
MAP API KEYS
AUTHENTICATION SECRETS
```

must remain server-side where applicable.

---

# 31. ENVIRONMENT PROTECTION

Do not silently modify `.env`, deployment configuration, or infrastructure configuration to make a feature work.

Before changing environment variables:

* Determine whether the variable already exists.
* Check all usages.
* Preserve existing values.
* Avoid renaming variables without updating every consumer.
* Never expose secret values in source control.

---

# 32. ERROR-HANDLING PROTECTION

Existing exception hierarchy must remain consistent.

Current documented mapping:

```text
AuthenticationError → 401
AuthorizationError → 403
NotFoundError → 404
ValidationError → 422
AIServiceError → 503
```

Do not replace meaningful business errors with generic 500 responses.

Do not expose stack traces, secrets, PII, or PHI to end users.

---

# 33. OBSERVABILITY PROTECTION

Logging must help diagnose failures without exposing sensitive data.

Never log:

* Passwords
* JWTs
* Session tokens
* API keys
* Patient medical information
* Unnecessary PII
* Full uploaded documents
* Sensitive prescription information

Use IDs or safe correlation identifiers where appropriate.

---

# 34. DEPENDENCY PROTECTION

Do not replace major dependencies simply because another library appears newer or easier.

Do not upgrade:

* FastAPI
* Next.js
* React
* SQLAlchemy
* asyncpg
* Pydantic
* Zustand
* Axios
* Tailwind
* AI SDKs

or other core dependencies unless the task requires it.

Dependency changes must consider compatibility across the entire application.

---

# 35. NO UNREQUESTED REFACTORING

If the request is:

```text
"Add X"
```

do not turn it into:

```text
"Rewrite X + refactor Y + migrate Z + reorganize the project."
```

Scope discipline is mandatory.

A cleaner implementation is not automatically a safer implementation.

---

# 36. NO DESTRUCTIVE "FIXES"

The following are forbidden as generic troubleshooting methods:

```text
Delete the database.
Reset the database.
Delete all users.
Delete existing cases.
Delete migrations.
Recreate the schema.
Remove authentication.
Disable validation.
Disable authorization.
Disable safety checks.
Replace real services with mocks.
Hard-code the desired result.
Comment out failing code.
Silently swallow exceptions.
```

These actions require explicit authorization and a documented reason.

---

# 37. NO SILENT FALLBACKS

Do not silently substitute:

* Mock data for real data
* Fake tracking for real tracking
* AI output for practitioner decisions
* Hard-coded locations for live discovery
* Client-side values for backend-authoritative values

If a fallback is used, the system must know that it is a fallback.

---

# 38. CONCURRENCY AND DUPLICATION PROTECTION

Prevent duplicate operations where the system requires uniqueness.

Examples:

* Duplicate consultations
* Duplicate prescriptions
* Duplicate medicine orders
* Duplicate case assignments
* Duplicate AI requests
* Duplicate payment/order requests
* Duplicate audit events

Use backend validation and appropriate database constraints/idempotency mechanisms.

Do not rely solely on button disabling in the frontend.

---

# 39. RACE CONDITION PROTECTION

Do not assume that frontend state represents the latest backend state.

For operations involving:

* Case assignment
* Case completion
* Prescription creation
* Order cancellation
* Status changes

the backend must validate the current state before applying the operation.

---

# 40. BACKWARD COMPATIBILITY

When adding functionality:

Prefer:

```text
Existing functionality
+
New functionality
```

instead of:

```text
Old functionality
→ replaced completely
```

unless replacement is explicitly requested.

Existing clients and workflows must remain functional where practical.

---

# 41. TESTING REQUIREMENT

Before declaring a task complete, verify the affected workflow.

At minimum:

1. Existing behavior still works.
2. New behavior works.
3. Authentication still works.
4. Authorization still works.
5. Relevant API contracts still work.
6. Relevant database operations work.
7. Error handling works.
8. Existing state transitions remain valid.
9. No unrelated functionality was changed.

For high-risk changes, test both:

```text
Happy path
Failure / edge cases
```

---

# 42. REGRESSION CHECK

Every modification must include a regression assessment.

Antigravity MUST ask internally:

```text
What existing functionality could this change affect?
```

Then inspect those dependencies before modifying the code.

Particular attention must be paid to:

* Authentication
* Patient sessions
* Practitioner dashboard
* Consultation lifecycle
* AI pipeline
* Safety Engine
* Emergency discovery
* Prescriptions
* Pharmacy
* Audit logging
* Database migrations
* Localization

---

# 43. CHANGE ISOLATION

When possible, make the smallest change that satisfies the request.

Prefer:

```text
One feature
→ minimum required files
→ minimum required logic changes
→ existing architecture preserved
```

Avoid:

```text
One feature
→ broad architectural rewrite
→ unrelated refactor
→ dependency changes
→ database redesign
```

---

# 44. DO NOT INVENT REQUIREMENTS

Do not infer that the user wants:

* A new authentication model
* A new database architecture
* A new framework
* A new AI provider
* A new UI system
* A new business workflow
* A new pricing model
* A new compliance claim
* A new external integration

unless the request or existing project specification requires it.

When information is missing, inspect the repository first.

If the information genuinely does not exist, state the missing dependency rather than inventing one.

---

# 45. DO NOT CHANGE PRODUCT DECISIONS

The following are product decisions and must not be silently changed:

* Patient session model
* Practitioner workflow
* AI's role
* Safety escalation model
* Prescription workflow
* Pharmacy workflow
* Emergency workflow
* Case lifecycle
* Data retention behavior
* Privacy model
* User roles
* Localization

Engineering implementation must serve the product design, not silently redesign it.

---

# 46. NO UI-ONLY IMPLEMENTATIONS FOR BACKEND RULES

Do not implement security, authorization, medical validation, prescription validation, case transitions, or order validation exclusively in the frontend.

If the rule matters to system integrity, enforce it on the backend.

Frontend controls are not security controls.

---

# 47. NO BACKEND-ONLY USER EXPERIENCE BREAKAGE

Conversely, do not change backend behavior without checking the frontend consumers.

Whenever an API changes, search for:

```text
axios calls
fetch calls
hooks
stores
components
pages
server actions
tests
```

that depend on it.

---

# 48. DO NOT REMOVE EXISTING SAFETY NETS

Existing safety mechanisms must remain unless explicitly replaced by an equivalent or stronger mechanism.

This includes:

* AI fallback
* Safety Engine
* Audit logging
* Authentication
* Authorization
* Input validation
* File validation
* State transition validation
* Prescription validation
* Provider timeout handling
* Provider cooldowns
* Data minimization

Never remove a safety mechanism simply because it makes development inconvenient.

---

# 49. SECURITY OVER CONVENIENCE

If there is a conflict between:

```text
Convenience
vs.
Security
```

do not weaken security merely to make the feature easier.

If a requested implementation creates a security issue, identify the issue and implement the safer architecture that still satisfies the functional requirement where possible.

---

# 50. CLINICAL SAFETY OVER AUTOMATION

If there is a conflict between:

```text
Automation
vs.
Clinical oversight
```

do not silently remove practitioner oversight.

AI can assist.

AI does not become the practitioner merely because someone gave it a sufficiently expensive API key.

---

# 51. PRODUCTION VS DEVELOPMENT DISTINCTION

Always distinguish:

```text
Development
Testing
Demo
Production
```

Do not allow development shortcuts to become production behavior accidentally.

Mock providers, hard-coded locations, fake tracking IDs, and deterministic AI responses must never be mistaken for production integrations.

---

# 52. CHANGE IMPACT ANALYSIS

Before making a significant change, identify:

```text
Files affected
APIs affected
Database entities affected
Frontend consumers affected
Backend consumers affected
Security implications
Privacy implications
Workflow/state implications
Testing requirements
```

For high-impact changes, document these internally before implementation.

---

# 53. STOP CONDITIONS

Antigravity MUST STOP implementation and reassess if the requested change would require:

* Deleting production-like data
* Bypassing authentication
* Bypassing authorization
* Removing safety checks
* Removing audit trails
* Breaking an existing API
* Destructively modifying the database
* Exposing PII/PHI
* Exposing secrets
* Making AI an autonomous clinical decision-maker
* Circumventing prescription validation
* Circumventing case lifecycle rules
* Removing existing critical functionality

Do not proceed silently.

---

# 54. REQUIRED PRE-EXECUTION CHECK

Before implementing ANY prompt, evaluate:

```text
[ ] What existing functionality does this request touch?
[ ] Does that functionality already exist?
[ ] What files implement it?
[ ] What APIs are involved?
[ ] What database entities are involved?
[ ] What authentication/authorization applies?
[ ] What safety mechanisms apply?
[ ] What privacy implications exist?
[ ] What existing workflows could regress?
[ ] Is this a modification or an accidental rewrite?
[ ] Am I changing anything unrelated?
[ ] Am I duplicating existing functionality?
[ ] Am I introducing a destructive change?
[ ] Am I turning a mock into a fake production claim?
[ ] Am I weakening any existing security control?
```

Only after this check should implementation begin.

---

# 55. REQUIRED POST-IMPLEMENTATION CHECK

After implementation:

```text
[ ] Requested feature works.
[ ] Existing feature still works.
[ ] Existing APIs remain functional.
[ ] Authentication remains functional.
[ ] Authorization remains enforced.
[ ] Database integrity remains intact.
[ ] State transitions remain valid.
[ ] Safety Engine remains active.
[ ] AI data minimization remains active.
[ ] Audit logging remains active.
[ ] No secrets were exposed.
[ ] No PII/PHI was unnecessarily exposed.
[ ] No unrelated files were modified unnecessarily.
[ ] No duplicate implementation was introduced.
[ ] No mock behavior was accidentally presented as production behavior.
[ ] Relevant tests/build/lint checks pass.
```

---

# 56. CHANGE REPORT REQUIREMENT

For every completed task, Antigravity should provide a concise implementation report containing:

```text
IMPLEMENTED
- What changed.

FILES CHANGED
- List of modified files.

FILES NOT CHANGED
- Important adjacent systems intentionally left untouched.

DEPENDENCIES
- APIs/database/services affected.

REGRESSION CHECK
- Existing behavior verified.

SECURITY CHECK
- Authentication/authorization/privacy impact.

DATA CHECK
- Database/data impact.

KNOWN LIMITATIONS
- Anything that remains mocked, incomplete, or dependent on external services.
```

Do not claim tests passed if they were not actually run.

Do not claim an integration works if it was not actually tested.

Do not claim compliance if compliance was not independently established.

---

# 57. ABSOLUTE FORBIDDEN ACTIONS

Unless explicitly authorized by the user, NEVER:

```text
DELETE THE DATABASE
DROP TABLES
DROP COLUMNS
DELETE USERS
DELETE PATIENT DATA
DELETE CONSULTATIONS
DELETE AUDIT LOGS
REMOVE AUTHENTICATION
REMOVE AUTHORIZATION
BYPASS RBAC
DISABLE SAFETY ENGINE
BYPASS DATA MINIMIZATION
EXPOSE API KEYS
EXPOSE JWTs
EXPOSE SESSION TOKENS
STORE PASSWORDS IN PLAINTEXT
MAKE AI THE FINAL CLINICAL DECISION MAKER
ALLOW AI TO ISSUE PRESCRIPTIONS AUTONOMOUSLY
BYPASS PRESCRIPTION VALIDATION
BYPASS CASE LIFECYCLE VALIDATION
REMOVE CLINICAL HISTORY
OVERWRITE IMMUTABLE NOTES
SILENTLY CHANGE API CONTRACTS
SILENTLY CHANGE DATABASE SEMANTICS
REPLACE WORKING FEATURES WITH MOCKS
PRESENT MOCK SERVICES AS REAL SERVICES
REMOVE LOCALIZATION
REMOVE ERROR HANDLING
REMOVE AUDITABILITY
DISABLE SECURITY HEADERS
COMMIT SECRETS
LOG PII/PHI
MAKE UNRELATED REFACTORING CHANGES
REWRITE THE APPLICATION TO "CLEAN IT UP"
```

---

# 58. FINAL OPERATING PRINCIPLE

Eucrasia is an interconnected healthcare platform.

Therefore:

> **Every prompt is a requested change to an existing system, not permission to recreate the system.**

Preserve first.

Inspect second.

Modify third.

Test fourth.

Report fifth.

The default behavior must always be:

```text
UNDERSTAND
→ INSPECT
→ IMPACT ANALYZE
→ MINIMAL CHANGE
→ TEST
→ REGRESSION CHECK
→ REPORT
```

Never:

```text
PROMPT
→ ASSUME
→ REWRITE
→ BREAK
→ DISCOVER THE DAMAGE LATER
```

That second workflow is forbidden.

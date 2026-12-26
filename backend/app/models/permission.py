"""
Permission definitions and role→permission mappings for the Eucrasia platform.

This module is the single source of truth for what each role is allowed to do.
All authorization checks in rbac.py resolve against these mappings.
"""
import enum
from typing import FrozenSet, Dict


class Permission(str, enum.Enum):
    # ── Patient Management ──
    PATIENTS_READ             = "patients.read"
    PATIENTS_MANAGE           = "patients.manage"

    # ── Practitioner Management ──
    PRACTITIONERS_READ        = "practitioners.read"
    PRACTITIONERS_MANAGE      = "practitioners.manage"
    PRACTITIONERS_CREATE      = "practitioners.create"
    PRACTITIONERS_SUSPEND     = "practitioners.suspend"
    PRACTITIONERS_VERIFY      = "practitioners.verify"

    # ── Delivery Partner Management ──
    DELIVERY_PARTNERS_READ    = "delivery_partners.read"
    DELIVERY_PARTNERS_MANAGE  = "delivery_partners.manage"
    DELIVERY_PARTNERS_CREATE  = "delivery_partners.create"
    DELIVERY_PARTNERS_SUSPEND = "delivery_partners.suspend"

    # ── Consultations & Cases ──
    CONSULTATIONS_READ        = "consultations.read"
    CASES_READ                = "cases.read"
    CASES_MANAGE              = "cases.manage"

    # ── Clinical (Read-Only for Admin) ──
    CLINICAL_NOTES_READ       = "clinical_notes.read"
    AI_ASSESSMENTS_READ       = "ai_assessments.read"
    SAFETY_EVENTS_READ        = "safety_events.read"

    # ── Prescriptions ──
    PRESCRIPTIONS_READ        = "prescriptions.read"
    PRESCRIPTIONS_MANAGE      = "prescriptions.manage"

    # ── Orders & Pharmacy ──
    ORDERS_READ               = "orders.read"
    ORDERS_MANAGE             = "orders.manage"
    PHARMACY_CONFIGURE        = "pharmacy.configure"

    # ── AI Infrastructure ──
    AI_READ                   = "ai.read"
    AI_CONFIGURE              = "ai.configure"

    # ── Safety & Emergency ──
    SAFETY_READ               = "safety.read"
    SAFETY_MANAGE             = "safety.manage"
    EMERGENCY_CONFIGURE       = "emergency.configure"

    # ── Discovery Infrastructure ──
    DISCOVERY_READ            = "discovery.read"
    DISCOVERY_CONFIGURE       = "discovery.configure"

    # ── System Administration ──
    SYSTEM_READ               = "system.read"
    SYSTEM_CONFIGURE          = "system.configure"
    FEATURE_FLAGS_MANAGE      = "feature_flags.manage"
    INTEGRATIONS_MANAGE       = "integrations.manage"

    # ── User & Role Management ──
    USERS_READ                = "users.read"
    USERS_MANAGE              = "users.manage"
    ROLES_MANAGE              = "roles.manage"

    # ── Audit & Security ──
    AUDIT_READ                = "audit.read"
    AUDIT_EXPORT              = "audit.export"
    SECURITY_EVENTS_READ      = "security_events.read"


# ── Role → Permission Mapping ──
# Frozen sets for immutability at runtime.

PRACTITIONER_PERMISSIONS: FrozenSet[Permission] = frozenset({
    Permission.CONSULTATIONS_READ,
    Permission.CASES_READ,
    Permission.CLINICAL_NOTES_READ,
    Permission.PRESCRIPTIONS_READ,
    Permission.AI_ASSESSMENTS_READ,
})

ADMIN_PERMISSIONS: FrozenSet[Permission] = PRACTITIONER_PERMISSIONS | frozenset({
    Permission.PRACTITIONERS_READ,
    Permission.PATIENTS_READ,
    Permission.CASES_MANAGE,
    Permission.PRESCRIPTIONS_MANAGE,
    Permission.ORDERS_READ,
    Permission.SAFETY_EVENTS_READ,
})

# Super Admin gets EVERY permission.
SUPER_ADMIN_PERMISSIONS: FrozenSet[Permission] = frozenset(Permission)

ROLE_PERMISSIONS: Dict[str, FrozenSet[Permission]] = {
    "practitioner": PRACTITIONER_PERMISSIONS,
    "admin": ADMIN_PERMISSIONS,
    "super_admin": SUPER_ADMIN_PERMISSIONS,
}

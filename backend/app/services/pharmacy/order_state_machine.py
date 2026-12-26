"""
Order State Machine - validates transitions between order states.
Invalid transitions are rejected with a clear error message.
"""
from fastapi import HTTPException
from app.models.medicine_order import OrderStatus

# Define the valid state transition graph
# Key = current state, Value = set of valid next states
VALID_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.ORDER_CREATED: {
        OrderStatus.PHARMACY_SEARCHING,
        OrderStatus.CANCELLED,
        OrderStatus.FAILED,
    },
    OrderStatus.PHARMACY_SEARCHING: {
        OrderStatus.PHARMACY_SELECTED,
        OrderStatus.CANCELLED,
        OrderStatus.FAILED,
    },
    OrderStatus.PHARMACY_SELECTED: {
        OrderStatus.AWAITING_PHARMACY_CONFIRMATION,
        OrderStatus.PHARMACY_SEARCHING,  # fallback to another pharmacy
        OrderStatus.CANCELLED,
        OrderStatus.FAILED,
    },
    OrderStatus.AWAITING_PHARMACY_CONFIRMATION: {
        OrderStatus.PHARMACY_CONFIRMED,
        OrderStatus.PHARMACY_SEARCHING,  # pharmacy declined, search again
        OrderStatus.CANCELLED,
        OrderStatus.FAILED,
    },
    OrderStatus.PHARMACY_CONFIRMED: {
        OrderStatus.DELIVERY_PARTNER_SEARCHING,
        OrderStatus.CANCELLED,
        OrderStatus.FAILED,
    },
    OrderStatus.DELIVERY_PARTNER_SEARCHING: {
        OrderStatus.DELIVERY_ASSIGNED,
        OrderStatus.CANCELLED,
        OrderStatus.FAILED,
    },
    OrderStatus.DELIVERY_ASSIGNED: {
        OrderStatus.PARTNER_EN_ROUTE_TO_PHARMACY,
        OrderStatus.DELIVERY_PARTNER_SEARCHING,  # partner declined
        OrderStatus.CANCELLED,
        OrderStatus.FAILED,
    },
    OrderStatus.PARTNER_EN_ROUTE_TO_PHARMACY: {
        OrderStatus.ARRIVED_AT_PHARMACY,
        OrderStatus.CANCELLED,
        OrderStatus.FAILED,
    },
    OrderStatus.ARRIVED_AT_PHARMACY: {
        OrderStatus.PICKUP_VERIFICATION,
        OrderStatus.CANCELLED,
        OrderStatus.FAILED,
    },
    OrderStatus.PICKUP_VERIFICATION: {
        OrderStatus.MEDICINE_COLLECTED,
        OrderStatus.FAILED,
    },
    OrderStatus.MEDICINE_COLLECTED: {
        OrderStatus.PARTNER_EN_ROUTE_TO_PATIENT,
        OrderStatus.FAILED,
    },
    OrderStatus.PARTNER_EN_ROUTE_TO_PATIENT: {
        OrderStatus.ARRIVED_AT_PATIENT,
        OrderStatus.FAILED,
    },
    OrderStatus.ARRIVED_AT_PATIENT: {
        OrderStatus.DELIVERY_VERIFICATION,
        OrderStatus.FAILED,
    },
    OrderStatus.DELIVERY_VERIFICATION: {
        OrderStatus.DELIVERED,
        OrderStatus.FAILED,
    },
    # Terminal states - no transitions out
    OrderStatus.DELIVERED: set(),
    OrderStatus.CANCELLED: set(),
    OrderStatus.FAILED: set(),

    # Legacy status support
    OrderStatus.PENDING: {OrderStatus.ORDER_CREATED, OrderStatus.CANCELLED, OrderStatus.FAILED},
    OrderStatus.PROCESSING: {OrderStatus.PHARMACY_SEARCHING, OrderStatus.CANCELLED, OrderStatus.FAILED},
    OrderStatus.FULFILLING: {OrderStatus.DELIVERY_PARTNER_SEARCHING, OrderStatus.CANCELLED, OrderStatus.FAILED},
    OrderStatus.PACKED: {OrderStatus.PARTNER_EN_ROUTE_TO_PHARMACY, OrderStatus.CANCELLED, OrderStatus.FAILED},
    OrderStatus.DISPATCHED: {OrderStatus.PARTNER_EN_ROUTE_TO_PATIENT, OrderStatus.DELIVERED, OrderStatus.FAILED},
    OrderStatus.UNAVAILABLE: set(),
}


def validate_transition(current: OrderStatus, target: OrderStatus) -> bool:
    """Check if a state transition is valid. Returns True if valid."""
    valid_targets = VALID_TRANSITIONS.get(current, set())
    return target in valid_targets


def assert_transition(current: OrderStatus, target: OrderStatus) -> None:
    """Assert a state transition is valid. Raises HTTPException(400) if not."""
    if not validate_transition(current, target):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid order state transition: {current.value} → {target.value}. "
                   f"Valid transitions from {current.value}: {', '.join(s.value for s in VALID_TRANSITIONS.get(current, set())) or 'none (terminal state)'}"
        )


def get_cancellable_states() -> set[OrderStatus]:
    """Return the set of states from which an order can be cancelled."""
    return {
        state for state, targets in VALID_TRANSITIONS.items()
        if OrderStatus.CANCELLED in targets
    }


from dataclasses import dataclass


ALLOWED_TENANTS = frozenset({
    "hotel_tokyo",
    "hotel_osaka",
})


class TenantAccessDenied(Exception):
    """Raised when tenant authorization fails."""


@dataclass(frozen=True)
class TenantContext:
    tenant_id: str


def authorize_tenant(
    context: TenantContext,
    requested_tenant_id: str,
) -> str:
    """Authorize access to the requested hotel."""

    if not isinstance(context, TenantContext):
        raise TenantAccessDenied("Missing trusted tenant context.")

    if (
        not isinstance(context.tenant_id, str)
        or context.tenant_id not in ALLOWED_TENANTS
    ):
        raise TenantAccessDenied("Unknown tenant.")

    if (
        not isinstance(requested_tenant_id, str)
        or requested_tenant_id != context.tenant_id
    ):
        raise TenantAccessDenied("Cross-tenant access denied.")

    return context.tenant_id

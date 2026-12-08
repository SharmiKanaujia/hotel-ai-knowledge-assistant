
import pytest

from integrations.tenant_security import (
    TenantContext,
    TenantAccessDenied,
    authorize_tenant,
)


def test_tokyo_can_access_tokyo():
    context = TenantContext(tenant_id="hotel_tokyo")

    assert authorize_tenant(
        context,
        "hotel_tokyo",
    ) == "hotel_tokyo"


def test_osaka_can_access_osaka():
    context = TenantContext(tenant_id="hotel_osaka")

    assert authorize_tenant(
        context,
        "hotel_osaka",
    ) == "hotel_osaka"


def test_tokyo_cannot_access_osaka():
    context = TenantContext(tenant_id="hotel_tokyo")

    with pytest.raises(TenantAccessDenied):
        authorize_tenant(
            context,
            "hotel_osaka",
        )


def test_osaka_cannot_access_tokyo():
    context = TenantContext(tenant_id="hotel_osaka")

    with pytest.raises(TenantAccessDenied):
        authorize_tenant(
            context,
            "hotel_tokyo",
        )


@pytest.mark.parametrize(
    "tenant_id",
    ["unknown_hotel", "", "../hotel_tokyo", None],
)
def test_unknown_tenant_rejected(tenant_id):
    context = TenantContext(tenant_id=tenant_id)

    with pytest.raises(TenantAccessDenied):
        authorize_tenant(
            context,
            tenant_id,
        )


def test_missing_context_rejected():
    with pytest.raises(TenantAccessDenied):
        authorize_tenant(
            None,
            "hotel_tokyo",
        )

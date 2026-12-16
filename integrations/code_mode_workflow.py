
from integrations.code_mode import execute_code_mode_plan
from integrations.code_mode_planner import generate_code_mode_plan
from integrations.tenant_security import (
    TenantContext,
    authorize_tenant,
)


async def run_code_mode_question(
    question: str,
    bedrock_client,
    tenant_context: TenantContext,
) -> dict:
    """Generate and execute an authorized Code Mode plan."""

    # Reject missing tenant identity before contacting Bedrock.
    if tenant_context is None:
        raise ValueError("Tenant context is required")

    # Check authorization before any AI or MCP operation.
    authorize_tenant(
        tenant_context,
        tenant_context.tenant_id,
    )

    # The model may propose operations but cannot execute them.
    plan = generate_code_mode_plan(
        question,
        bedrock_client,
    )

    # Execute only validated operations for this tenant.
    results = await execute_code_mode_plan(
        plan.model_dump(),
        tenant_context,
    )

    return {
        "plan": plan.model_dump(),
        "results": results,
    }

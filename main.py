import os
import json
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, StringConstraints

from integrations.tenant_security import (
    TenantContext,
    TenantAccessDenied,
    authorize_tenant,
)

from rag.llm import generate_answer

app = FastAPI(title="Hotel AI Knowledge Assistant")

@app.get("/chat")
def chat_page():
    chat_file = Path(__file__).resolve().parent / "static" / "chat.html"
    return FileResponse(chat_file)



class QuestionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=500,
        ),
    ]

# Load our fictional hotel knowledge
faq_path = Path(__file__).with_name("hotel_faq.json")

with faq_path.open("r", encoding="utf-8") as file:
    hotel_faq = json.load(file)



@app.get("/chat/config")
def chat_config():
    live_enabled = (
        os.getenv("ENABLE_LIVE_RAG", "false").lower()
        == "true"
    )

    demo_enabled = (
        os.getenv("ENABLE_DEMO_RAG", "false").lower()
        == "true"
    )

    return {
        "live_rag_enabled": live_enabled,
        "demo_rag_enabled": demo_enabled
    }



@app.get("/")
def home():
    return {"message": "Welcome to Hotel AI Assistant!"}


@app.post("/ask")
def ask_question(request: QuestionRequest):
    question = request.question.lower()

    for faq in hotel_faq:
        for keyword in faq["keywords"]:
            if keyword in question:
                return {
                    "question": request.question,
                    "answer": faq["answer"],
                    "source": faq["id"]
                }

    return {
        "question": request.question,
        "answer": "I could not find that information.",
        "source": None
    }


@app.post("/ask/rag")
def ask_rag_question(request: QuestionRequest):
    if os.getenv(
        "ENABLE_LIVE_RAG", "false"
    ).lower() != "true":
        raise HTTPException(
            status_code=503,
            detail="Live AI mode is disabled.",
        )

    configured_tenant = os.getenv("HOTEL_TENANT_ID")

    try:
        tenant_context = TenantContext(
            tenant_id=configured_tenant
        )

        authorized_tenant = authorize_tenant(
            tenant_context,
            tenant_context.tenant_id,
        )
    except TenantAccessDenied:
        raise HTTPException(
            status_code=503,
            detail="Hotel tenant is not configured.",
        ) from None

    return generate_answer(
        request.question,
        tenant_id=authorized_tenant,
    )





@app.post("/ask/rag/demo")
def ask_rag_demo(request: QuestionRequest):

    # Keep simulated answers disabled by default
    if os.getenv("ENABLE_DEMO_RAG", "false").lower() != "true":
        raise HTTPException(
            status_code=404,
            detail="Demo AI mode is unavailable."
        )

    question = request.question.lower()


    # Simulate a retrieved hotel document
    if "park" in question or "car" in question:
        return {
            "question": request.question,
            "answer": "Parking is available.",
            "sources": ["parking.md"]
        }

    # Simulate an unknown answer
    return {
        "question": request.question,
        "answer": "I could not find that information.",
        "sources": []
    }



@app.post("/ask/tools")
def ask_with_tools(request: QuestionRequest):
    # MCP is disabled unless explicitly enabled.
    if os.getenv("ENABLE_MCP_TOOLS", "false").lower() != "true":
        raise HTTPException(
            status_code=503,
            detail="MCP tool mode is disabled."
        )

    # Tenant identity comes from server configuration,
    # never from the user request or AI tool arguments.
    configured_tenant = os.getenv("HOTEL_TENANT_ID")

    try:
        tenant_context = TenantContext(
            tenant_id=configured_tenant
        )
        authorize_tenant(
            tenant_context,
            tenant_context.tenant_id,
        )
    except TenantAccessDenied:
        raise HTTPException(
            status_code=503,
            detail="Hotel tenant is not configured.",
        ) from None

    import asyncio
    import boto3

    from integrations.bedrock_mcp import answer_with_tools

    try:
        # Create the AWS client exactly once.
        client = boto3.client(
            "bedrock-runtime",
            region_name=os.getenv(
                "AWS_REGION", "ap-southeast-2"
            ),
        )

        # Execute the Bedrock + MCP workflow.
        result = asyncio.run(
            answer_with_tools(
                request.question,
                client,
                tenant_context=tenant_context,
            )
        )

    except Exception:
        # Do not expose internal AWS/MCP errors to guests.
        raise HTTPException(
            status_code=502,
            detail="AI tool service is temporarily unavailable."
        ) from None

    return {
        "question": request.question,
        "answer": result["answer"],
        "tool_used": result["tool_used"],
        "tool_data": result.get("tool_data"),
        "demo_data": result["tool_used"] is not None,
        "disclaimer": (
            "Room availability and prices are fictional demo data."
            if result["tool_used"] is not None
            else None
        ),
    }


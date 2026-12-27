
from pathlib import Path
import re

# Existing knowledge directory
KNOWLEDGE_DIR = (
    Path(__file__).resolve().parent.parent / "knowledge"
)

TENANT_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]+$")


def load_documents(tenant_id: str | None = None):
    """Load hotel knowledge from the selected tenant.

    tenant_id=None preserves legacy single-hotel behavior.
    Tenant-aware calls load only that tenant's documents.
    """

    if tenant_id is None:
        # Existing behavior for legacy callers.
        directory = KNOWLEDGE_DIR

    else:
        if (
            not isinstance(tenant_id, str)
            or not tenant_id
            or not TENANT_ID_PATTERN.fullmatch(tenant_id)
        ):
            raise ValueError("Invalid tenant ID")

        directory = (
            KNOWLEDGE_DIR / "tenants" / tenant_id
        )

        # No fallback to shared documents for unknown tenants.
        if not directory.is_dir():
            return []

    documents = []

    for file_path in sorted(directory.glob("*.md")):
        # Do not follow symbolic links outside the tenant folder.
        if not file_path.resolve().is_relative_to(
            directory.resolve()
        ):
            continue

        content = file_path.read_text(encoding="utf-8")

        documents.append({
            "source": file_path.name,
            "content": content,
        })

    return documents


if __name__ == "__main__":
    for document in load_documents():
        print(f"Source: {document['source']}")
        print(document["content"])

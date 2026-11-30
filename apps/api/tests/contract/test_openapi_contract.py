from pathlib import Path

import pytest

from researchos.scripts.export_openapi import build_openapi_document, render_openapi_document

pytestmark = pytest.mark.contract

COMMITTED_DOCUMENT = Path(__file__).resolve().parents[4] / "packages/shared-types/openapi.json"


def test_committed_openapi_document_matches_the_application() -> None:
    assert COMMITTED_DOCUMENT.read_text(encoding="utf-8") == render_openapi_document()


def test_health_endpoints_are_published() -> None:
    paths = build_openapi_document()["paths"]

    assert set(paths) == {"/healthz", "/readyz"}


def test_readiness_documents_both_outcomes() -> None:
    responses = build_openapi_document()["paths"]["/readyz"]["get"]["responses"]

    assert {"200", "503", "500"} <= set(responses)


def test_problem_details_schema_is_published() -> None:
    schemas = build_openapi_document()["components"]["schemas"]

    assert {"ProblemDetails", "ReadinessResponse", "LivenessResponse"} <= set(schemas)
    assert {"code", "status", "title", "type"} <= set(schemas["ProblemDetails"]["required"])

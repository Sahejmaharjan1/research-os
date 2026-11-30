import pytest

from researchos.core.middleware import resolve_request_id

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("candidate", ["abcdef12", "req-2026.11_30-abcdef", "A" * 64])
def test_accepts_well_formed_request_ids(candidate: str) -> None:
    assert resolve_request_id(candidate) == candidate


@pytest.mark.parametrize(
    "candidate",
    [
        None,
        "",
        "short",
        "A" * 65,
        "has space in it",
        "line\r\nbreak-injection",
        "<script>alert(1)</script>",
        "unicodé-identifier",
    ],
)
def test_replaces_missing_or_unsafe_request_ids(candidate: str | None) -> None:
    resolved = resolve_request_id(candidate)

    assert resolved != candidate
    assert len(resolved) == 32
    assert resolved.isalnum()


def test_generated_request_ids_are_unique() -> None:
    assert resolve_request_id(None) != resolve_request_id(None)

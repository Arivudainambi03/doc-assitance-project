import pytest

from retrieval import SimulatedRetriever


@pytest.fixture
def retriever():
    return SimulatedRetriever()


def ids(chunks):
    return {c.doc_id for c in chunks}


def test_loads_five_sample_documents(retriever):
    assert set(retriever.documents) == {"INV-001", "INV-002", "INV-003", "CON-001", "CLM-001"}


def test_get_document_by_id(retriever):
    assert retriever.get_document_by_id("INV-002") is not None
    assert retriever.get_document_by_id("MISSING") is None


def test_retrieve_by_type(retriever):
    assert ids(retriever.retrieve_by_type("invoice")) == {"INV-001", "INV-002", "INV-003"}
    assert ids(retriever.retrieve_by_type("claim")) == {"CLM-001"}


def test_amount_range_excludes_documents_without_amount(retriever):
    assert ids(retriever.retrieve_by_amount_range(min_amount=50000)) == {"INV-002", "INV-003", "CON-001"}
    assert ids(retriever.retrieve_by_amount_range(max_amount=50000)) == {"CLM-001"}


def test_exact_amount(retriever):
    assert ids(retriever.retrieve_by_exact_amount(69300)) == {"INV-002"}


def test_statistics(retriever):
    stats = retriever.get_statistics()
    assert stats["total_documents"] == 5
    assert stats["documents_with_amounts"] == 4
    assert stats["total_amount"] == 466250.0
    assert stats["document_types"] == {"invoice": 3, "contract": 1, "claim": 1}

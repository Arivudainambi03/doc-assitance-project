import json

import pytest

from retrieval import SimulatedRetriever
from tools import ToolLogger, get_all_tools


@pytest.fixture
def toolbox(tmp_path):
    logger = ToolLogger(logs_dir=str(tmp_path))
    tools = {t.name: t for t in get_all_tools(SimulatedRetriever(), logger)}
    return tools, logger


@pytest.mark.parametrize(
    "expression, expected",
    [
        ("2 + 3", "5"),
        ("0.15 * 180000", "27000.0"),
        ("-(4 - 6) * 3", "6"),
        ("69300 + 214500", "283800"),
    ],
)
def test_calculator_evaluates_arithmetic(toolbox, expression, expected):
    tools, _ = toolbox
    assert tools["calculator"].invoke({"expression": expression}) == expected


@pytest.mark.parametrize(
    "expression",
    [
        "round(2.5)",
        "__import__('os').system('echo hi')",
        "abs(-1)",
        "x + 1",
        "'a' * 3",
        "2 ** 3",
        "1 / 0",
        "",
        "1 + " * 100 + "1",
    ],
)
def test_calculator_rejects_unsafe_or_invalid_input(toolbox, expression):
    tools, _ = toolbox
    assert tools["calculator"].invoke({"expression": expression}).startswith("Calculation error")


def test_document_reader(toolbox):
    tools, _ = toolbox
    assert "Net 30 days" in tools["document_reader"].invoke({"doc_id": "INV-001"})
    assert "not found" in tools["document_reader"].invoke({"doc_id": "NOPE-1"})


def test_amount_arguments_route_keyword_search_to_amount_search(toolbox):
    tools, _ = toolbox
    result = tools["document_search"].invoke(
        {"query": "amounts over $50000", "search_type": "keyword", "comparison": "over", "amount": 50000}
    )
    assert "Found 3 document(s)" in result
    for doc_id in ("INV-002", "INV-003", "CON-001"):
        assert doc_id in result


def test_document_search_by_type(toolbox):
    tools, _ = toolbox
    result = tools["document_search"].invoke(
        {"query": "insurance claims", "search_type": "type", "doc_type": "claim"}
    )
    assert "CLM-001" in result


def test_tool_use_is_logged_to_disk(toolbox):
    tools, logger = toolbox
    tools["calculator"].invoke({"expression": "1 + 1"})
    tools["document_reader"].invoke({"doc_id": "CON-001"})

    with open(logger.log_file) as f:
        saved = json.load(f)
    assert [e["tool_name"] for e in saved] == ["calculator", "document_reader"]

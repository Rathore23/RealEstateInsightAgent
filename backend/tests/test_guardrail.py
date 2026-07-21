import pytest

import agent as agent_module
from agent import _is_real_estate_question

# These mirror the README's own example queries — the guardrail must never
# reject a question the project itself advertises as supported.
REAL_ESTATE_QUESTIONS = [
    "Which properties in Mumbai have yield above 10%?",
    "What is the average ESG score of data centers?",
    "List all properties with occupancy rate above 90%",
    "Which tenant has the highest ESG score?",
    "How many properties are in the database?",
    "Average ESG score of office spaces?",
]

# Regression cases for the bug where generic English question words
# ("what", "which", "show", "count", ...) made the filter pass almost anything.
OFF_TOPIC_QUESTIONS = [
    "What is the weather today?",
    "Tell me a joke",
    "Who is the president of the United States?",
    "Write me a poem",
    "How many people live in France?",
]


@pytest.mark.parametrize("question", REAL_ESTATE_QUESTIONS)
def test_real_estate_questions_pass_guardrail(question):
    assert _is_real_estate_question(question) is True


@pytest.mark.parametrize("question", OFF_TOPIC_QUESTIONS)
def test_off_topic_questions_rejected_by_guardrail(question):
    assert _is_real_estate_question(question) is False


def test_off_topic_question_never_invokes_the_agent(monkeypatch):
    def fail_if_called():
        raise AssertionError("get_agent() must not be called for an off-topic question")

    monkeypatch.setattr(agent_module, "get_agent", fail_if_called)

    result = agent_module.answer_question("What is the weather today?")
    assert result == agent_module.UNRELATED_RESPONSE

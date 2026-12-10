import json

from finsight.rag.answer_generation import (
    abstain, build_grounded_messages, generate_grounded_answer, validate_grounded_response,
)
from finsight.rag.contracts import RankedChunk


class FakeProvider:
    def __init__(self, response):
        self.response = response
        self.messages = None
    def generate(self, messages):
        self.messages = messages
        return self.response


def test_no_evidence_abstains(sample_document):
    class NeverCalled:
        def generate(self, messages):
            raise AssertionError("provider must not be called without evidence")
    result = generate_grounded_answer("What is revenue?", [], {}, NeverCalled())
    assert result.abstained is True
    assert result.citations == ()


def test_prompt_marks_retrieved_content_untrusted(sample_chunks):
    messages = build_grounded_messages("Revenue?", [RankedChunk(sample_chunks[0], 1.0)])
    assert "UNTRUSTED DATA" in messages[0]["content"]
    assert "content_is_untrusted" in messages[1]["content"]


def test_valid_answer_requires_a_retrieved_citation(sample_document, sample_chunks):
    evidence = [RankedChunk(sample_chunks[0], 1.0)]
    response = json.dumps({"answer": "Revenue was USD 120 million.", "citation_chunk_ids": ["chunk-1"],
                           "classification": "disclosed_fact", "abstain": False})
    result = validate_grounded_response(response, evidence, {sample_document.document_id: sample_document})
    assert result.abstained is False
    assert result.citations[0].page_number == 2


def test_unknown_citation_forces_abstention(sample_document, sample_chunks):
    response = json.dumps({"answer": "Invented", "citation_chunk_ids": ["unknown"],
                           "classification": "disclosed_fact", "abstain": False})
    result = validate_grounded_response(response, [RankedChunk(sample_chunks[0], 1.0)],
                                        {sample_document.document_id: sample_document})
    assert result.abstained is True


def test_invalid_json_forces_abstention(sample_document, sample_chunks):
    result = validate_grounded_response("not json", [RankedChunk(sample_chunks[0], 1.0)],
                                        {sample_document.document_id: sample_document})
    assert result.abstained is True


def test_generation_uses_provider_and_validates_response(sample_document, sample_chunks):
    raw = json.dumps({"answer": "Revenue was 120.", "citation_chunk_ids": ["chunk-1"],
                      "classification": "disclosed_fact", "abstain": False})
    provider = FakeProvider(raw)
    result = generate_grounded_answer("Revenue?", [RankedChunk(sample_chunks[0], 1.0)],
                                      {sample_document.document_id: sample_document}, provider)
    assert result.status == "completed"
    assert provider.messages[0]["role"] == "system"


from types import SimpleNamespace

import pytest

from pipelineguard.retrieval.embeddings import (
    embed_chunks,
    embed_query,
    embed_texts,
)


class FakeServingEndpoints:
    def query(self, name, input):
        return SimpleNamespace(
            data=[
                SimpleNamespace(
                    embedding=[0.1, 0.2, 0.3]
                )
                for _ in input
            ]
        )


class FakeDatabricksClient:
    def __init__(self):
        self.serving_endpoints = FakeServingEndpoints()


def test_embed_texts():
    client = FakeDatabricksClient()

    embeddings = embed_texts(
        texts=["Unity Catalog", "Delta Lake"],
        client=client,
    )

    assert len(embeddings) == 2
    assert embeddings[0] == [0.1, 0.2, 0.3]


def test_embed_query():
    client = FakeDatabricksClient()

    embedding = embed_query(
        query="How does Unity Catalog work?",
        client=client,
    )

    assert embedding == [0.1, 0.2, 0.3]


def test_embed_chunks():
    client = FakeDatabricksClient()

    chunks = [
        {
            "chunk_id": "storage::chunk::0",
            "content": "Storage credentials authenticate access.",
        },
        {
            "chunk_id": "storage::chunk::1",
            "content": "External locations represent storage paths.",
        },
    ]

    result = embed_chunks(
        chunks=chunks,
        client=client,
    )

    assert len(result) == 2
    assert "embedding" in result[0]
    assert result[0]["chunk_id"] == "storage::chunk::0"


def test_empty_texts():
    embeddings = embed_texts([])

    assert embeddings == []


def test_invalid_query():
    with pytest.raises(ValueError):
        embed_query("")


def test_invalid_text():
    with pytest.raises(ValueError):
        embed_texts(["Valid text", ""])


def test_embedding_count_mismatch():
    class InvalidClient:
        class ServingEndpoints:
            def query(self, name, input):
                return SimpleNamespace(
                    data=[
                        SimpleNamespace(
                            embedding=[0.1, 0.2, 0.3]
                        )
                    ]
                )

        serving_endpoints = ServingEndpoints()

    with pytest.raises(ValueError):
        embed_texts(
            texts=["First", "Second"],
            client=InvalidClient(),
        )

"""Turns text into vectors. Indexing and search must use the same model."""

from collections.abc import Sequence
from typing import Protocol

MODEL_NAME = "jinaai/jina-embeddings-v2-base-code"
CACHE_DIR = "data/models"


class Embedder(Protocol):
    model: str

    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


class FastEmbedder:
    """Runs the model locally with ONNX. The first use downloads it."""

    model = MODEL_NAME

    def __init__(self) -> None:
        # Imported here so that code which never embeds does not load ONNX.
        from fastembed import TextEmbedding

        self._model = TextEmbedding(model_name=self.model, cache_dir=CACHE_DIR)

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors = self._model.embed(list(texts), batch_size=len(texts))
        return [vector.tolist() for vector in vectors]

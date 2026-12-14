import numpy as np


class SemanticEmbedder:
    """Optional dense embeddings (finds matches by meaning, not just shared words)."""

    def __init__(self, model_name: str):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as e:
            raise RuntimeError(
                "PAGEWISE_EMBEDDINGS=semantic needs: pip install sentence-transformers"
            ) from e
        self.model = SentenceTransformer(model_name)

    def encode(self, texts: list[str]) -> np.ndarray:
        vecs = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return np.asarray(vecs, dtype=np.float32)

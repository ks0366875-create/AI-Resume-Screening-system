from __future__ import annotations

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

try:
    from sentence_transformers import SentenceTransformer
    MODEL_NAME = "all-MiniLM-L6-v2"
    TRANSFORMER_MODEL = SentenceTransformer(MODEL_NAME)
except ImportError:
    TRANSFORMER_MODEL = None


def embed_texts(texts: list[str]) -> np.ndarray:
    if TRANSFORMER_MODEL is not None:
        return TRANSFORMER_MODEL.encode(texts, convert_to_numpy=True, show_progress_bar=False)

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", min_df=1)
    return vectorizer.fit_transform(texts).toarray()


def semantic_similarity(a: list[float], b: list[float]) -> float:
    a_array = np.asarray(a).reshape(1, -1)
    b_array = np.asarray(b).reshape(1, -1)
    if a_array.size == 0 or b_array.size == 0:
        return 0.0
    return float(cosine_similarity(a_array, b_array)[0][0])

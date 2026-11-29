"""Semantic Embedding Service using sentence-transformers/all-MiniLM-L6-v2.

Features:
- Lazy singleton model initialization.
- Reuses loaded model across all CV screenings.
- Computes dense vector embeddings for Job Description, Resume Text, Skills, and Projects.
- Calculates normalized cosine similarity (0.0 to 100.0).
- Robust fallback to TF-IDF if model initialization fails or in resource-constrained environments.
"""
from typing import List, Optional, Union
import numpy as np

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger("embedding_service")

# Singleton instance of the sentence-transformers model
_embedding_model = None
_model_init_failed = False


def get_embedding_model():
    """Lazily load and cache the sentence-transformers model."""
    global _embedding_model, _model_init_failed
    if _model_init_failed:
        return None

    if _embedding_model is None:
        try:
            from sentence_transformers import SentenceTransformer
            model_name = settings.EMBEDDING_MODEL_NAME or "sentence-transformers/all-MiniLM-L6-v2"
            logger.info(f"Loading SentenceTransformer embedding model: {model_name}...")
            _embedding_model = SentenceTransformer(model_name)
            logger.info("SentenceTransformer model loaded and cached successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize SentenceTransformer ({e}). Falling back to TF-IDF matching.")
            _model_init_failed = True
            _embedding_model = None
    return _embedding_model


def compute_cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """Compute normalized cosine similarity between two 1D or 2D vectors in 0-100 range."""
    if vec_a is None or vec_b is None:
        return 0.0

    a = np.asarray(vec_a, dtype=np.float32).flatten()
    b = np.asarray(vec_b, dtype=np.float32).flatten()

    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)

    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0

    dot = float(np.dot(a, b))
    sim = dot / (norm_a * norm_b)
    # Clamp cosine similarity from [0.0, 1.0], then scale to 0-100
    normalized_score = max(0.0, min(1.0, float(sim))) * 100.0
    return round(float(normalized_score), 2)


def get_text_embedding(text: str) -> Optional[np.ndarray]:
    """Generate normalized embedding vector for arbitrary text string."""
    if not text or not text.strip():
        return None

    model = get_embedding_model()
    if model is not None:
        try:
            embedding = model.encode(text.strip(), normalize_embeddings=True)
            return embedding
        except Exception as e:
            logger.warning(f"Embedding generation failed: {e}")
            return None
    return None


def calculate_semantic_relevance(
    jd_text: str,
    candidate_text: str,
    candidate_skills: Optional[List[str]] = None,
    candidate_projects: Optional[List[Union[str, dict]]] = None,
) -> float:
    """
    Calculate semantic relevance score (0-100) between candidate and Job Description.
    Combines:
    1. Overall resume semantic similarity with JD.
    2. Candidate projects semantic alignment with JD.
    3. Candidate skills semantic alignment with JD.
    """
    if not jd_text or not candidate_text:
        return 0.0

    model = get_embedding_model()

    # 1. Fallback to TF-IDF if SentenceTransformer is unavailable
    if model is None:
        return _fallback_tfidf_similarity(jd_text, candidate_text)

    try:
        # Compute JD embedding
        jd_emb = model.encode(jd_text[:3000].strip(), normalize_embeddings=True)

        # Candidate overall text embedding
        resume_emb = model.encode(candidate_text[:4000].strip(), normalize_embeddings=True)
        overall_sim = compute_cosine_similarity(jd_emb, resume_emb)

        # Candidate projects embedding
        projects_sim = overall_sim
        if candidate_projects:
            proj_strings = []
            for p in candidate_projects:
                if isinstance(p, dict):
                    desc = p.get("description") or p.get("title_or_detail") or p.get("title") or ""
                    proj_strings.append(desc)
                elif isinstance(p, str):
                    proj_strings.append(p)
            combined_proj = " ".join(proj_strings).strip()
            if combined_proj:
                proj_emb = model.encode(combined_proj[:2000], normalize_embeddings=True)
                projects_sim = compute_cosine_similarity(jd_emb, proj_emb)

        # Candidate skills embedding
        skills_sim = overall_sim
        if candidate_skills:
            skills_str = ", ".join(candidate_skills)
            skills_emb = model.encode(skills_str, normalize_embeddings=True)
            skills_sim = compute_cosine_similarity(jd_emb, skills_emb)

        # Weighted composite semantic score
        # Overall Text: 50%, Skills semantic match: 30%, Projects alignment: 20%
        composite = (overall_sim * 0.50) + (skills_sim * 0.30) + (projects_sim * 0.20)
        return round(float(max(0.0, min(100.0, composite))), 1)

    except Exception as e:
        logger.error(f"Error computing semantic relevance with embeddings: {e}")
        return _fallback_tfidf_similarity(jd_text, candidate_text)


def _fallback_tfidf_similarity(text_a: str, text_b: str) -> float:
    """Fallback lexical similarity using TF-IDF when neural embeddings are unavailable."""
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        tfidf = vectorizer.fit_transform([text_a, text_b])
        sim = float(cosine_similarity(tfidf[0:1], tfidf[1:2])[0][0])
        # Scale 0.0 - 1.0 to 0.0 - 100.0
        return round(float(max(0.0, min(100.0, sim * 100.0))), 1)
    except Exception as e:
        logger.warning(f"TF-IDF fallback failed: {e}")
        return 0.0


class EmbeddingService:
    """Wrapper class providing object-oriented interface for embedding operations."""

    def get_model(self):
        return get_embedding_model()

    def get_embedding(self, text: str) -> Optional[np.ndarray]:
        return get_text_embedding(text)

    def compute_similarity(self, text_a: str, text_b: str) -> float:
        emb_a = get_text_embedding(text_a)
        emb_b = get_text_embedding(text_b)
        if emb_a is None or emb_b is None:
            return 0.0
        return compute_cosine_similarity(emb_a, emb_b)

    def calculate_relevance(self, jd_text: str, candidate_text: str, **kwargs) -> float:
        return calculate_semantic_relevance(jd_text, candidate_text, **kwargs)


embedding_service = EmbeddingService()


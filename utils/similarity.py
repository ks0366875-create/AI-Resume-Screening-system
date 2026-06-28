from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from utils.preprocess import preprocess_text


def calculate_similarity_scores(job_description: str, resumes: list[str]) -> list[float]:
    documents = [preprocess_text(job_description)] + [preprocess_text(resume) for resume in resumes]
    if not any(doc.strip() for doc in documents):
        return [0.0] * len(resumes)

    try:
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", min_df=1)
        tfidf_matrix = vectorizer.fit_transform(documents)
    except ValueError:
        return [0.0] * len(resumes)

    job_vector = tfidf_matrix[0]
    resume_vectors = tfidf_matrix[1:]
    scores = []
    for vector in resume_vectors:
        if job_vector.nnz == 0 or vector.nnz == 0:
            scores.append(0.0)
            continue
        similarity = cosine_similarity(job_vector, vector)[0][0]
        scores.append(float(similarity))

    return scores

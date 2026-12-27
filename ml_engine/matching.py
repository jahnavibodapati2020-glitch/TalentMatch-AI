
import re
from functools import lru_cache


from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def clean_text(text):
    text = text.lower()
    text = re.sub(r'[^a-z0-9+#.\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def extract_skills(text, skill_list):
    cleaned_text = clean_text(text)
    found_skills = []

    for skill in skill_list:
        cleaned_skill = clean_text(skill)
        if not cleaned_skill:
            continue

        pattern = (
            r'(?<![a-z0-9+#])'
            + re.escape(cleaned_skill)
            + r'(?![a-z0-9+#])'
        )

        if re.search(pattern, cleaned_text):
            found_skills.append(skill)

    return found_skills


@lru_cache(maxsize=1)
def load_semantic_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer("all-MiniLM-L6-v2")


def calculate_match(resume_text, job_description, required_skills):
    if not resume_text.strip() or not job_description.strip():
        raise ValueError("Resume and job description cannot be empty.")

    if not required_skills:
        raise ValueError("Required skills list cannot be empty.")

    resume = clean_text(resume_text)
    job = clean_text(job_description)

    # TF-IDF similarity
    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2)
    )

    tfidf_matrix = vectorizer.fit_transform([resume, job])

    tfidf_score = cosine_similarity(
        tfidf_matrix[0:1],
        tfidf_matrix[1:2]
    )[0][0] * 100

    # Semantic similarity
    model = load_semantic_model()

    embeddings = model.encode([resume, job])

    semantic_score = cosine_similarity(
        [embeddings[0]],
        [embeddings[1]]
    )[0][0] * 100

    # Combined indicative score
    semantic_score = max(0, min(100, semantic_score))

    final_score = (0.4 * tfidf_score) + (0.6 * semantic_score)

    matched_skills = extract_skills(
        resume_text,
        required_skills
    )

    missing_skills = [
        skill for skill in required_skills
        if skill not in matched_skills
    ]

    return {
        "match_score": round(float(final_score), 2),
        "tfidf_score": round(float(tfidf_score), 2),
        "semantic_score": round(float(semantic_score), 2),
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "score_type": "Hybrid TF-IDF and semantic similarity"
    }

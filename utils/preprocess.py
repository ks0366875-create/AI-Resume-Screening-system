import re
from typing import Iterable

STOP_WORDS = {
    "the",
    "and",
    "for",
    "with",
    "have",
    "this",
    "that",
    "from",
    "your",
    "will",
    "can",
    "our",
    "are",
    "been",
    "into",
    "their",
    "about",
    "skills",
    "experience",
    "project",
    "projects",
    "resume",
    "candidate",
    "candidates",
    "education",
    "work",
    "years",
    "year",
    "strong",
    "required",
    "responsible",
    "responsibilities",
    "team",
    "management",
    "including",
    "background",
}

try:
    import nltk
    from nltk.corpus import stopwords
    from nltk.stem import WordNetLemmatizer

    nltk.data.find("corpora/wordnet")
    nltk.data.find("corpora/stopwords")
    STOP_WORDS = STOP_WORDS.union(set(stopwords.words("english")))
    WORDNET_LEMMATIZER = WordNetLemmatizer()
except Exception:
    WORDNET_LEMMATIZER = None

EMAIL_REGEX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_REGEX = re.compile(r"(\+?\d[\d\-\s()\u00A0]{7,}\d)")


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[\u2010-\u2015–—]", " ", text)
    text = re.sub(r"[^a-zA-Z0-9\s]", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def tokenize_text(text: str) -> list[str]:
    normalized = normalize_text(text)
    tokens = [
        token
        for token in normalized.split()
        if len(token) > 2 and token not in STOP_WORDS and not token.isdigit()
    ]

    if WORDNET_LEMMATIZER is not None:
        tokens = [WORDNET_LEMMATIZER.lemmatize(token) for token in tokens]

    return tokens


def preprocess_text(text: str) -> str:
    return " ".join(tokenize_text(text))


def extract_keywords(job_description: str, resume_text: str, limit: int = 15) -> list[str]:
    job_tokens = set(tokenize_text(job_description))
    resume_tokens = set(tokenize_text(resume_text))
    matched = sorted(job_tokens.intersection(resume_tokens))
    return matched[:limit]


def extract_contact_info(text: str) -> dict[str, list[str]]:
    cleaned = text.replace("\n", " ")
    emails = sorted(set(EMAIL_REGEX.findall(cleaned)))
    phones = sorted(
        set(
            re.sub(r"[^0-9+]+", "", match)
            for match in PHONE_REGEX.findall(cleaned)
            if len(re.sub(r"[^0-9+]+", "", match)) >= 10
        )
    )
    return {"emails": emails, "phones": phones}

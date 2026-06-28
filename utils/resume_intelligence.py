from __future__ import annotations

import re
from typing import Any

from utils.knowledge_graph import build_technology_graph, infer_concepts
from utils.preprocess import extract_contact_info, normalize_text, tokenize_text
from utils.similarity import calculate_similarity_scores

TECH_GRAPH = build_technology_graph()

NAME_CANDIDATE_PATTERN = re.compile(r"^[A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3}$")


def extract_tokens(text: str) -> list[str]:
    tokens = tokenize_text(text)
    return tokens


def infer_skills_from_text(text: str) -> set[str]:
    tokens = extract_tokens(text)
    return infer_concepts(TECH_GRAPH, tokens)


def extract_candidate_name(text: str) -> str:
    for line in text.splitlines():
        line = line.strip()
        if not line or "@" in line or any(char.isdigit() for char in line):
            continue
        if NAME_CANDIDATE_PATTERN.match(line):
            return line
    return ""


def score_resume_against_jd(resume_text: str, jd_text: str) -> dict[str, Any]:
    resume_text = resume_text.strip()
    jd_text = jd_text.strip()

    similarity_score = calculate_similarity_scores(jd_text, [resume_text])[0]
    resume_skills = infer_skills_from_text(resume_text)
    jd_skills = infer_skills_from_text(jd_text)

    matched_skills = sorted(resume_skills.intersection(jd_skills))
    missing_skills = sorted(jd_skills.difference(resume_skills))
    extra_skills = sorted(resume_skills.difference(jd_skills))

    if jd_skills:
        skill_coverage = len(matched_skills) / len(jd_skills)
    else:
        skill_coverage = 0.0

    if jd_skills:
        combined_score = (skill_coverage * 0.6) + (similarity_score * 0.4)
    else:
        combined_score = similarity_score

    final_score = round(min(max(combined_score, 0.0), 1.0), 4)
    contact_info = extract_contact_info(resume_text)
    candidate_name = extract_candidate_name(resume_text)

    return {
        "similarity": final_score,
        "text_similarity": round(similarity_score, 4),
        "matches": [skill.title() for skill in matched_skills],
        "missing_skills": [skill.title() for skill in missing_skills],
        "extra_skills": [skill.title() for skill in extra_skills],
        "skills": [skill.title() for skill in sorted(resume_skills)],
        "inferred_jd": [skill.title() for skill in sorted(jd_skills)],
        "candidate_name": candidate_name,
        "email": contact_info["emails"][0] if contact_info["emails"] else "",
        "phone": contact_info["phones"][0] if contact_info["phones"] else "",
        "explanation": (
            f"Matched {len(matched_skills)} skills, "
            f"missing {len(missing_skills)}, extra {len(extra_skills)}; "
            f"skill coverage {skill_coverage:.0%}, text similarity {similarity_score:.0%}."
        ),
    }

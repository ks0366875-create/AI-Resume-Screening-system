from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pdfplumber
from docx import Document

EMAIL_REGEX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_REGEX = re.compile(r"(?<!\w)(\+?\d[\d\-\s().]{7,}\d)(?!\w)")
URL_REGEX = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
JOB_ID_REGEX = re.compile(r"\b(?:job\s*id|jobid)\s*[:#-]?\s*([A-Za-z0-9/-]+)", re.IGNORECASE)
DOB_REGEX = re.compile(r"\b(?:date of birth|dob)\s*[:#-]?\s*([0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{2,4})", re.IGNORECASE)
ADDRESS_REGEX = re.compile(r"\baddress\s*[:#-]?\s*(.+)", re.IGNORECASE)
YEAR_REGEX = re.compile(r"\b(?:19|20)\d{2}\b")
PRESENT_TERMS = {"present", "current", "expected", "till date"}
SECTION_ALIASES = {
    "summary": "summary",
    "objective": "summary",
    "profile": "summary",
    "education": "education",
    "academic": "education",
    "experience": "experience",
    "work experience": "experience",
    "professional experience": "experience",
    "projects": "projects",
    "project": "projects",
    "technical skills": "technical_skills",
    "skills": "technical_skills",
    "programming skills": "technical_skills",
    "soft skills": "soft_skills",
    "certifications": "certifications",
    "certification": "certifications",
    "achievements": "achievements",
    "achievement": "achievements",
    "languages": "languages",
    "language": "languages",
    "hobbies": "hobbies",
    "interests": "hobbies",
    "internships": "internships",
    "internship": "internships",
}
DEGREE_TOKENS = [
    "bachelor",
    "master",
    "phd",
    "engineering",
    "technology",
    "degree",
    "diploma",
    "btech",
    "mtech",
    "b.e",
    "b. tech",
]
TECHNOLOGY_TERMS = [
    "python",
    "java",
    "javascript",
    "react",
    "flask",
    "django",
    "sql",
    "postgresql",
    "mysql",
    "mongodb",
    "git",
    "docker",
    "aws",
    "kubernetes",
    "spring",
    "spring boot",
    "html",
    "css",
    "nodejs",
    "c++",
]


def extract_text_from_file(file_path: str) -> str:
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        with pdfplumber.open(path) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
        return "\n".join(pages)

    if suffix == ".docx":
        document = Document(path)
        return "\n".join(paragraph.text for paragraph in document.paragraphs if paragraph.text)

    if suffix == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore")

    raise ValueError("Unsupported file type. Please upload a PDF, DOCX, or TXT file.")


def _normalize_whitespace(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line).strip()


def _clean_line(line: str) -> str:
    line = re.sub(r"\s+", " ", line.strip())
    line = re.sub(r"\b(\w+)(?:\s+\1\b)+", r"\1", line, flags=re.IGNORECASE)
    line = re.sub(r"\s+([,.:;])", r"\1", line)
    return line.strip()


def _normalize_section_header(header: str) -> str | None:
    cleaned = re.sub(r"[^a-zA-Z\s]", "", header).strip().lower()
    cleaned = re.sub(r"\s+", " ", cleaned)
    if not cleaned:
        return None
    if cleaned in SECTION_ALIASES:
        return SECTION_ALIASES[cleaned]
    return None


def _is_contact_line(line: str) -> bool:
    if not line:
        return False
    lower_line = line.lower()
    return bool(
        EMAIL_REGEX.search(line)
        or PHONE_REGEX.search(line)
        or URL_REGEX.search(line)
        or JOB_ID_REGEX.search(line)
        or DOB_REGEX.search(line)
        or ADDRESS_REGEX.search(line)
        or lower_line.startswith(("job id", "date of birth", "address"))
    )


def _is_probable_name(line: str) -> bool:
    if not line:
        return False
    if _is_contact_line(line):
        return False
    lowered = line.lower()
    if any(token in lowered for token in ["summary", "experience", "education", "skills", "projects", "certifications", "hobbies", "internships"]):
        return False
    words = line.split()
    return len(words) <= 4 and not any(char.isdigit() for char in line)


def _split_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current_section: str | None = None
    for raw_line in text.splitlines():
        line = _clean_line(raw_line)
        if not line:
            continue
        header = _normalize_section_header(line)
        if header:
            current_section = header
            sections.setdefault(header, [])
            continue
        if current_section is None:
            if _is_contact_line(line) or _is_probable_name(line):
                continue
            sections.setdefault("summary", [])
            sections["summary"].append(line)
        elif current_section in sections:
            sections[current_section].append(line)
    return sections


def _extract_contact_info(text: str) -> dict[str, Any]:
    lines = [line for line in text.splitlines() if line.strip()]
    emails = [match.group(0) for match in EMAIL_REGEX.finditer(text)]
    phones = [match.group(1).strip() for match in PHONE_REGEX.finditer(text)]
    urls = [match.group(0).strip() for match in URL_REGEX.finditer(text)]

    linkedin = next((url for url in urls if "linkedin" in url.lower()), None)
    github = next((url for url in urls if "github" in url.lower()), None)
    portfolio = next((url for url in urls if "github" not in url.lower() and "linkedin" not in url.lower()), None)

    name = None
    for line in lines:
        candidate = _clean_line(line)
        if not candidate or any(char.isdigit() for char in candidate):
            continue
        if "@" in candidate or ":" in candidate or candidate.lower().startswith(tuple(SECTION_ALIASES)):
            continue
        if candidate.startswith(("http://", "https://", "www.")):
            continue
        if len(candidate.split()) <= 4 and not any(token in candidate.lower() for token in ["resume", "summary", "skills", "experience", "education"]):
            name = candidate
            break

    job_id = None
    match = JOB_ID_REGEX.search(text)
    if match:
        job_id = match.group(1).strip()

    dob = None
    match = DOB_REGEX.search(text)
    if match:
        dob = match.group(1).strip()

    address = None
    match = ADDRESS_REGEX.search(text)
    if match:
        address = _clean_line(match.group(1))

    return {
        "name": name,
        "phone": phones[0] if phones else None,
        "email": emails[0] if emails else None,
        "linkedin": linkedin,
        "github": github,
        "portfolio": portfolio,
        "job_id": job_id,
        "date_of_birth": dob,
        "address": address,
    }


def _parse_summary(sections: dict[str, list[str]], name: str | None = None) -> str | None:
    summary_lines = sections.get("summary", [])
    if summary_lines:
        summary_text = _normalize_whitespace(" ".join(summary_lines))
        if name and summary_text.lower() == name.lower():
            return None
        return summary_text
    return None


def _parse_degree(line: str) -> str | None:
    lowered = line.lower()
    if "bachelor" in lowered:
        if "engineering" in lowered:
            return "Bachelor of Engineering"
        if "technology" in lowered:
            return "Bachelor of Technology"
        return "Bachelor"
    if "master" in lowered:
        if "engineering" in lowered:
            return "Master of Engineering"
        if "technology" in lowered:
            return "Master of Technology"
        return "Master"
    if "phd" in lowered:
        return "PhD"
    if "diploma" in lowered:
        return "Diploma"
    if "btech" in lowered:
        return "BTech"
    if "mtech" in lowered:
        return "MTech"
    return None


def _parse_education(lines: list[str]) -> list[dict[str, Any]]:
    if not lines:
        return []
    block = "\n".join(lines)
    degree = None
    for line in lines:
        parsed_degree = _parse_degree(line)
        if parsed_degree:
            degree = parsed_degree
            break
    branch = None
    for line in lines:
        match = re.search(r"\bin\s+([A-Za-z&/ .-]+)$", line, re.IGNORECASE)
        if match:
            branch = match.group(1).strip()
            break
    college = None
    for line in lines:
        lowered = line.lower()
        if any(token in lowered for token in ["college", "institute", "university", "school", "academy"]):
            college = line.strip()
            break
    location = None
    if college:
        parts = [part.strip() for part in college.split(",") if part.strip()]
        college = parts[0] if parts else None
        location = parts[1] if len(parts) > 1 else None
    cgpa = None
    cgpa_match = re.search(r"cgpa\s*[:#-]?\s*([0-9.]+)", block, re.IGNORECASE)
    if cgpa_match:
        cgpa = cgpa_match.group(1)
    years = [match.group(0) for match in YEAR_REGEX.finditer(block)]
    start_date = years[0] if years else None
    end_date = years[-1] if len(years) > 1 else None
    if not end_date and any(term in block.lower() for term in PRESENT_TERMS):
        end_date = "Present"
    return [
        {
            "degree": degree,
            "branch": branch,
            "college": college,
            "university": None,
            "location": location,
            "start_date": start_date,
            "end_date": end_date,
            "cgpa": cgpa,
        }
    ]


def _parse_experience(lines: list[str]) -> list[dict[str, Any]]:
    if not lines:
        return []
    first_line = _clean_line(lines[0])
    company = None
    designation = None
    if " at " in first_line.lower():
        parts = re.split(r"\s+at\s+", first_line, flags=re.IGNORECASE, maxsplit=1)
        designation = _clean_line(parts[0])
        company = _clean_line(parts[1]) if len(parts) > 1 else None
    else:
        designation = first_line
    description_lines = lines[1:]
    description = _normalize_whitespace(" ".join(description_lines)) if description_lines else None
    dates = [match.group(0) for match in YEAR_REGEX.finditer("\n".join(lines))]
    start_date = dates[0] if dates else None
    end_date = None
    if len(dates) > 1:
        end_date = dates[-1]
    elif any(term in " ".join(lines).lower() for term in PRESENT_TERMS):
        end_date = "Present"
    return [
        {
            "company": company,
            "designation": designation,
            "start_date": start_date,
            "end_date": end_date,
            "description": description,
        }
    ]


def _parse_projects(lines: list[str]) -> list[dict[str, Any]]:
    if not lines:
        return []
    title = _clean_line(lines[0])
    description = _normalize_whitespace(" ".join(lines[1:])) if len(lines) > 1 else None
    technologies = _extract_technologies(description or title)
    return [{"title": title, "description": description, "technologies": technologies}]


def _extract_technologies(text: str | None) -> list[str]:
    if not text:
        return []
    found: list[str] = []
    lowered_text = text.lower()
    for term in TECHNOLOGY_TERMS:
        if term in lowered_text:
            found.append(term.title())
    if not found:
        return []
    return sorted(dict.fromkeys(found))


def _parse_list_section(lines: list[str]) -> list[str]:
    values: list[str] = []
    for line in lines:
        for item in re.split(r",|;|\n", line):
            cleaned = _clean_line(item)
            if cleaned:
                values.append(cleaned)
    return [value for value in values if value]


def parse_resume_structure(text: str) -> dict[str, Any]:
    if not text or not text.strip():
        return {
            "name": None,
            "phone": None,
            "email": None,
            "linkedin": None,
            "github": None,
            "portfolio": None,
            "job_id": None,
            "date_of_birth": None,
            "address": None,
            "summary": None,
            "education": [],
            "experience": [],
            "projects": [],
            "technical_skills": [],
            "soft_skills": [],
            "certifications": [],
            "languages": [],
            "achievements": [],
            "internships": [],
            "hobbies": [],
        }

    cleaned_text = _normalize_whitespace(text)
    sections = _split_sections(cleaned_text)
    contact_info = _extract_contact_info(cleaned_text)

    result: dict[str, Any] = {
        "name": contact_info.get("name"),
        "phone": contact_info.get("phone"),
        "email": contact_info.get("email"),
        "linkedin": contact_info.get("linkedin"),
        "github": contact_info.get("github"),
        "portfolio": contact_info.get("portfolio"),
        "job_id": contact_info.get("job_id"),
        "date_of_birth": contact_info.get("date_of_birth"),
        "address": contact_info.get("address"),
        "summary": _parse_summary(sections, contact_info.get("name")),
        "education": _parse_education(sections.get("education", [])),
        "experience": _parse_experience(sections.get("experience", [])),
        "projects": _parse_projects(sections.get("projects", [])),
        "technical_skills": _parse_list_section(sections.get("technical_skills", [])),
        "soft_skills": _parse_list_section(sections.get("soft_skills", [])),
        "certifications": _parse_list_section(sections.get("certifications", [])),
        "languages": _parse_list_section(sections.get("languages", [])),
        "achievements": _parse_list_section(sections.get("achievements", [])),
        "internships": _parse_list_section(sections.get("internships", [])),
        "hobbies": _parse_list_section(sections.get("hobbies", [])),
    }
    return result

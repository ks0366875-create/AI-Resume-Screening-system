import csv
import json
import sqlite3
from io import StringIO
from pathlib import Path

from flask import Flask, flash, redirect, render_template, request, send_file, url_for
from werkzeug.utils import secure_filename

from utils.parser import extract_text_from_file, parse_resume_structure
from utils.preprocess import preprocess_text
from utils.resume_intelligence import score_resume_against_jd

app = Flask(__name__)
app.secret_key = "resume-screening-secret"
app.config["UPLOAD_FOLDER"] = "uploads"
app.config["PROCESSED_FOLDER"] = "resumes"
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database" / "resume.db"
UPLOAD_DIR = BASE_DIR / app.config["UPLOAD_FOLDER"]
PROCESSED_DIR = BASE_DIR / app.config["PROCESSED_FOLDER"]
UPLOAD_DIR.mkdir(exist_ok=True)
PROCESSED_DIR.mkdir(exist_ok=True)


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def ensure_candidate_schema():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='candidates'")
    if cursor.fetchone() is None:
        cursor.execute(
            """
            CREATE TABLE candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                job_description TEXT,
                candidate_name TEXT,
                email TEXT,
                phone TEXT,
                score REAL NOT NULL,
                matched_keywords TEXT,
                missing_skills TEXT,
                extra_skills TEXT,
                summary TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
    else:
        existing_columns = [row[1] for row in cursor.execute("PRAGMA table_info(candidates)")]
        for column_definition in [
            ("job_description", "TEXT"),
            ("candidate_name", "TEXT"),
            ("email", "TEXT"),
            ("phone", "TEXT"),
            ("missing_skills", "TEXT"),
            ("extra_skills", "TEXT"),
        ]:
            column_name, column_type = column_definition
            if column_name not in existing_columns:
                cursor.execute(f"ALTER TABLE candidates ADD COLUMN {column_name} {column_type}")

    cursor.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_candidates_filename_job ON candidates (filename, job_description)"
    )
    conn.commit()
    conn.close()


ensure_candidate_schema()


def get_recent_candidates(limit=5):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT filename, score, matched_keywords FROM candidates WHERE id IN (SELECT MAX(id) FROM candidates GROUP BY filename) ORDER BY created_at DESC LIMIT ?",
        (limit,),
    )
    rows = cursor.fetchall()
    conn.close()
    return [
        {
            "filename": row[0],
            "score": round(row[1], 2),
            "matched_keywords": row[2] or "No keywords found",
        }
        for row in rows
    ]


@app.route("/", methods=["GET", "POST"])
@app.route("/upload", methods=["GET", "POST"])
@app.route("/index", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        job_description = request.form.get("job_description", "").strip()
        if not job_description:
            flash("Please enter a job description.")
            return redirect(url_for("index"))

        uploaded_files = request.files.getlist("resumes")
        if not uploaded_files or all(file.filename == "" for file in uploaded_files):
            flash("Please upload at least one resume file.")
            return redirect(url_for("index"))

        seen_filenames = set()
        candidates = []
        invalid_files = []
        for file in uploaded_files:
            if file.filename == "":
                continue

            filename = secure_filename(file.filename)
            if filename in seen_filenames:
                continue
            seen_filenames.add(filename)

            if not allowed_file(filename):
                invalid_files.append(filename)
                continue

            upload_path = UPLOAD_DIR / filename
            file.save(upload_path)

            extracted_text = extract_text_from_file(upload_path)
            cleaned_text = preprocess_text(extracted_text)
            processed_path = PROCESSED_DIR / f"{Path(filename).stem}.txt"
            processed_path.write_text(cleaned_text, encoding="utf-8")

            structured_data = parse_resume_structure(extracted_text)
            json_path = PROCESSED_DIR / f"{Path(filename).stem}.json"
            json_path.write_text(json.dumps(structured_data, ensure_ascii=False, indent=2), encoding="utf-8")

            candidates.append(
                {
                    "filename": filename,
                    "raw_text": extracted_text,
                    "processed_text": cleaned_text,
                    "summary": " ".join(cleaned_text.split()[:40]),
                }
            )

        if invalid_files:
            flash("Unsupported file type: " + ", ".join(invalid_files))
            return redirect(url_for("index"))

        if not candidates:
            flash("No valid resumes were processed.")
            return redirect(url_for("index"))

        ranked_candidates = []
        for item in candidates:
            result = score_resume_against_jd(item["processed_text"], job_description)
            ranked_candidates.append(
                {
                    "filename": item["filename"],
                    "score": round(result["similarity"] * 100, 2),
                    "matched_keywords": ", ".join(result["matches"]),
                    "missing_skills": ", ".join(result["missing_skills"]),
                    "extra_skills": ", ".join(result["extra_skills"]),
                    "summary": item["summary"],
                    "candidate_name": result["candidate_name"],
                    "email": result["email"],
                    "phone": result["phone"],
                    "explanation": result["explanation"],
                }
            )

        ranked_candidates.sort(key=lambda item: item["score"], reverse=True)
        rank = 0
        previous_score = None
        for index, candidate in enumerate(ranked_candidates, start=1):
            if candidate["score"] != previous_score:
                rank = index
                previous_score = candidate["score"]
            candidate["rank"] = rank

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        for candidate in ranked_candidates:
            cursor.execute(
                "INSERT OR REPLACE INTO candidates (filename, job_description, candidate_name, email, phone, score, matched_keywords, missing_skills, extra_skills, summary) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    candidate["filename"],
                    job_description,
                    candidate["candidate_name"],
                    candidate["email"],
                    candidate["phone"],
                    candidate["score"],
                    candidate["matched_keywords"],
                    candidate["missing_skills"],
                    candidate["extra_skills"],
                    candidate["summary"],
                ),
            )
        conn.commit()
        conn.close()

        flash("Resume screening completed successfully.")
        return render_template(
            "result.html",
            job_description=job_description,
            uploaded_count=len(ranked_candidates),
            candidates=ranked_candidates,
        )

    return render_template("index.html", recent_candidates=get_recent_candidates())


@app.route("/download")
def download():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT filename, score, matched_keywords, summary FROM candidates ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()

    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["filename", "score", "matched_keywords", "summary"])
    for row in rows:
        writer.writerow(row)

    output.seek(0)
    return send_file(
        StringIO(output.getvalue()),
        mimetype="text/csv",
        as_attachment=True,
        download_name="shortlisted_candidates.csv",
    )


if __name__ == "__main__":
    app.run(debug=True)

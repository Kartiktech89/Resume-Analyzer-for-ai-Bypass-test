from pathlib import Path

from flask import Flask, render_template, request
from PyPDF2 import PdfReader
from PyPDF2.errors import PdfReadError

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

# Skills with weight (for ATS score)
skills = {
    "python": 10,
    "machine learning": 15,
    "ai": 15,
    "sql": 10,
    "data science": 15,
    "deep learning": 15,
    "communication": 5,
    "projects": 10,
    "internship": 5
}

ALLOWED_EXTENSIONS = {"pdf"}


def allowed_file(filename):
    suffix = Path(filename or "").suffix.lower().lstrip(".")
    return bool(suffix) and suffix in ALLOWED_EXTENSIONS

# Extract text from PDF safely
def extract_text(file):
    try:
        reader = PdfReader(file)
        text = ""
        for page in reader.pages:
            text += page.extract_text() or ""
        return text.lower()
    except PdfReadError:
        return ""
    except (ValueError, TypeError, OSError):
        return ""

# Home page
@app.route('/')
def home():
    return render_template('index.html', error=None)

# Analyze resume
@app.route('/analyze', methods=['POST'])
def analyze():
    file = request.files.get('resume')

    if not file or not file.filename:
        return render_template(
            'index.html',
            error='Please choose a resume file before submitting.'
        ), 400

    if not allowed_file(file.filename):
        return render_template(
            'index.html',
            error='Only PDF files are supported right now.'
        ), 400

    text = extract_text(file)

    if not text.strip():
        return render_template(
            'index.html',
            error='We could not read text from this PDF. Try another export format.'
        ), 400

    found_skills = []
    score = 0

    for skill, value in skills.items():
        if skill in text:
            found_skills.append(skill)
            score += value

    if score > 100:
        score = 100

    total_skills = len(skills)
    found_count = len(found_skills)
    missing_count = total_skills - found_count
    coverage_pct = round((found_count / total_skills) * 100) if total_skills else 0

    score_angle = round(score * 3.6, 2)
    if score >= 75:
        gauge_color = "#166534"
    elif score >= 45:
        gauge_color = "#b45309"
    else:
        gauge_color = "#b91c1c"

    found_skill_set = set(found_skills)
    missing_skills = [
        skill for skill in sorted(skills, key=lambda item: skills[item], reverse=True)
        if skill not in found_skill_set
    ]

    suggestions = [
        f"Add evidence for {skill.title()} in projects, impact bullets, or experience sections."
        for skill in missing_skills[:4]
    ]

    strongest_matches = sorted(
        found_skills,
        key=lambda item: skills[item],
        reverse=True
    )[:3]

    display_skills = [skill.title() for skill in found_skills]
    display_strongest = [skill.title() for skill in strongest_matches]

    return render_template(
        'result.html',
        skills=display_skills,
        score=score,
        suggestions=suggestions,
        score_angle=score_angle,
        gauge_color=gauge_color,
        total_skills=total_skills,
        found_count=found_count,
        missing_count=missing_count,
        coverage_pct=coverage_pct,
        strongest_matches=display_strongest
    )

if __name__ == '__main__':
    app.run(debug=True)
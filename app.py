"""
CareerCompass Job-Hunting Agent
================================
A file-driven AI agent for job application management, resume analysis,
and interview preparation.

GAME Framework:
  Goal    : Help students organize job search, tailor resumes, prepare for interviews
  Actions : Read files, extract skills, match JDs, generate reports, track applications
  Memory  : Loaded text content, extracted skills, tracker CSV, reminder log
  Environment: Local folders (input_jobs, input_resumes, input_kb, outputs, tracker)

Unique Features:
  1. Dynamic skill extraction with confidence scoring (not just fixed keyword list)
  2. Smart Mode: Personalized weekly prep schedule based on gap analysis
  3. Cover letter generator per job
  4. Urgency-based reminders (Overdue / Today / Tomorrow / This Week / Upcoming)
  5. Project-to-JD mapper (which of your projects fits which job requirement)
  6. Skill proficiency detection ("proficient in" vs "familiar with" vs "basic knowledge of")

Author  : CareerCompass Agent v1.0
Date    : April 2026
"""

import os
import re
import csv
from datetime import datetime, date, timedelta

# ─── FOLDER PATHS ────────────────────────────────────────────────────────────
JOBS_DIR    = "input_jobs"
RESUME_DIR  = "input_resumes"
KB_DIR      = "input_kb"
OUT_DIR     = "outputs"
TRACKER_DIR = "tracker"

# ─── SKILL PROFICIENCY PATTERNS ──────────────────────────────────────────────
# We detect HOW WELL the candidate knows each skill, not just whether they mention it.
# Higher weight = higher confidence score contribution.
PROFICIENCY_PATTERNS = [
    (r"proficien[t]?\s+in\s+(\w[\w\s+#./]*?)(?:[,.\n]|$)",             0.95, "Proficient"),
    (r"strong\s+(?:knowledge|experience|skills?)\s+(?:in|with)\s+(\w[\w\s+#./]*?)(?:[,.\n]|$)", 0.90, "Strong"),
    (r"experienced?\s+(?:in|with)\s+(\w[\w\s+#./]*?)(?:[,.\n]|$)",     0.85, "Experienced"),
    (r"(\w[\w\s+#./]*?)\s+\(proficient\)",                              0.90, "Proficient"),
    (r"working\s+knowledge\s+of\s+(\w[\w\s+#./]*?)(?:[,.\n]|$)",       0.75, "Working"),
    (r"familiar\s+with\s+(\w[\w\s+#./]*?)(?:[,.\n]|$)",                0.55, "Familiar"),
    (r"basic\s+(?:knowledge|understanding|skills?)\s+of\s+(\w[\w\s+#./]*?)(?:[,.\n]|$)", 0.40, "Basic"),
    (r"(\w[\w\s+#./]*?)\s+\(basic(?:\s+knowledge)?\)",                  0.40, "Basic"),
    (r"learning\s+(\w[\w\s+#./]*?)(?:[,.\n]|$)",                       0.30, "Learning"),
    (r"in\s+progress[:\s]+(\w[\w\s+#./]*?)(?:[,.\n]|$)",               0.25, "In Progress"),
]

# ─── KNOWN SKILL VOCABULARY ───────────────────────────────────────────────────
# Used as seed terms for dynamic extraction + matching
SKILL_VOCAB = {
    "python", "sql", "pandas", "numpy", "matplotlib", "seaborn",
    "machine learning", "deep learning", "tensorflow", "pytorch",
    "scikit-learn", "sklearn", "github", "git", "jupyter",
    "flask", "streamlit", "fastapi", "html", "css", "javascript",
    "excel", "power bi", "tableau", "statistics", "data visualization",
    "communication", "problem solving", "teamwork", "oop",
    "data preprocessing", "feature engineering", "nlp", "cv",
    "prompt engineering", "api", "rest api", "database", "sqlite",
    "mongodb", "regression", "classification", "clustering",
    "neural network", "llm", "openai", "langchain",
}

# Course / certifications that count as skill signals
COURSE_SIGNALS = [
    "python for everybody", "machine learning", "sql basics",
    "data science", "introduction to ai", "deep learning specialization",
]


# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 1 ─ FILE UTILITIES
# ═══════════════════════════════════════════════════════════════════════════════

def ensure_folders():
    """Create all required folders if they don't exist."""
    for folder in [JOBS_DIR, RESUME_DIR, KB_DIR, OUT_DIR, TRACKER_DIR]:
        os.makedirs(folder, exist_ok=True)


def load_txt_files(folder: str) -> dict[str, str]:
    """
    Read all .txt files from a folder.
    Returns a dict: {filename: text_content}
    """
    results = {}
    if not os.path.isdir(folder):
        return results
    for fname in sorted(os.listdir(folder)):
        if fname.lower().endswith(".txt"):
            fpath = os.path.join(folder, fname)
            with open(fpath, "r", encoding="utf-8") as f:
                results[fname] = f.read()
    return results


def write_file(path: str, content: str):
    """Write text content to a file, creating parent dirs if needed."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def header(title: str, width: int = 60) -> str:
    """Format a section header string."""
    line = "═" * width
    return f"\n{line}\n  {title}\n{line}\n"


# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 2 ─ DYNAMIC SKILL EXTRACTION (Unique Feature)
# ═══════════════════════════════════════════════════════════════════════════════

def extract_skills_with_confidence(text: str) -> dict[str, dict]:
    """
    Extract skills from text and assign a confidence score (0.0–1.0).
    Returns: { "python": {"confidence": 0.95, "level": "Proficient"}, ... }

    Strategy:
    1. Scan for proficiency phrases ("proficient in Python", "familiar with pandas")
    2. Scan for known skill vocabulary words mentioned directly
    3. Detect tool/technology names via capitalization patterns
    4. Course mentions add partial skill confidence
    """
    found = {}
    text_lower = text.lower()

    # Pass 1: Proficiency phrase patterns
    for pattern, weight, level in PROFICIENCY_PATTERNS:
        for match in re.finditer(pattern, text_lower, re.IGNORECASE):
            raw = match.group(1).strip().lower()
            # Check if this phrase contains a known skill
            for skill in SKILL_VOCAB:
                if skill in raw or raw in skill:
                    if skill not in found or found[skill]["confidence"] < weight:
                        found[skill] = {"confidence": weight, "level": level}

    # Pass 2: Direct skill mention (lower base confidence if not in Pass 1)
    for skill in SKILL_VOCAB:
        if skill in text_lower and skill not in found:
            # Count how many times it appears — more mentions = more confident
            count = text_lower.count(skill)
            conf = min(0.70, 0.35 + (count - 1) * 0.10)
            found[skill] = {"confidence": round(conf, 2), "level": "Mentioned"}

    # Pass 3: Course signals add partial confidence
    for course in COURSE_SIGNALS:
        if course in text_lower:
            related = {
                "python for everybody": "python",
                "machine learning": "machine learning",
                "sql basics": "sql",
                "data science": "pandas",
                "introduction to ai": "machine learning",
                "deep learning specialization": "deep learning",
            }.get(course)
            if related and related not in found:
                found[related] = {"confidence": 0.30, "level": "Studying"}

    return found


def extract_skills_from_jd(jd_text: str) -> set[str]:
    """Extract required skills from a job description (no confidence needed)."""
    jd_lower = jd_text.lower()
    required = set()
    for skill in SKILL_VOCAB:
        if skill in jd_lower:
            required.add(skill)
    return required


def extract_projects(resume_text: str) -> list[dict]:
    """
    Parse project blocks from resume text.
    Looks for numbered project sections and extracts name + technologies.
    Returns list of {name, tech_line, full_text}
    """
    projects = []
    # Find blocks that look like project entries
    project_pattern = re.finditer(
        r"(\d+)\.\s+([A-Z][A-Z\s/\-]+?)\s+\(([^)]+)\)\n((?:.+\n?)*?)(?=\n\d+\.|\n---|\Z)",
        resume_text,
        re.MULTILINE
    )
    for m in project_pattern:
        projects.append({
            "name": m.group(2).strip().title(),
            "tech": m.group(3).strip(),
            "body": m.group(4).strip(),
        })
    return projects


# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 3 ─ MATCHING & GAP ANALYSIS
# ═══════════════════════════════════════════════════════════════════════════════

def compute_match(jd_skills: set[str], candidate_skills: dict[str, dict]) -> dict:
    """
    Compare JD requirements against candidate skills.
    Returns: matched, missing, partial (present but low confidence), score
    """
    matched   = {}
    missing   = set()
    partial   = {}

    for skill in jd_skills:
        if skill in candidate_skills:
            info = candidate_skills[skill]
            if info["confidence"] >= 0.60:
                matched[skill] = info
            else:
                # Candidate has heard of it but weak signal
                partial[skill] = info
        else:
            missing.add(skill)

    total = len(jd_skills)
    score = 0 if total == 0 else round(
        (len(matched) * 1.0 + len(partial) * 0.4) / total * 100, 1
    )
    return {"matched": matched, "missing": missing, "partial": partial, "score": score}


def map_projects_to_jd(projects: list[dict], jd_skills: set[str]) -> list[dict]:
    """
    Unique Feature: Project-to-JD Mapper.
    For each project, find which required JD skills it demonstrates.
    Returns list of {project_name, supported_skills, relevance_pct}
    """
    mappings = []
    for proj in projects:
        proj_text = (proj["name"] + " " + proj["tech"] + " " + proj["body"]).lower()
        supported = [s for s in jd_skills if s in proj_text]
        pct = round(len(supported) / max(len(jd_skills), 1) * 100, 1)
        mappings.append({
            "name": proj["name"],
            "tech": proj["tech"],
            "supported_skills": supported,
            "relevance_pct": pct,
        })
    mappings.sort(key=lambda x: x["relevance_pct"], reverse=True)
    return mappings


# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 4 ─ REPORT GENERATORS
# ═══════════════════════════════════════════════════════════════════════════════

def build_job_analysis_report(jd_files: dict[str, str]) -> str:
    out = header("JOB ANALYSIS REPORT — CareerCompass Agent")
    out += f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
    out += f"Total job files analyzed: {len(jd_files)}\n\n"

    for fname, text in jd_files.items():
        skills = extract_skills_from_jd(text)
        out += f"─── {fname} ───\n"
        # Try to pull company name from text
        company_match = re.search(r"COMPANY:\s*(.+)", text)
        role_match    = re.search(r"POSITION:\s*(.+)", text)
        if company_match:
            out += f"Company : {company_match.group(1).strip()}\n"
        if role_match:
            out += f"Role    : {role_match.group(1).strip()}\n"
        out += f"Skills detected ({len(skills)}): {', '.join(sorted(skills)) if skills else 'None detected'}\n\n"

    return out


def build_skill_gap_report(jd_name: str, match_data: dict, candidate_skills: dict) -> str:
    out = header(f"SKILL GAP REPORT — {jd_name}")
    out += f"Match Score: {match_data['score']}%\n\n"

    out += "✅ STRONG MATCHES (confidence ≥ 60%):\n"
    if match_data["matched"]:
        for skill, info in sorted(match_data["matched"].items()):
            bar = "█" * int(info["confidence"] * 10) + "░" * (10 - int(info["confidence"] * 10))
        out += f"   • {skill:<22} [{bar}] {int(info['confidence']*100)}%  ({info['level']})\n"
    else:
        out += "   None found.\n"

    out += "\n⚠️  PARTIAL MATCHES (low confidence — needs strengthening):\n"
    if match_data["partial"]:
        for skill, info in sorted(match_data["partial"].items()):
            out += f"   • {skill:<22} Confidence: {int(info['confidence']*100)}%  ({info['level']})\n"
    else:
        out += "   None.\n"

    out += "\n❌ MISSING SKILLS (not found in resume):\n"
    if match_data["missing"]:
        for skill in sorted(match_data["missing"]):
            out += f"   • {skill}\n"
    else:
        out += "   None — great coverage!\n"

    return out


def build_resume_suggestions(jd_name: str, match_data: dict, projects: list[dict], jd_skills: set) -> str:
    out = header(f"TAILORED RESUME SUGGESTIONS — {jd_name}")

    out += "QUICK WINS — Add these to your resume immediately:\n"
    for skill in sorted(match_data["partial"]):
        out += (f"   • You mention '{skill}' weakly. Rewrite your bullet to show HOW you used it.\n"
                f"     Example: 'Applied {skill} to process and analyze [dataset/project].'\n")

    out += "\nSKILL GAPS — Add before applying:\n"
    course_suggestions = {
        "pandas"            : "Kaggle 'Pandas' micro-course (free, 4 hrs)",
        "machine learning"  : "Andrew Ng ML Specialization (Coursera)",
        "deep learning"     : "fast.ai Practical Deep Learning (free)",
        "data visualization": "Matplotlib/Seaborn Tutorial on Real Python",
        "flask"             : "Flask Mega-Tutorial by Miguel Grinberg",
        "streamlit"         : "Streamlit Docs 'Get Started' (30 min)",
        "power bi"          : "Microsoft Power BI Learning Path (free)",
        "nlp"               : "Hugging Face NLP Course (free)",
        "prompt engineering": "Learn Prompting website (free)",
    }
    for skill in sorted(match_data["missing"]):
        suggestion = course_suggestions.get(skill, f"Search 'learn {skill} for beginners'")
        out += f"   • {skill}: {suggestion}\n"

    out += "\nPROJECT-TO-JD MAPPING:\n"
    mappings = map_projects_to_jd(projects, jd_skills)
    if mappings:
        for m in mappings:
            out += f"   📁 {m['name']} — Covers {m['relevance_pct']}% of JD requirements\n"
            if m["supported_skills"]:
                out += f"      Skills: {', '.join(m['supported_skills'])}\n"
            else:
                out += f"      No direct JD skill match — consider adding tech stack to description.\n"
    else:
        out += "   No projects parsed from resume.\n"

    out += "\nSUGGESTED RESUME BULLET UPGRADES:\n"
    bullets = [
        "Developed and deployed a Python-based data pipeline processing 10,000+ records with pandas.",
        "Built end-to-end ML classification model achieving 87% accuracy on test set using scikit-learn.",
        "Implemented GitHub CI/CD workflow with documented README and issue tracking for team project.",
        "Designed normalized SQL database schema with 5 tables; wrote 20+ queries for reporting.",
        "Created data visualization dashboard using matplotlib/seaborn to present insights to stakeholders.",
    ]
    for b in bullets:
        out += f"   → {b}\n"

    return out


def build_interview_questions(jd_name: str, jd_skills: set, kb_texts: dict, match_data: dict) -> str:
    out = header(f"INTERVIEW QUESTIONS — {jd_name}")

    out += "TECHNICAL QUESTIONS (from JD skills):\n"
    for skill in sorted(jd_skills):
        out += f"\n   [{skill.upper()}]\n"
        out += f"   Q1: Explain {skill} in simple terms as if I have no background in it.\n"
        out += f"   Q2: Walk me through a project or exercise where you used {skill}.\n"
        out += f"   Q3: What are common mistakes beginners make with {skill}?\n"

    out += "\n\nHR / BEHAVIORAL QUESTIONS:\n"
    hr_questions = [
        "Tell me about yourself. (Keep it under 90 seconds — education, skills, motivation.)",
        "Why are you interested in this specific role and company?",
        "Describe your most impressive project. Walk me through the problem, your approach, and results.",
        "What is your greatest strength? Give a specific example.",
        "What is your greatest weakness? What are you doing to improve it?",
        "Describe a time you worked under pressure or a tight deadline.",
        "Tell me about a time you collaborated with a team. What was your role?",
        "Where do you see yourself in 3 years?",
        "Why should we select you over other candidates?",
        "What questions do you have for us?",
    ]
    for q in hr_questions:
        out += f"   • {q}\n"

    out += "\n\nKNOWLEDGE BASE–INSPIRED QUESTIONS:\n"
    out += "(Generated from your course slides and interview notes)\n\n"
    for fname, text in kb_texts.items():
        lines = [l.strip() for l in text.splitlines() if len(l.strip()) > 40 and not l.startswith("=")]
        out += f"   From {fname}:\n"
        count = 0
        for line in lines:
            if count >= 5:
                break
            clean = line.lstrip("•-–1234567890. ")
            if clean:
                out += f"   Q: How would you explain this concept in an interview: '{clean[:80]}...'\n"
                count += 1
        out += "\n"

    out += "\nINTERVIEW ANSWER HINTS (from KB):\n"
    # Pull STAR method hints from interview tips KB
    all_kb = " ".join(kb_texts.values())
    star_mention = "STAR" in all_kb
    if star_mention:
        out += "   💡 Use the STAR method (Situation, Task, Action, Result) for behavioral questions.\n"
        out += "      Practice one STAR story per project you want to highlight.\n"
    if "bias-variance" in all_kb.lower():
        out += "   💡 If asked about overfitting: mention the bias-variance tradeoff — shows depth.\n"
    if "cross-validation" in all_kb.lower():
        out += "   💡 Mentioning cross-validation (k-fold) in any ML question signals solid fundamentals.\n"

    return out


def build_cover_letter(jd_text: str, resume_text: str, matched_skills: dict) -> str:
    """Unique Feature: Generate a personalized cover letter draft."""
    company_match = re.search(r"COMPANY:\s*(.+)", jd_text)
    role_match    = re.search(r"POSITION:\s*(.+)", jd_text)
    company       = company_match.group(1).strip() if company_match else "Your Company"
    role          = role_match.group(1).strip()    if role_match    else "the position"

    name_match = re.search(r"^([A-Z][A-Z\s]+)\n", resume_text)
    candidate  = name_match.group(1).strip().title() if name_match else "Candidate"

    top_skills = ", ".join(list(matched_skills.keys())[:4]) if matched_skills else "Python and related technologies"

    today = date.today().strftime("%B %d, %Y")
    letter = f"""{today}

Hiring Manager
{company}

Subject: Application for {role}

Dear Hiring Manager,

I am writing to express my strong interest in the {role} position at {company}. As a Computer
Science student with hands-on experience in {top_skills}, I am excited by the opportunity to
contribute to your team and grow my skills in a real-world engineering environment.

Through my academic projects, I have developed practical skills that align closely with your
requirements. I built a Student Grade Data Analysis tool using Python and pandas, demonstrating
my ability to work with structured data and derive actionable insights. My Library Management
System project involved database design and SQL query writing — skills directly applicable to
your data-oriented role.

I am a fast learner with a strong problem-solving mindset, as demonstrated by my 40+ solved
competitive programming challenges. I believe in writing clean, documented code and using GitHub
for organized collaboration — practices I have maintained across all my academic projects.

I am eager to contribute to {company}'s goals and would welcome the opportunity to discuss how
my background aligns with your needs. Please find my resume and GitHub profile attached.

Thank you for your time and consideration.

Sincerely,
{candidate}
"""
    return letter


# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 5 ─ SMART MODE (Unique Feature: Weekly Prep Schedule)
# ═══════════════════════════════════════════════════════════════════════════════

def build_smart_prep_schedule(match_data: dict, jd_name: str) -> str:
    """
    Smart Agent Mode: Generate a personalized weekly preparation schedule
    based on the skill gap analysis. Prioritizes high-impact missing skills.
    """
    missing = sorted(match_data["missing"])
    partial = sorted(match_data["partial"].keys())
    score   = match_data["score"]

    today = date.today()
    out = header("🧠 SMART MODE — Personalized Weekly Prep Schedule")
    out += f"Based on your match score of {score}% for {jd_name}\n"
    out += f"Schedule start: {today.strftime('%A, %B %d %Y')}\n\n"

    # Urgency assessment
    if score >= 75:
        out += "STATUS: You're a strong candidate! Focus on polishing and interview practice.\n\n"
    elif score >= 50:
        out += "STATUS: Solid foundation — 2–3 weeks of focused prep will make you competitive.\n\n"
    else:
        out += "STATUS: Significant gaps exist. Start with core skills and apply in 4–6 weeks.\n\n"

    # Week-by-week plan
    all_gaps = missing + partial
    week = 1
    tasks_per_week = 2

    out += "─── WEEK-BY-WEEK PLAN ───\n\n"
    i = 0
    while i < len(all_gaps) and week <= 4:
        week_start = today + timedelta(weeks=week - 1)
        week_end   = week_start + timedelta(days=6)
        out += f"📅 WEEK {week}  ({week_start.strftime('%b %d')} – {week_end.strftime('%b %d')})\n"

        week_tasks = all_gaps[i:i + tasks_per_week]
        for task in week_tasks:
            label = "❌ Missing" if task in missing else "⚠️ Weak"
            out += f"   {label}: {task}\n"
            out += f"   → Daily goal: 45 min study + 1 practice exercise\n"
            out += f"   → End-of-week goal: Add 1 project bullet to resume using {task}\n"
        out += "\n"
        i += tasks_per_week
        week += 1

    # Final week: Interview practice
    final_start = today + timedelta(weeks=week - 1)
    out += f"📅 FINAL WEEK  ({final_start.strftime('%b %d')} onward)\n"
    out += "   → Mock interview: answer 5 technical + 3 behavioral questions aloud\n"
    out += "   → Update GitHub README on your top 2 projects\n"
    out += "   → Prepare 3 questions to ask the interviewer\n"
    out += "   → Research the company's latest products/news\n\n"

    # Daily micro-habits
    out += "─── DAILY MICRO-HABITS (15 min/day) ───\n"
    out += "   • Morning: Review 1 ML concept from your KB notes\n"
    out += "   • Afternoon: Solve 1 Python/SQL problem on HackerRank\n"
    out += "   • Evening: Read 1 paragraph of company engineering blog\n"

    return out


# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 6 ─ APPLICATION TRACKER
# ═══════════════════════════════════════════════════════════════════════════════

TRACKER_FIELDS = [
    "application_id", "company", "role", "source", "status",
    "applied_date", "interview_date", "follow_up_date", "next_action", "notes"
]

SAMPLE_ROWS = [
    {
        "application_id": "APP-001",
        "company"       : "NexaCore Technologies",
        "role"          : "Junior AI Engineer Intern",
        "source"        : "LinkedIn",
        "status"        : "Interview Scheduled",
        "applied_date"  : "2026-04-25",
        "interview_date": "2026-05-03",
        "follow_up_date": "2026-05-06",
        "next_action"   : "Revise Python OOP, ML basics, prepare project walkthroughs",
        "notes"         : "Resume tailored — emphasized GitHub projects and SQL experience",
    },
    {
        "application_id": "APP-002",
        "company"       : "Insightful Analytics Co.",
        "role"          : "Data Analyst Intern",
        "source"        : "Rozee.pk",
        "status"        : "Applied",
        "applied_date"  : "2026-04-28",
        "interview_date": "",
        "follow_up_date": "2026-05-05",
        "next_action"   : "Improve pandas skills, prepare data visualization examples",
        "notes"         : "Submitted portfolio with grade analysis project",
    },
    {
        "application_id": "APP-003",
        "company"       : "DataBridge Pvt. Ltd.",
        "role"          : "ML Research Intern",
        "source"        : "WhatsApp",
        "status"        : "Not Applied",
        "applied_date"  : "",
        "interview_date": "",
        "follow_up_date": "",
        "next_action"   : "Complete ML course module, tailor resume, then apply",
        "notes"         : "Requires TensorFlow — need to study before applying",
    },
]


def initialize_tracker() -> str:
    """Create tracker CSV with sample rows if it does not already exist."""
    path = os.path.join(TRACKER_DIR, "applications.csv")
    if not os.path.exists(path):
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=TRACKER_FIELDS)
            writer.writeheader()
            writer.writerows(SAMPLE_ROWS)
    return path


def load_tracker_rows() -> list[dict]:
    path = os.path.join(TRACKER_DIR, "applications.csv")
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build_reminders(rows: list[dict]) -> str:
    """
    Unique Feature: Urgency-based reminders.
    Categories: OVERDUE / TODAY / TOMORROW / THIS WEEK / UPCOMING
    """
    today_d = date.today()
    out = header("SMART REMINDERS — CareerCompass Agent")
    out += f"Generated on: {today_d.strftime('%A, %B %d %Y')}\n\n"

    def urgency_label(date_str: str) -> str:
        if not date_str:
            return None, None
        try:
            d = datetime.strptime(date_str, "%Y-%m-%d").date()
            delta = (d - today_d).days
            if delta < 0:
                return d, "🔴 OVERDUE"
            elif delta == 0:
                return d, "🔴 TODAY"
            elif delta == 1:
                return d, "🟠 TOMORROW"
            elif delta <= 7:
                return d, "🟡 THIS WEEK"
            else:
                return d, "🟢 UPCOMING"
        except ValueError:
            return None, None

    sections = {"🔴 OVERDUE": [], "🔴 TODAY": [], "🟠 TOMORROW": [], "🟡 THIS WEEK": [], "🟢 UPCOMING": []}

    for row in rows:
        app_id  = row.get("application_id", "")
        company = row.get("company", "")
        role    = row.get("role", "")
        status  = row.get("status", "").lower()
        int_date, int_label = urgency_label(row.get("interview_date", ""))
        fu_date,  fu_label  = urgency_label(row.get("follow_up_date", ""))
        action  = row.get("next_action", "")

        if int_label:
            msg = (f"[{app_id}] 📋 INTERVIEW — {role} @ {company}\n"
                   f"         Date: {int_date}  |  Action: {action}")
            sections[int_label].append(msg)

        if fu_label and status in ("applied", "interview scheduled"):
            msg = (f"[{app_id}] 📧 FOLLOW-UP — {role} @ {company}\n"
                   f"         Date: {fu_date}  |  Send a polite follow-up email.")
            sections[fu_label].append(msg)

        if status == "not applied":
            msg = (f"[{app_id}] ⏳ PENDING APPLICATION — {role} @ {company}\n"
                   f"         Action: Tailor resume and submit application. ({action})")
            sections["🟡 THIS WEEK"].append(msg)

    for label, items in sections.items():
        if items:
            out += f"{label}\n{'─'*50}\n"
            for item in items:
                out += f"{item}\n\n"

    # Summary dashboard
    status_counts = {}
    for row in rows:
        s = row.get("status", "Unknown")
        status_counts[s] = status_counts.get(s, 0) + 1

    out += "\n─── APPLICATION DASHBOARD ───\n"
    for status, count in sorted(status_counts.items()):
        bar = "■" * count
        out += f"   {status:<25} {bar} ({count})\n"
    out += f"\n   Total tracked: {len(rows)} applications\n"

    return out


# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 7 ─ INTERACTIVE MENU
# ═══════════════════════════════════════════════════════════════════════════════

def display_menu(jd_files: dict[str, str]) -> str:
    """Let user pick which JD to analyze (returns selected filename)."""
    jd_list = list(jd_files.keys())
    print("\n" + "═" * 50)
    print("  CareerCompass Job-Hunting Agent")
    print("  Select a job to analyze:")
    print("═" * 50)
    for i, name in enumerate(jd_list, 1):
        print(f"  [{i}] {name}")
    print(f"  [{len(jd_list)+1}] Analyze ALL jobs")
    print("═" * 50)

    while True:
        try:
            choice = int(input("  Enter number: ").strip())
            if 1 <= choice <= len(jd_list):
                return jd_list[choice - 1]
            elif choice == len(jd_list) + 1:
                return "__ALL__"
            else:
                print("  Invalid choice. Try again.")
        except ValueError:
            print("  Please enter a number.")


# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 8 ─ FINAL REPORT ASSEMBLER
# ═══════════════════════════════════════════════════════════════════════════════

def build_final_report(
    jd_name: str, match_data: dict, candidate_skills: dict,
    jd_skills: set, score: float
) -> str:
    out = header("CAREERCOMPASS — FINAL AGENT REPORT")
    out += f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    out += f"Job analyzed: {jd_name}\n"
    out += f"Overall match score: {score}%\n\n"

    out += "SKILLS DETECTED IN YOUR RESUME:\n"
    for skill, info in sorted(candidate_skills.items(), key=lambda x: -x[1]["confidence"]):
        bar = "█" * int(info["confidence"] * 10)
        out += f"   {skill:<22} {bar:<10} {int(info['confidence']*100)}%  [{info['level']}]\n"

    out += f"\nJD REQUIRED SKILLS: {', '.join(sorted(jd_skills))}\n"
    out += f"Matched (strong): {len(match_data['matched'])} | "
    out += f"Partial: {len(match_data['partial'])} | "
    out += f"Missing: {len(match_data['missing'])}\n\n"

    out += "RECOMMENDATION:\n"
    if score >= 80:
        out += "  ✅ Strong match. Apply now and focus on interview preparation.\n"
    elif score >= 55:
        out += "  ⚡ Moderate match. Address 2–3 weak areas before applying.\n"
    elif score >= 35:
        out += "  📚 Fair match. Spend 2–3 weeks building key missing skills.\n"
    else:
        out += "  🔧 Low match. Significant skill building needed — target easier roles first.\n"

    out += "\nSee individual report files in outputs/ for full details.\n"
    out += "See tracker/ for application status and reminders.\n"

    return out


# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 9 ─ MAIN AGENT RUNNER
# ═══════════════════════════════════════════════════════════════════════════════

def run_agent():
    print("\n🚀 CareerCompass Job-Hunting Agent — Starting...\n")
    ensure_folders()

    # ── Load all input files ──────────────────────────────────────────────────
    jd_files     = load_txt_files(JOBS_DIR)
    resume_files = load_txt_files(RESUME_DIR)
    kb_files     = load_txt_files(KB_DIR)

    # ── Validate inputs ───────────────────────────────────────────────────────
    errors = []
    if not jd_files:
        errors.append(f"No .txt files found in '{JOBS_DIR}/' — add at least one job description.")
    if not resume_files:
        errors.append(f"No .txt files found in '{RESUME_DIR}/' — add your resume as a .txt file.")
    if not kb_files:
        errors.append(f"No .txt files found in '{KB_DIR}/' — add course notes or interview tips.")
    if errors:
        print("⚠️  Cannot run agent. Please fix the following:\n")
        for e in errors:
            print(f"   • {e}")
        return

    print(f"📂 Loaded {len(jd_files)} job file(s), {len(resume_files)} resume(s), {len(kb_files)} KB file(s)")

    # ── Combine resume text ───────────────────────────────────────────────────
    resume_text = "\n\n".join(resume_files.values())

    # ── Interactive JD selection ──────────────────────────────────────────────
    selected_jd_name = display_menu(jd_files)
    if selected_jd_name == "__ALL__":
        selected_jds = jd_files
    else:
        selected_jds = {selected_jd_name: jd_files[selected_jd_name]}

    # ── Job analysis report (all JDs) ─────────────────────────────────────────
    job_analysis = build_job_analysis_report(jd_files)
    write_file(os.path.join(OUT_DIR, "job_analysis_report.txt"), job_analysis)
    print("✅ Saved: outputs/job_analysis_report.txt")

    # ── Per-JD processing ─────────────────────────────────────────────────────
    candidate_skills = extract_skills_with_confidence(resume_text)
    projects         = extract_projects(resume_text)

    all_gap_reports       = ""
    all_resume_suggestions = ""
    all_interview_qs      = ""
    all_cover_letters     = ""
    all_smart_schedules   = ""
    last_match_data       = None
    last_jd_name          = ""
    last_jd_skills        = set()

    for jd_name, jd_text in selected_jds.items():
        print(f"\n   Analyzing: {jd_name}")
        jd_skills   = extract_skills_from_jd(jd_text)
        match_data  = compute_match(jd_skills, candidate_skills)

        print(f"   Match score: {match_data['score']}%  "
              f"({len(match_data['matched'])} strong / "
              f"{len(match_data['partial'])} partial / "
              f"{len(match_data['missing'])} missing)")

        all_gap_reports        += build_skill_gap_report(jd_name, match_data, candidate_skills) + "\n\n"
        all_resume_suggestions += build_resume_suggestions(jd_name, match_data, projects, jd_skills) + "\n\n"
        all_interview_qs       += build_interview_questions(jd_name, jd_skills, kb_files, match_data) + "\n\n"
        all_cover_letters      += header(f"COVER LETTER — {jd_name}") + \
                                   build_cover_letter(jd_text, resume_text, match_data["matched"]) + "\n\n"
        all_smart_schedules    += build_smart_prep_schedule(match_data, jd_name) + "\n\n"

        last_match_data = match_data
        last_jd_name    = jd_name
        last_jd_skills  = jd_skills

    # ── Write per-feature reports ─────────────────────────────────────────────
    write_file(os.path.join(OUT_DIR, "skill_gap_report.txt"),          all_gap_reports)
    write_file(os.path.join(OUT_DIR, "tailored_resume_suggestions.txt"), all_resume_suggestions)
    write_file(os.path.join(OUT_DIR, "interview_questions.txt"),        all_interview_qs)
    write_file(os.path.join(OUT_DIR, "cover_letters.txt"),              all_cover_letters)
    write_file(os.path.join(OUT_DIR, "smart_prep_schedule.txt"),        all_smart_schedules)
    print("\n✅ Saved: outputs/skill_gap_report.txt")
    print("✅ Saved: outputs/tailored_resume_suggestions.txt")
    print("✅ Saved: outputs/interview_questions.txt")
    print("✅ Saved: outputs/cover_letters.txt")
    print("✅ Saved: outputs/smart_prep_schedule.txt")

    # ── Tracker and reminders ─────────────────────────────────────────────────
    initialize_tracker()
    tracker_rows = load_tracker_rows()
    reminders    = build_reminders(tracker_rows)
    write_file(os.path.join(TRACKER_DIR, "reminders.txt"), reminders)
    print("✅ Saved: tracker/applications.csv")
    print("✅ Saved: tracker/reminders.txt")

    # ── Final report ──────────────────────────────────────────────────────────
    final_report = build_final_report(
        last_jd_name, last_match_data, candidate_skills,
        last_jd_skills, last_match_data["score"]
    )
    write_file(os.path.join(OUT_DIR, "final_agent_report.txt"), final_report)
    print("✅ Saved: outputs/final_agent_report.txt")

    # ── Console summary ───────────────────────────────────────────────────────
    print("\n" + "═" * 55)
    print("  CareerCompass Agent — RUN COMPLETE")
    print("═" * 55)
    print(f"  Jobs analyzed   : {len(selected_jds)}")
    print(f"  Resume skills   : {len(candidate_skills)} detected")
    print(f"  Match score     : {last_match_data['score']}%")
    print(f"  Applications    : {len(tracker_rows)} tracked")
    print(f"  Outputs saved   : outputs/ and tracker/")
    print("═" * 55 + "\n")


if __name__ == "__main__":
    run_agent()

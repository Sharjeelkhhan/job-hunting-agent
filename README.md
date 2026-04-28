# CareerCompass Job-Hunting Agent 🧭

A file-driven AI agent that transforms scattered job-search materials into a structured,
actionable career workflow — with intelligent skill matching, cover letter generation,
urgency-based reminders, and a personalized weekly prep schedule.

---

## Features

| Feature | Description |
|---|---|
| 📂 File-driven inputs | Reads job posters, resumes, and KB files from folders |
| 🎯 Dynamic skill extraction | Detects skill level ("proficient in", "familiar with", "basic") with confidence scores |
| 📊 Skill-gap analysis | Match score + strong / partial / missing skill breakdown |
| 📝 Resume tailoring | Specific bullet rewrites + course suggestions per missing skill |
| 🗺️ Project-to-JD mapper | Shows which of your projects covers which JD requirement |
| ❓ Interview questions | Technical + behavioral + KB-inspired questions per job |
| 💌 Cover letter generator | Personalized draft per selected job |
| 🧠 Smart Mode | Personalized week-by-week prep schedule based on gap analysis |
| 📋 Application tracker | CSV-based status tracker with dashboard summary |
| 🔔 Urgency reminders | Overdue / Today / Tomorrow / This Week / Upcoming categories |
| 🖥️ Interactive menu | Select one job or analyze all — no hard-coded paths |

---

## Folder Structure

```
job-hunting-agent/
├── app.py                    # Main agent code
├── requirements.txt          # Dependencies (stdlib only for base version)
├── README.md                 # This file
├── reflection.md             # GAME framework explanation + reflection
│
├── input_jobs/
│   ├── junior_ai_engineer.txt
│   └── data_analyst_intern.txt
│
├── input_resumes/
│   └── my_resume.txt
│
├── input_kb/
│   ├── ml_basics.txt
│   └── interview_tips.txt
│
├── outputs/
│   ├── job_analysis_report.txt
│   ├── skill_gap_report.txt
│   ├── tailored_resume_suggestions.txt
│   ├── interview_questions.txt
│   ├── cover_letters.txt
│   ├── smart_prep_schedule.txt
│   └── final_agent_report.txt
│
├── tracker/
│   ├── applications.csv
│   └── reminders.txt
│
└── samples/
    ├── sample_job_poster.txt
    ├── sample_resume.txt
    └── sample_kb.txt
```

---

## Setup & Run

### Prerequisites
- Python 3.10 or later
- No external packages needed for the base version

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/job-hunting-agent
cd job-hunting-agent

# 2. (Optional) Create a virtual environment
python -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate

# 3. Add your own files (or use the included samples)
#    - Paste job descriptions into input_jobs/*.txt
#    - Paste your resume into input_resumes/my_resume.txt
#    - Add course notes into input_kb/*.txt

# 4. Run the agent
python app.py
```

### Interactive Menu
When you run the agent, you'll see a menu like this:

```
══════════════════════════════════════
  CareerCompass Job-Hunting Agent
  Select a job to analyze:
══════════════════════════════════════
  [1] data_analyst_intern.txt
  [2] junior_ai_engineer.txt
  [3] Analyze ALL jobs
══════════════════════════════════════
  Enter number:
```

Pick a number to analyze one specific job, or select "Analyze ALL" for a full report.

---

## Output Files

| File | Description |
|---|---|
| `outputs/job_analysis_report.txt` | Skills extracted from each JD |
| `outputs/skill_gap_report.txt` | Match score + skill confidence breakdown |
| `outputs/tailored_resume_suggestions.txt` | Bullet rewrites + course links + project mapping |
| `outputs/interview_questions.txt` | Technical, behavioral, and KB-based questions |
| `outputs/cover_letters.txt` | Personalized cover letter per job |
| `outputs/smart_prep_schedule.txt` | Weekly prep plan based on your skill gaps |
| `outputs/final_agent_report.txt` | Summary report with recommendation |
| `tracker/applications.csv` | Application status tracker |
| `tracker/reminders.txt` | Urgency-sorted reminder list |

---

## Application Tracker Fields

```
application_id, company, role, source, status,
applied_date, interview_date, follow_up_date, next_action, notes
```

**Status values:** `Not Applied` | `Applied` | `Shortlisted` | `Interview Scheduled` | `Rejected` | `Offered`

---

## Unique Features Explained

### 1. Confidence-Scored Skill Extraction
Instead of a fixed keyword list, the agent uses **regex pattern matching** to detect HOW WELL you know each skill:
- "proficient in Python" → 95% confidence, level: Proficient
- "familiar with pandas" → 55% confidence, level: Familiar
- "basic knowledge of SQL" → 40% confidence, level: Basic

Skills appearing multiple times in the resume get a higher base confidence.

### 2. Project-to-JD Mapper
Each of your resume projects is scanned for technologies, then matched against the JD requirements. You'll see which project covers what percentage of the job's requirements — great for deciding what to emphasize in interviews.

### 3. Smart Mode — Weekly Prep Schedule
Based on your skill gap, the agent builds a personalized week-by-week study plan with daily micro-habits, so you know exactly what to do each day before applying.

### 4. Urgency-Based Reminders
Reminders are categorized by how soon they are:
- 🔴 OVERDUE
- 🔴 TODAY
- 🟠 TOMORROW
- 🟡 THIS WEEK
- 🟢 UPCOMING

---

## Adding Your Own Data

**Job posters:** Copy any job description text from LinkedIn, Rozee.pk, or company websites. Save as `.txt` in `input_jobs/`.

**Resume:** Paste your resume text into `input_resumes/my_resume.txt`. The agent parses skill level phrases, so phrases like "proficient in Python" or "familiar with pandas" will be detected correctly.

**Knowledge base:** Copy important slide content or interview prep notes into `input_kb/*.txt`. The agent uses these to generate relevant interview questions.

---

## Extending the Agent

Possible enhancements:
- Add `pdfplumber` to read PDF resumes and job posters
- Add `python-docx` to read `.docx` resumes
- Build a `streamlit` dashboard for a web UI
- Connect to an LLM API (Anthropic/OpenAI) for AI-generated content
- Export the final report as a PDF using `fpdf2`

---

## License
MIT — Free to use and modify for educational purposes.

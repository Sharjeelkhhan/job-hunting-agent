# Reflection — CareerCompass Job-Hunting Agent

## What I Built

CareerCompass is a file-driven Python agent that reads job descriptions, a resume, and knowledge-base
notes from organized folders, then generates a complete set of career preparation outputs: skill-gap
reports, resume tailoring suggestions, interview questions, cover letters, a weekly prep schedule,
an application tracker, and urgency-based reminders.

---

## GAME Framework Applied

### Goal
Help a student transform scattered job-search materials (random JD screenshots, an old resume, slide notes)
into a structured, actionable workflow with clear next steps at every stage of the job application journey.

### Actions
| Action | Input | Output |
|---|---|---|
| Load files | Folder paths | Text content per file |
| Extract skills (with confidence) | Resume text | Dict of skills + confidence scores + proficiency level |
| Extract JD requirements | Job poster text | Set of required skills |
| Match & gap analysis | JD skills + candidate skills | Match score, matched, partial, missing |
| Project-to-JD mapping | Resume projects + JD skills | Relevance % per project |
| Resume tailoring | Gaps + projects | Specific bullet rewrites + course suggestions |
| Interview question generation | JD skills + KB files | Technical, behavioral, KB-inspired questions |
| Cover letter generation | JD text + resume + matched skills | Personalized letter draft |
| Smart prep schedule | Skill gaps + today's date | Week-by-week study plan |
| Tracker initialization | Sample rows | CSV with proper fields |
| Urgency reminders | Tracker CSV + today's date | Categorized reminder text |

### Memory
- **Short-term:** All loaded file text content is held in memory during the run
- **Persistent:** `tracker/applications.csv` stores application history across runs
- **Persistent:** `tracker/reminders.txt` stores the latest reminder output
- **Persistent:** `outputs/*.txt` files preserve all generated reports for later review

### Environment
- Local file system (input folders → outputs folder)
- No internet required for the base version
- Python standard library only (no external dependencies)
- GitHub for version control and submission

---

## Design Choices & What Makes It Different

### 1. Dynamic Skill Extraction with Confidence Scores
The starter code uses a fixed keyword list and binary matching (skill present / not present).
I replaced this with **regex-based proficiency detection** that captures HOW WELL the candidate
knows each skill, not just whether they mention it. The agent detects phrases like:

- "proficient in Python" → 95% confidence
- "familiar with pandas" → 55% confidence
- "basic knowledge of SQL" → 40% confidence
- Just mentioning a skill → 35–70% based on frequency

This produces a much more realistic match score and identifies skills that need strengthening
(partial matches) separately from skills that are completely missing.

### 2. Project-to-JD Mapper
Instead of only matching skills, the agent parses resume projects and checks which JD
requirements each project actually demonstrates. This is a practical feature — in an interview,
knowing that your "Grade Analysis Script" covers 3 out of 12 JD requirements gives you a clear
talking point.

### 3. Smart Mode — Weekly Prep Schedule
Many job-search tools tell you what you're missing. Fewer tell you what to do next.
The Smart Mode generates a personalized, date-anchored weekly plan that organizes missing
skills into a manageable schedule with daily micro-habits. It also adapts its urgency
message based on the match score.

### 4. Cover Letter Generator
The cover letter uses parsed data (company name, role, top matched skills, candidate name)
to produce a personalized draft — not a generic template. It references specific projects
from the resume.

### 5. Urgency-Based Reminders
Instead of a flat reminder list, reminders are categorized as OVERDUE / TODAY / TOMORROW /
THIS WEEK / UPCOMING using Python's `datetime.date` comparisons. This makes the reminder
output immediately actionable.

### 6. Interactive Menu
The agent asks the user which job to analyze before running. This prevents a large,
unfocused report when only one job needs attention today.

---

## Challenges Faced

**Project parsing:** Extracting structured project blocks from free-form resume text
using regex is fragile. The pattern works well for the sample format but would need
to be made more flexible for different resume layouts. A future improvement would be
to use an LLM for structured extraction.

**Skill vocabulary coverage:** The SKILL_VOCAB set I defined covers common CS/AI skills
but will miss domain-specific tools (e.g., Tableau, Salesforce, R) if they aren't in the
list. The solution is to grow the vocabulary list or use an LLM for open-ended extraction.

**Confidence calibration:** The confidence weights I assigned to proficiency phrases
(0.95 for "proficient", 0.55 for "familiar") are manually chosen. A more rigorous approach
would validate these against actual hiring outcomes.

---

## Testing

I tested the agent by:
1. Running with all input files present → all 7 output files generated correctly
2. Running with an empty folder → agent prints a clear error and exits gracefully
3. Selecting a single JD (option 1) → only that JD is analyzed; other JD skipped
4. Selecting "Analyze ALL" → both JDs processed; all reports include both sections
5. Checking `tracker/reminders.txt` → APP-001 (Interview Scheduled) appeared under
   correct urgency label; APP-002 (Applied) appeared with follow-up reminder;
   APP-003 (Not Applied) appeared with apply reminder

---

## What I Would Improve Next

1. **PDF/DOCX reading** using `pdfplumber` and `python-docx` so the agent works with
   real resume and JD files without manual copy-pasting
2. **Streamlit dashboard** to visualize the application tracker as an interactive table
   with status filters and color-coded urgency
3. **LLM integration** (Anthropic Claude API) to generate truly personalized cover letters
   and interview answers based on the specific KB content
4. **Automated tracker updates** — add a CLI prompt after each run to update application
   status without editing the CSV manually
5. **LinkedIn message generator** for recruiter outreach, personalized with the role name
   and one specific skill match

---

## LLM / Tool Usage

- Used GitHub Copilot for autocomplete suggestions on regex patterns
- ChatGPT consulted for advice on confidence score calibration approach
- All architecture decisions, GAME framework design, unique features, and final code
  were designed and implemented independently

---

*Submitted as part of Agentic AI Course Lab — April 2026*

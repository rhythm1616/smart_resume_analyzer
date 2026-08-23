"""
Smart Resume Analyzer
----------------------
Analyzes a resume against a job description: computes a job-match score,
matched/missing keywords (skills), and a simple experience-fit assessment.

Run with:
    streamlit run smart_resume_analyzer.py
"""

import re
import io
import streamlit as st
import plotly.graph_objects as go
from pypdf import PdfReader

# --------------------------------------------------------------------------
# Skill / keyword database (expand this list as needed)
# --------------------------------------------------------------------------
SKILL_DB = {
    "python", "java", "c++", "javascript", "typescript", "sql", "nosql",
    "flask", "django", "fastapi", "streamlit", "react", "vue", "angular",
    "node.js", "html", "css", "docker", "kubernetes", "aws", "azure", "gcp",
    "git", "github", "rest api", "graphql", "nlp", "machine learning",
    "deep learning", "tensorflow", "pytorch", "scikit-learn", "pandas",
    "numpy", "spark", "hadoop", "kafka", "elasticsearch", "mongodb",
    "postgresql", "mysql", "redis", "microservices", "ci/cd", "jenkins",
    "terraform", "ansible", "linux", "bash", "agile", "scrum", "jira",
    "unit testing", "pytest", "selenium", "power bi", "tableau", "excel",
}

# --------------------------------------------------------------------------
# Text extraction
# --------------------------------------------------------------------------
def extract_text(uploaded_file) -> str:
    """Extract raw text from an uploaded PDF or TXT file."""
    if uploaded_file.name.lower().endswith(".pdf"):
        reader = PdfReader(io.BytesIO(uploaded_file.read()))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    return uploaded_file.read().decode("utf-8", errors="ignore")


# --------------------------------------------------------------------------
# NLP-ish keyword / skill extraction (regex word-boundary matching)
# --------------------------------------------------------------------------
def extract_skills(text: str, skill_db: set) -> set:
    text_lower = text.lower()
    found = set()
    for skill in skill_db:
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, text_lower):
            found.add(skill)
    return found


def extract_years_experience(text: str) -> int:
    """Grab the highest 'X years' mention in the text as a rough experience signal."""
    matches = re.findall(r"(\d+)\+?\s*years?", text.lower())
    years = [int(m) for m in matches if int(m) < 50]
    return max(years) if years else 0


def experience_fit_label(resume_years: int, jd_years: int) -> str:
    if jd_years == 0:
        return "Not specified"
    if resume_years >= jd_years:
        return "Strong"
    if resume_years >= jd_years - 1:
        return "Moderate"
    return "Weak"


def compute_match(resume_skills: set, jd_skills: set):
    if not jd_skills:
        return 0.0, set(), set()
    matched = resume_skills & jd_skills
    missing = jd_skills - resume_skills
    score = round(len(matched) / len(jd_skills) * 100)
    return score, matched, missing


def gauge_chart(score: int):
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            number={"suffix": "%", "font": {"size": 48, "color": "#1E3A8A"}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#94A3B8"},
                "bar": {"color": "#2563EB", "thickness": 0.3},
                "bgcolor": "white",
                "borderwidth": 0,
                "steps": [
                    {"range": [0, 50], "color": "#EFF6FF"},
                    {"range": [50, 80], "color": "#DBEAFE"},
                    {"range": [80, 100], "color": "#BFDBFE"},
                ],
            },
        )
    )
    fig.update_layout(height=260, margin=dict(l=20, r=20, t=20, b=20))
    return fig


# --------------------------------------------------------------------------
# Streamlit UI
# --------------------------------------------------------------------------
st.set_page_config(page_title="Smart Resume Analyzer", page_icon="🧠", layout="wide")

st.markdown(
    "<h1 style='color:#1E3A8A;'>🧠 Smart Resume Analyzer</h1>"
    "<p style='color:#475569;'>Analyzes resumes against job descriptions, measures "
    "keyword relevance, and identifies missing skills.</p>",
    unsafe_allow_html=True,
)

col_upload1, col_upload2 = st.columns(2)

with col_upload1:
    st.subheader("📄 Resume")
    resume_file = st.file_uploader("Upload resume (PDF or TXT)", type=["pdf", "txt"], key="resume")

with col_upload2:
    st.subheader("💼 Job Description")
    jd_input_mode = st.radio("Input method", ["Paste text", "Upload file"], horizontal=True)
    if jd_input_mode == "Paste text":
        jd_text = st.text_area("Paste the job description here", height=200)
    else:
        jd_file = st.file_uploader("Upload job description (PDF or TXT)", type=["pdf", "txt"], key="jd")
        jd_text = extract_text(jd_file) if jd_file else ""

analyze = st.button("🔍 Analyze Match", type="primary")

if analyze:
    if not resume_file or not jd_text.strip():
        st.warning("Please provide both a resume and a job description.")
    else:
        resume_text = extract_text(resume_file)

        resume_skills = extract_skills(resume_text, SKILL_DB)
        jd_skills = extract_skills(jd_text, SKILL_DB)
        score, matched, missing = compute_match(resume_skills, jd_skills)

        resume_years = extract_years_experience(resume_text)
        jd_years = extract_years_experience(jd_text)
        fit_label = experience_fit_label(resume_years, jd_years)

        st.divider()
        left, right = st.columns([1, 1.4])

        with left:
            st.plotly_chart(gauge_chart(score), use_container_width=True)
            st.caption(f"Job Match Score based on {len(jd_skills)} required skills detected in the JD.")

        with right:
            st.metric("🎯 Keywords Matched", f"{len(matched)} of {len(jd_skills)}")

            if missing:
                st.markdown("**⚠️ Missing Skills**")
                st.markdown(
                    " ".join(
                        f"<span style='background:#FEE2E2;color:#B91C1C;padding:4px 10px;"
                        f"border-radius:12px;margin-right:6px;font-size:14px;'>{s}</span>"
                        for s in sorted(missing)
                    ),
                    unsafe_allow_html=True,
                )
            else:
                st.success("No missing skills detected!")

            color_map = {"Strong": "green", "Moderate": "orange", "Weak": "red", "Not specified": "gray"}
            st.markdown(f"**🛡️ Experience Fit:** :{color_map[fit_label]}[{fit_label}]")
            if jd_years:
                st.caption(f"Resume shows ~{resume_years} yrs vs. ~{jd_years} yrs required.")

        st.divider()
        st.subheader("✅ Matched Skills")
        if matched:
            st.markdown(
                " ".join(
                    f"<span style='background:#DBEAFE;color:#1E40AF;padding:4px 10px;"
                    f"border-radius:12px;margin-right:6px;font-size:14px;'>{s}</span>"
                    for s in sorted(matched)
                ),
                unsafe_allow_html=True,
            )
        else:
            st.info("No overlapping skills found.")

        st.subheader("📈 Suggestions to Improve Your Match")
        tips = []
        if missing:
            tips.append(f"Add or highlight experience with: {', '.join(sorted(missing))}.")
        if fit_label in ("Weak", "Moderate"):
            tips.append("Emphasize measurable, quantified achievements to strengthen experience fit.")
        if not tips:
            tips.append("Great alignment! Consider tailoring your summary section to mirror the JD's language.")
        for tip in tips:
            st.write(f"- {tip}")
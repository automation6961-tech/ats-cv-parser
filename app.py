import streamlit as st
import pandas as pd
import pdfplumber
import docx
import re
from io import BytesIO

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="Enterprise ATS CV Parser",
    page_icon="📄",
    layout="wide"
)

# ---------------- STYLES ----------------
st.markdown("""
<style>
.main { background-color: #f5f7fb; }
.card {
    background: white;
    padding: 25px;
    border-radius: 14px;
    box-shadow: 0 6px 16px rgba(0,0,0,0.06);
}
h1 { font-size: 34px; }
</style>
""", unsafe_allow_html=True)

# ---------------- HEADER ----------------
st.title("📄 Enterprise ATS CV Parser")
st.caption("Upload multiple CVs • High accuracy • Excel output")

# ---------------- UTILITY FUNCTIONS ----------------
def extract_text(file):
    text = ""
    if file.name.endswith(".pdf"):
        with pdfplumber.open(file) as pdf:
            for page in pdf.pages:
                text += page.extract_text() or ""
    elif file.name.endswith(".docx"):
        doc = docx.Document(file)
        for para in doc.paragraphs:
            text += para.text + "\n"
    return text.strip()

def extract_section(text, keywords):
    lines = text.split("\n")
    capture = False
    section = []
    for line in lines:
        if any(k.lower() in line.lower() for k in keywords):
            capture = True
            continue
        if capture and line.strip() == "":
            break
        if capture:
            section.append(line)
    return " ".join(section)

def parse_cv(text):
    data = {}

    # -------- Email --------
    email = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    data["Email"] = email.group() if email else ""

    # -------- Phone --------
    phone = re.search(r'(\+92|0)?3\d{2}[- ]?\d{7}', text)
    data["Phone"] = phone.group() if phone else ""

    # -------- CNIC --------
    cnic = re.search(r'\d{5}-\d{7}-\d', text)
    data["CNIC"] = cnic.group() if cnic else ""

    # -------- Name (Improved) --------
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    possible_name = lines[0].split() if lines else []
    data["First Name"] = possible_name[0] if len(possible_name) >= 1 else ""
    data["Last Name"] = possible_name[-1] if len(possible_name) >= 2 else ""

    # -------- Education --------
    edu_section = extract_section(text, ["education", "qualification", "academic"])
    degrees = ["BS", "BSc", "MS", "MSc", "MBA", "PhD"]
    data["Education"] = next((d for d in degrees if d in edu_section), edu_section[:80])

    # -------- Skills (Expanded List) --------
    skills_master = [
        "Python","Java","C++","SQL","Excel","Power BI","Tableau",
        "Machine Learning","AI","Deep Learning","NLP",
        "React","Node","Django","Flask",
        "HTML","CSS","JavaScript","Git","Docker","AWS"
    ]
    skills_found = sorted(set(
        skill for skill in skills_master if skill.lower() in text.lower()
    ))
    data["Skills"] = ", ".join(skills_found)

    # -------- Experience --------
    exp_section = extract_section(text, ["experience", "employment", "work history"])
    years = re.findall(r'(\d+)\+?\s+years?', exp_section.lower())
    data["Experience (Years)"] = max(years) if years else ""

    # -------- Confidence Score --------
    confidence = 1.0
    critical_fields = ["Email", "Phone", "Education", "Skills"]
    for field in critical_fields:
        if not data[field]:
            confidence -= 0.15

    data["Confidence Score"] = round(max(confidence, 0.3), 2)

    return data

# ---------------- MAIN UI ----------------
st.markdown('<div class="card">', unsafe_allow_html=True)

uploaded_files = st.file_uploader(
    "📤 Upload CVs (PDF / DOCX)",
    type=["pdf", "docx"],
    accept_multiple_files=True
)

if uploaded_files:
    all_records = []

    with st.spinner("🔍 Processing CVs..."):
        for file in uploaded_files:
            text = extract_text(file)
            parsed = parse_cv(text)
            parsed["File Name"] = file.name
            all_records.append(parsed)

    df = pd.DataFrame(all_records)

    st.success(f"✅ {len(df)} CV(s) processed successfully")
    st.dataframe(df, use_container_width=True)

    output = BytesIO()
    df.to_excel(output, index=False)
    output.seek(0)

    st.download_button(
        label="⬇️ Download Excel (All Candidates)",
        data=output,
        file_name="ATS_Candidates.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

st.markdown('</div>', unsafe_allow_html=True)

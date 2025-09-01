import os, json, mysql.connector

def load_env(key, default=None):
    # Support both DB_PASS and DB_PASSWORD (some projects use either)
    if key == "DB_PASSWORD":
        return os.getenv("DB_PASSWORD", os.getenv("DB_PASS", default))
    return os.getenv(key, default)

# ---- DB connection (env first, sensible defaults next) ----
conn = mysql.connector.connect(
    host=load_env("DB_HOST", "127.0.0.1"),   # 127.0.0.1 avoids socket quirks on Windows
    user=load_env("DB_USER", "root"),
    password=load_env("DB_PASSWORD", "ROOT"),  # your password is ROOT (case-sensitive)
    database=load_env("DB_NAME", "me_api_db"),
)
cursor = conn.cursor()

# (Optional) clear previous data so reseeding doesn't duplicate rows
# Comment these out if you don't want destructive reseeds.
try:
    cursor.execute("DELETE FROM work")
    cursor.execute("DELETE FROM projects")
    cursor.execute("DELETE FROM profile")
except Exception:
    pass

# ---- YOUR PROFILE (Chirag) ----
links_profile = {
    "linkedin": "https://www.linkedin.com/in/chirag-mishra-b06309228/",
    "github": "https://github.com/ChiragMishra07"
}

cursor.execute("""
    INSERT INTO profile (name, email, education, skills, links)
    VALUES (%s, %s, %s, %s, %s)
""", (
    "Chirag Mishra",
    "chiragmishra2023@gmail.com",
    ("B.Tech. Information Technology, Manipal University Jaipur (Aug 2022 – May 2026), CGPA: 9.38; "
     "Class 12th: Shiv Jyoti Convent School, Kota (2021) 89.4%; "
     "Class 10th: Shiv Jyoti Convent School, Kota (2019) 91%; "
     "Certifications: Deloitte Australia Data Analytics (Forage, 2025); "
     "JNCIA-Cloud (Juniper); NPTEL: DAA & Software Engineering."),
    "C,Java,Python,HTML,CSS,Power BI,MySQL,Pandas,RDBMS,OS,OOPS,Critical Thinking,Teamwork,Communication,Leadership",
    json.dumps(links_profile)
))
profile_id = cursor.lastrowid

# ---- PROJECT 1 ----
cursor.execute("""
    INSERT INTO projects (profile_id, title, description, links, skills)
    VALUES (%s, %s, %s, %s, %s)
""", (
    profile_id,
    "HR Data Analytics Dashboard",
    ("Built an interactive dashboard to monitor employee presence %, WFH and sick leave trends; "
     "helped HR schedule meetings on high-attendance days and improve productivity."),
    json.dumps({"tools": ["Power BI", "Excel"]}),
    "Power BI,Excel"
))

# ---- PROJECT 2 ----
cursor.execute("""
    INSERT INTO projects (profile_id, title, description, links, skills)
    VALUES (%s, %s, %s, %s, %s)
""", (
    profile_id,
    "Intrusion Detection in IoT Networks",
    ("Cleaned & preprocessed UCM FibIoT 2024; built a hybrid CNN+LSTM model to detect intrusion types; "
     "benchmarked against Random Forest."),
    json.dumps({"tools": ["Python", "CNN-LSTM"]}),
    "CNN-LSTM,Python"
))

# ---- WORK ----
# NOTE: If your `work` table does NOT have start_date/end_date columns,
# use the first INSERT (without dates) and comment the second one.

# Version A: for schema WITHOUT start_date/end_date  (your original schema)
cursor.execute("""
    INSERT INTO work (profile_id, title, company, description)
    VALUES (%s, %s, %s, %s)
""", (
    profile_id,
    "Launchpad Trainee",
    "PwC",
    ("Completed training in data engineering fundamentals (Launchpad Analytics Insights). "
     "Dean’s List awardee; SPC at MUJ; organized EY & DISHA career talks.")
))

# Version B: for schema WITH start_date/end_date (comment OUT if not present)
# cursor.execute("""
#     INSERT INTO work (profile_id, title, company, description, start_date, end_date)
#     VALUES (%s, %s, %s, %s, %s, %s)
# """, (
#     profile_id,
#     "Launchpad Trainee",
#     "PwC",
#     ("Completed training in data engineering fundamentals (Launchpad Analytics Insights). "
#      "Dean’s List awardee; SPC at MUJ; organized EY & DISHA career talks."),
#     None, None
# ))

conn.commit()
cursor.close()
conn.close()
print("✅ Seeded database with Chirag Mishra's resume data.")

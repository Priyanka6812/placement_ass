# app.py
import streamlit as st
import pdfplumber
import json
import os
import hashlib
import datetime

# -------------------------
# Helper: users.json functions
# -------------------------
USERS_FILE = "users.json"

def hash_password(password: str) -> str:
    # simple sha256 hashing (for demo). In prod use bcrypt.
    return hashlib.sha256(password.encode()).hexdigest()

def load_users():
    if not os.path.exists(USERS_FILE):
        # create empty structure
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump({}, f)
        return {}
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except:
            return {}

def save_users(users):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)

def create_user(username, password, sec_question, sec_answer):
    users = load_users()
    if username in users:
        return False, "Username already exists."
    users[username] = {
        "password": hash_password(password),
        "sec_question": sec_question,
        "sec_answer": hash_password(sec_answer),  # store hashed answer
        "created_at": str(datetime.datetime.now())
    }
    save_users(users)
    return True, "User created."

def verify_login(username, password):
    users = load_users()
    if username not in users:
        return False, "Username not found."
    stored = users[username]["password"]
    if stored == hash_password(password):
        return True, "Login success."
    else:
        return False, "Wrong password."

def reset_password_with_security(username, sec_answer, new_password):
    users = load_users()
    if username not in users:
        return False, "Username not found."
    if users[username]["sec_answer"] == hash_password(sec_answer):
        users[username]["password"] = hash_password(new_password)
        save_users(users)
        return True, "Password reset successful."
    else:
        return False, "Security answer incorrect."

# -------------------------
# Streamlit page config
# -------------------------
st.set_page_config(page_title="Placement Assessment (With Login)", layout="wide")

# -------------------------
# Simple navigation: Login / Signup / Forgot
# -------------------------
if "page" not in st.session_state:
    st.session_state["page"] = "login"  # default

def goto(page_name):
    st.session_state["page"] = page_name

# -------------------------
# Top-level header area
# -------------------------
st.markdown("<h1 style='text-align:center'>📋 Placement Assessment System</h1>", unsafe_allow_html=True)
st.markdown("---")

# -------------------------
# LOGIN / SIGNUP / FORGOT FLOW
# -------------------------
if st.session_state["page"] == "login":
    st.subheader("🔐 Login")
    col1, col2 = st.columns(2)
    with col1:
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")
        if st.button("Login"):
            ok, msg = verify_login(username.strip(), password)
            if ok:
                st.success("Login successful ✅")
                st.session_state["user"] = username.strip()
                goto("app")
            else:
                st.error(msg)
    with col2:
        st.write("New user?")
        if st.button("Go to Signup"):
            goto("signup")
        st.write("Forgot password?")
        if st.button("Forgot Password"):
            goto("forgot")

elif st.session_state["page"] == "signup":
    st.subheader("📝 Signup")
    with st.form("signup_form"):
        uname = st.text_input("Choose username")
        pwd = st.text_input("Choose password", type="password")
        pwd2 = st.text_input("Confirm password", type="password")
        sec_q = st.selectbox("Select a security question", [
            "What is your pet's name?",
            "What is your mother's maiden name?",
            "What city were you born in?"
        ])
        sec_a = st.text_input("Security answer (write something you will remember)", type="password")
        submitted = st.form_submit_button("Create account")
        if submitted:
            if not uname or not pwd or not pwd2 or not sec_a:
                st.error("Please fill all fields.")
            elif pwd != pwd2:
                st.error("Passwords do not match.")
            else:
                ok, message = create_user(uname.strip(), pwd, sec_q, sec_a)
                if ok:
                    st.success("Account created! You can login now.")
                    goto("login")
                else:
                    st.error(message)
    if st.button("Back to Login"):
        goto("login")

elif st.session_state["page"] == "forgot":
    st.subheader("🔁 Forgot Password")
    with st.form("forgot_form"):
        fu = st.text_input("Enter your username")
        if fu:
            users = load_users()
            if fu in users:
                q = users[fu]["sec_question"]
                st.write("Security question:", q)
                ans = st.text_input("Answer to security question", type="password")
                newp = st.text_input("New password", type="password")
                submit_f = st.form_submit_button("Reset Password")
                if submit_f:
                    if not ans or not newp:
                        st.error("Please fill answer and new password.")
                    else:
                        ok, msg = reset_password_with_security(fu, ans, newp)
                        if ok:
                            st.success(msg + " Please login.")
                            goto("login")
                        else:
                            st.error(msg)
            else:
                st.write("Username not found. You can Signup.")
        else:
            st.write("Enter username to load security question.")
    if st.button("Back to Login"):
        goto("login")

# -------------------------
# AFTER LOGIN: MAIN APP
# -------------------------
if st.session_state.get("page") == "app":
    # If user not present (safety), send to login
    if "user" not in st.session_state:
        st.session_state["page"] = "login"
        st.experimental_rerun()

    st.sidebar.write(f"Logged in as: **{st.session_state['user']}**")
    if st.sidebar.button("Logout"):
        st.session_state.clear()
        st.session_state["page"] = "login"
        st.experimental_rerun()

    st.title("Welcome to Placement Assessment")
    st.write("Roles supported: Software Engineer & Data Analyst")

    # ---------- Resume Upload ----------
    st.header("1) Upload Resume (PDF or paste text)")
    uploaded = st.file_uploader("Upload resume (PDF)", type=["pdf"])
    resume_text = ""
    if uploaded:
        try:
            with pdfplumber.open(uploaded) as pdf:
                pages = [p.extract_text() for p in pdf.pages]
                resume_text = "\n".join([p for p in pages if p])
        except Exception as e:
            st.error("PDF parsing error: " + str(e))

    txt = st.text_area("Or paste resume text here", height=150)
    if txt.strip():
        resume_text = txt

    if resume_text:
        st.success("Resume loaded.")
        st.code(resume_text[:1000] + ("..." if len(resume_text) > 1000 else ""))

    # ---------- Resume Analyzer ----------
    st.header("2) Resume Analyzer")
    skills_software = ["python", "java", "git", "rest api", "oop", "algorithms", "data structures", "mysql"]
    skills_data = ["python", "sql", "pandas", "numpy", "machine learning", "statistics", "excel"]

    def extract_skills(text, skills):
        found = []
        t = text.lower()
        for s in skills:
            if s.lower() in t:
                found.append(s)
        return found

    def skill_score(found, total):
        if not total:
            return 0
        return int(len(found)/len(total) * 100)

    if resume_text:
        se_found = extract_skills(resume_text, skills_software)
        da_found = extract_skills(resume_text, skills_data)
        se_score = skill_score(se_found, skills_software)
        da_score = skill_score(da_found, skills_data)
        st.subheader("Software Engineer Match")
        st.write("Found:", se_found)
        st.progress(se_score)
        st.subheader("Data Analyst Match")
        st.write("Found:", da_found)
        st.progress(da_score)
    else:
        st.info("Upload resume to analyze")

    # ---------- MCQ ----------
    st.header("3) MCQ Test")
    mcq_questions = [
        ("Python me list ka symbol kya hota hai?", ["{}", "[]", "()", "<>"], "[]"),
        ("SQL ka full form kya hai?", ["Structured Query Language", "Simple Query", "Server Query"], "Structured Query Language"),
        ("Data cleaning ML pipeline me kab hota hai?", ["Preprocessing", "Testing", "Deployment"], "Preprocessing")
    ]

    mcq_score = 0
    for i, (q, opts, correct) in enumerate(mcq_questions):
        st.write(f"Q{i+1}. {q}")
        ans = st.radio("Choose:", opts, key=f"mcq_{i}")
        if ans == correct:
            mcq_score += 1
    st.success(f"MCQ Score: {mcq_score}/{len(mcq_questions)}")

    # ---------- Coding Test ----------
    st.header("4) Coding Test (Software Engineer)")
    st.write("Write function `check_even_odd(n)` that returns 'even' or 'odd'")

    user_code = st.text_area("Write your code here", height=200, key="code_area")

    def run_user_code(code):
        env = {}
        try:
            exec(code, {}, env)
            func = env.get("check_even_odd")
            if func is None:
                return False, "Function not found", None
            tests = [4,7,0]
            outputs = [func(x) for x in tests]
            return True, outputs, ["even","odd","even"]
        except Exception as e:
            return False, str(e), None

    coding_score = 0
    if st.button("Run Coding Test"):
        ok, out, expected = run_user_code(user_code)
        if not ok:
            st.error("Error: " + str(out))
        else:
            st.write("Outputs:", out)
            if out == expected:
                st.success("✔ Coding Passed")
                coding_score = 1
            else:
                st.error("✘ Coding Failed")

    # ---------- Data Analyst Task ----------
    st.header("5) Data Analyst Task")
    st.write("Write function `avg_sales(lst)` that returns average of list")
    da_code = st.text_area("DA code", height=120, key="da_code_area", value="def avg_sales(lst):\n    return sum(lst)/len(lst) if lst else 0")

    def run_da(code):
        env = {}
        try:
            exec(code, {}, env)
            func = env.get("avg_sales")
            if func is None:
                return False, "Function not found", None
            data = [100,200,150,250]
            out = func(data)
            return True, out, 175
        except Exception as e:
            return False, str(e), None

    da_score = 0
    if st.button("Run DA Test"):
        ok, out, expected = run_da(da_code)
        if not ok:
            st.error("Error: " + str(out))
        else:
            st.write("Output:", out)
            if abs(out - expected) < 1e-6:
                st.success("✔ DA Passed")
                da_score = 1
            else:
                st.error("✘ DA Failed")

    # ---------- Final Report ----------
    st.header("6) Final Report")
    if st.button("Generate Final Report"):
        st.subheader("Summary")
        st.write("Resume SE Score:", se_score if 'se_score' in locals() else 0)
        st.write("Resume DA Score:", da_score if 'da_score' in locals() else 0)
        st.write("MCQ Score:", mcq_score)
        st.write("Coding Score:", coding_score)
        st.write("DA Score:", da_score)
        st.success("✔ Report Ready")

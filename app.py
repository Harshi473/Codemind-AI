import io
import re
import time
import zipfile
import shutil
from pathlib import Path
from contextlib import redirect_stdout
from xml.sax.saxutils import escape
from tools.chatbot import floating_chatbot
import streamlit as st

from firebase_auth import (
    signup_user,
    login_user,
    update_display_name,
    change_password
)

from agent.brain import (
    SoftwareDeveloperAgent,
    build_final_report
)

from tools.code_reviewer import (
    validate_suggested_code,
    apply_approved_fix,
    restore_backup
)

from tools.test_generator import run_tests


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="CODEMIND AI | Software Developer Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================================================
# 2. SESSION STATE
# ==================================================

defaults = {
    "logged_in": False,
    "user": None,
    "page": "Home",
    "signup_name": "",

    "analysis_output": "",
    "analysis_error": None,
    "validation_result": None,
    "suggested_code": None,
    "analysis_completed": False,

    "fix_result": None,
    "test_result": None,
    "rollback_result": None,

    "analysis_results": None,
    "final_report": "",
    "report_generated": False,

    "project_path": None,
    "target_file": None,
    "suggested_file": None
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# 3. CUSTOM DESIGN
# ==================================================

st.markdown("""
<style>

.stApp {
    background: linear-gradient(135deg, #080d1b, #111827, #172554);
    color: #f8fafc;
}

.block-container {
    max-width: 1250px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

.hero {
    text-align: center;
    padding: 45px 15px;
}

.codemind-hero {
    position: relative;
    overflow: hidden;
    padding: 54px 48px;
    border-radius: 26px;
    border: 1px solid rgba(129, 140, 248, .42);
    background:
        radial-gradient(circle at 83% 18%, rgba(56, 189, 248, .22), transparent 30%),
        radial-gradient(circle at 70% 95%, rgba(168, 85, 247, .25), transparent 35%),
        linear-gradient(118deg, #080d1b 0%, #172554 52%, #312e81 100%);
    box-shadow: 0 22px 65px rgba(2, 6, 23, .42), inset 0 1px 0 rgba(255,255,255,.08);
    margin-bottom: 26px;
}
.codemind-hero:after {
    content: "</>";
    position: absolute;
    right: 6%;
    top: 18%;
    font-size: clamp(70px, 10vw, 145px);
    line-height: 1;
    font-weight: 900;
    letter-spacing: -10px;
    color: rgba(125, 211, 252, .16);
    text-shadow: 0 0 35px rgba(56, 189, 248, .32);
    transform: rotate(-8deg);
}
.codemind-kicker {
    display: inline-block;
    padding: 9px 15px;
    border: 1px solid rgba(165, 180, 252, .35);
    border-radius: 999px;
    background: rgba(15, 23, 42, .58);
    color: #c4b5fd;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1.5px;
}
.codemind-title {
    position: relative;
    z-index: 1;
    color: #f8fafc;
    font-size: clamp(35px, 4.6vw, 60px);
    font-weight: 900;
    line-height: 1.08;
    letter-spacing: -1.8px;
    margin: 24px 0 16px;
}
.codemind-title span {
    background: linear-gradient(90deg, #f8fafc 0%, #cbd5e1 45%, #fbbf24 100%);
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
}
.codemind-subtitle {
    position: relative;
    z-index: 1;
    max-width: 650px;
    color: #cbd5e1;
    font-size: 16px;
    line-height: 1.8;
}
.codemind-mini-card {
    min-height: 135px;
    padding: 20px;
    border: 1px solid #334155;
    border-radius: 17px;
    background: linear-gradient(145deg, rgba(23,32,51,.96), rgba(31,41,70,.9));
    box-shadow: 0 10px 28px rgba(2,6,23,.18);
}
.codemind-mini-card h3 { color: #e2e8f0; font-size: 17px; margin: 8px 0; }
.codemind-mini-card p { color: #94a3b8; font-size: 13px; margin: 0; }
.codemind-section-title { color: #f8fafc; font-size: 23px; font-weight: 800; margin: 8px 0 16px; }
.codemind-logo-wrap { display:flex; align-items:center; justify-content:center; margin: 0 auto 8px; }

.hero h1 {
    font-size: 48px;
    font-weight: 800;
    color: #ffffff;
}

.hero p {
    color: #cbd5e1;
    font-size: 18px;
}

.dashboard-banner {
    background: linear-gradient(120deg, #172554, #4338ca, #6d28d9);
    padding: 35px;
    border-radius: 20px;
    margin-bottom: 25px;
    border: 1px solid #6366f1;
}

.dashboard-banner h1 {
    color: #ffffff;
    font-size: 34px;
}

.dashboard-banner p {
    color: #e0e7ff;
}

.tool-card {
    background: linear-gradient(145deg, #172033, #202d46);
    border: 1px solid #334155;
    border-radius: 16px;
    padding: 22px;
    min-height: 155px;
    margin-bottom: 15px;
}

.tool-card h3 {
    color: #a5b4fc;
}

.tool-card p {
    color: #cbd5e1;
    font-size: 14px;
}

.profile-banner {
    background: linear-gradient(120deg, #172554, #4c1d95);
    padding: 28px;
    border-radius: 18px;
    margin-bottom: 20px;
}

div[data-testid="stTextInput"] input,
div[data-testid="stNumberInput"] input {
    background-color: #172033 !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    caret-color: #ffffff !important;
    border: 1px solid #475569 !important;
    border-radius: 12px !important;
    min-height: 45px;
}

div[data-testid="stTextInput"] input::placeholder {
    color: #94a3b8 !important;
    -webkit-text-fill-color: #94a3b8 !important;
}

div[data-testid="stTextInput"] input:focus {
    border: 1px solid #818cf8 !important;
    box-shadow: 0 0 8px #6366f155 !important;
}

div[data-testid="stTextArea"] textarea {
    background-color: #172033 !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    border: 1px solid #475569 !important;
    border-radius: 12px !important;
}

div[data-testid="stForm"] {
    background: #111c31 !important;
    border: 1px solid #334155 !important;
    border-radius: 18px !important;
    padding: 25px !important;
}

div.stButton > button,
div.stFormSubmitButton > button {
    background: linear-gradient(90deg, #2563eb, #7c3aed) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 12px !important;
    min-height: 45px;
    font-weight: 600 !important;
    transition: 0.3s ease;
}

div.stButton > button:hover,
div.stFormSubmitButton > button:hover {
    background: linear-gradient(90deg, #4f46e5, #9333ea) !important;
    transform: translateY(-2px);
}

/* Sidebar layout */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0b1220 0%, #111c31 55%, #151b35 100%) !important;
    border-right: 1px solid #263653;
}

section[data-testid="stSidebar"] > div {
    padding: 1.1rem 0.9rem 1.5rem 0.9rem;
}

section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 0.65rem;
}

section[data-testid="stSidebar"] hr {
    margin: 0.9rem 0;
    border-color: #293954 !important;
}

section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] p {
    margin-bottom: 0.25rem;
}

section[data-testid="stSidebar"] .stButton > button {
    min-height: 48px;
    justify-content: flex-start;
    text-align: left;
    padding: 0.65rem 0.9rem;
    border: 1px solid #263653 !important;
    background: rgba(24, 39, 65, 0.78) !important;
    border-radius: 12px !important;
    color: #dbeafe !important;
    box-shadow: none !important;
}

section[data-testid="stSidebar"] .stButton > button:hover {
    background: linear-gradient(90deg, #1d4ed8, #6d28d9) !important;
    border-color: #818cf8 !important;
    transform: translateY(-1px);
}

section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: linear-gradient(90deg, #2563eb, #7c3aed) !important;
    border-color: #818cf8 !important;
    color: #ffffff !important;
    box-shadow: 0 5px 18px rgba(79, 70, 229, 0.22) !important;
}

.sidebar-brand {
    text-align: center;
    padding: 18px 10px 16px;
    border: 1px solid #2b3b5b;
    border-radius: 18px;
    background: linear-gradient(145deg, #172554, #25204a);
    margin-bottom: 8px;
}

.sidebar-brand-icon {
    width: 54px;
    height: 54px;
    line-height: 54px;
    margin: 0 auto 8px;
    border-radius: 16px;
    background: linear-gradient(135deg, #2563eb, #7c3aed);
    font-size: 28px;
}

.sidebar-brand h2 {
    color: #ffffff;
    font-size: 23px;
    margin: 0;
}

.sidebar-brand p {
    color: #a5b4fc;
    font-size: 10px;
    letter-spacing: 1.4px;
    margin-top: 5px;
}

.sidebar-user {
    padding: 14px;
    border-radius: 14px;
    border: 1px solid #293954;
    background: rgba(23, 32, 51, 0.9);
    margin: 8px 0 12px;
}

.sidebar-user-label {
    color: #94a3b8;
    font-size: 11px;
    letter-spacing: 1px;
    text-transform: uppercase;
}

.sidebar-user-name {
    color: #ffffff;
    font-size: 16px;
    font-weight: 700;
    margin-top: 5px;
    overflow-wrap: anywhere;
}

.sidebar-user-email {
    color: #93c5fd;
    font-size: 12px;
    margin-top: 4px;
    overflow-wrap: anywhere;
}

.sidebar-section-label {
    color: #94a3b8;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1.3px;
    margin: 12px 0 4px;
}

div[data-testid="stMetric"] {
    background: #172033;
    padding: 18px;
    border: 1px solid #334155;
    border-radius: 12px;
}

h1, h2, h3, h4, p, label {
    color: #f8fafc;
}

hr {
    border-color: #334155 !important;
}

.report-card {
    background: linear-gradient(145deg, #172033, #202d46);
    border: 1px solid #475569;
    border-radius: 16px;
    padding: 22px;
    margin-top: 15px;
}

.status-card {
    background: #111c31;
    border: 1px solid #475569;
    border-radius: 12px;
    padding: 15px;
    margin-bottom: 10px;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# 4. HELPER FUNCTIONS
# ==================================================

def clear_analysis():

    keys_to_clear = [
        "analysis_output",
        "analysis_error",
        "validation_result",
        "suggested_code",
        "fix_result",
        "test_result",
        "rollback_result",
        "analysis_results",
        "final_report",
        "report_generated",
        "project_path",
        "target_file",
        "suggested_file"
    ]

    for key in keys_to_clear:

        if key == "report_generated":
            st.session_state[key] = False

        else:
            st.session_state[key] = None

    st.session_state.analysis_output = ""
    st.session_state.analysis_completed = False


def get_backup_name(result):

    for line in str(result).splitlines():

        if line.startswith("Backup saved at:"):

            backup_path = line.split(
                "Backup saved at:",
                1
            )[1].strip()

            return Path(backup_path).name

    return None


def refresh_final_report():

    results = st.session_state.get("analysis_results")

    if not results:
        return

    results["approval_status"] = (
        results.get("approval_status", "Pending")
    )

    results["code_modified"] = (
        results.get("code_modified", False)
    )

    results["backup_path"] = (
        results.get("backup_path")
    )

    results["post_fix_tests"] = (
        st.session_state.get("test_result")
        or results.get("post_fix_tests")
    )

    results["rollback_result"] = (
        st.session_state.get("rollback_result")
        or results.get("rollback_result")
    )

    st.session_state.final_report = build_final_report(results)

    st.session_state.report_generated = True


def create_pdf_report(report_text):

    from reportlab.lib.pagesizes import A4

    from reportlab.lib.styles import (
        getSampleStyleSheet
    )

    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Preformatted
    )

    from reportlab.lib.units import inch

    pdf_buffer = io.BytesIO()

    document = SimpleDocTemplate(
        pdf_buffer,
        pagesize=A4,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch
    )

    styles = getSampleStyleSheet()

    story = []

    story.append(
        Paragraph(
            "CODEMIND AI - Final Analysis Report",
            styles["Title"]
        )
    )

    story.append(Spacer(1, 20))

    for line in report_text.splitlines():

        safe_line = escape(line) if line.strip() else " "

        story.append(
            Preformatted(
                safe_line,
                styles["Code"]
            )
        )

        story.append(Spacer(1, 4))

    document.build(story)

    pdf_buffer.seek(0)

    return pdf_buffer.getvalue()


# ==================================================
# 5. HOMEPAGE
# ==================================================

def show_homepage():

    st.html("""
    <section class="codemind-hero">
        <div class="codemind-kicker">✦ NEXT-GENERATION AI DEVELOPMENT PLATFORM</div>
        <h1 class="codemind-title">Build Smarter Software<br>With <span>CODEMIND AI</span></h1>
        <p class="codemind-subtitle">
            Your intelligent software development companion. Generate Python projects,
            detect bugs, create automated tests, review code quality and apply safer fixes
            with AI assistance.
        </p>
    </section>
    """)

    left, center, right = st.columns([1, 2, 1])
    with center:
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🚀  Get Started", type="primary", use_container_width=True):
                st.session_state.page = "Signup"
                st.rerun()
        with c2:
            if st.button("🔐  Login", use_container_width=True):
                st.session_state.page = "Login"
                st.rerun()

    st.write("")
    st.markdown('<div class="codemind-section-title">⚡ Your AI Development Toolkit</div>', unsafe_allow_html=True)

    features = [
        ("🐞", "Bug Detection", "Find potential errors and risky operations in your code."),
        ("🧪", "Test Generation", "Generate and execute automated test cases."),
        ("🔎", "AI Code Review", "Review suggested code changes before applying them."),
        ("📊", "Quality Analysis", "Understand code structure, maintainability and warnings."),
        ("🔗", "Impact Analysis", "Explore dependencies and possible change impact."),
        ("🛡️", "Safe Code Fixing", "Validate fixes, approve changes and restore backups."),
    ]

    rows = [st.columns(3), st.columns(3)]
    for index, (icon, title, description) in enumerate(features):
        with rows[index // 3][index % 3]:
            st.html(f"""
            <div class="codemind-mini-card">
                <div style="font-size:27px">{icon}</div>
                <h3>{title}</h3>
                <p>{description}</p>
            </div>
            """)

    st.write("")
    st.html("""
    <div style="text-align:center;padding:22px 8px 4px;color:#94a3b8;font-size:12px;letter-spacing:.5px;">
        BUILT WITH PYTHON&nbsp; • &nbsp;STREAMLIT&nbsp; • &nbsp;FIREBASE&nbsp; • &nbsp;GEMINI AI
        <div style="margin-top:7px;color:#64748b;">Build • Debug • Improve</div>
    </div>
    """)


# ==================================================
# 6. SIGNUP
# ==================================================

def show_signup():

    st.title("📝 Create Your Account")

    st.caption(
        "Join the CODEMIND AI Software Developer Agent."
    )

    if st.button("← Back to Home"):

        st.session_state.page = "Home"
        st.rerun()

    with st.form("signup_form"):

        name = st.text_input("Full Name")

        email = st.text_input("Email Address")

        password = st.text_input(
            "Create Password",
            type="password"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password"
        )

        submitted = st.form_submit_button(
            "Create Account",
            use_container_width=True
        )

        if submitted:

            if not name.strip() or not email.strip():

                st.warning("Please fill in all fields.")

            elif not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+",
                email.strip()
            ):

                st.warning("Enter a valid email address.")

            elif len(password) < 6:

                st.warning(
                    "Password must contain at least 6 characters."
                )

            elif password != confirm_password:

                st.error("Passwords do not match.")

            else:

                with st.spinner("Creating your account..."):

                    result = signup_user(
    email.strip(),
    password,
    name.strip()
)

                if isinstance(result, dict) and result.get("success"):

                    user_data = result.get("data") or {}
                    user_data["displayName"] = name.strip()

                   
                if isinstance(result, dict) and result.get("success"):

                    user_data = result.get("data") or {}

                    # Restore account details after login
                    user_email = (
                        user_data.get("email")
                        or email.strip()
                    )

                    user_name = (
                        user_data.get("displayName")
                        or user_data.get("name")
                        or user_email.split("@")[0]
                    )

                    user_data["email"] = user_email
                    user_data["displayName"] = user_name

                    user_data["localId"] = (
                        user_data.get("localId")
                        or user_data.get("uid")
                        or ""
                    )

                    st.session_state.logged_in = True
                    st.session_state.user = user_data
                    st.session_state.signup_name = user_name
                    st.session_state.page = "Dashboard"

                    clear_analysis()

                    st.success(f"Welcome back, {user_name}!")

                    st.rerun()

                else:

                    error_message = (
                        result.get(
                            "error",
                            "Login failed. Please try again."
                        )
                        if isinstance(result, dict)
                        else "Firebase returned an unexpected response."
                    )

                    st.error(error_message)


        else:
                   error_message = (
                        result.get("error", "Account creation failed.")
                        if isinstance(result, dict)
                        else "Firebase returned an unexpected response."
                    )
        st.error(error_message)


# ==================================================
# 7. LOGIN
# ==================================================


def show_login():

    st.title("🔐 Welcome Back")

    st.caption(
        "Login to access your developer workspace."
    )

    if st.button("← Back to Home"):
        st.session_state.page = "Home"
        st.rerun()

    with st.form("login_form"):

        email = st.text_input("Email Address")

        password = st.text_input(
            "Password",
            type="password"
        )

        submitted = st.form_submit_button(
            "Login",
            use_container_width=True
        )

        if submitted:

            if not email.strip() or not password:
                st.warning("Enter email and password.")

            else:

                with st.spinner("Signing in..."):
                    result = login_user(
                        email.strip(),
                        password
                    )

                if isinstance(result, dict) and result.get("success"):

                    user_data = result.get("data") or {}

                    user_data["email"] = (
                        user_data.get("email") or email.strip()
                    )

                    user_data["displayName"] = (
                        user_data.get("displayName") or ""
                    )

                    user_data["localId"] = (
                        user_data.get("localId")
                        or user_data.get("uid")
                        or ""
                    )

                    st.session_state.logged_in = True
                    st.session_state.user = user_data
                    st.session_state.signup_name = user_data["displayName"]
                    st.session_state.page = "Dashboard"

                    clear_analysis()

                    st.success("Login successful!")
                    st.rerun()

                else:

                    error_message = (
                        result.get("error", "Login failed. Please try again.")
                        if isinstance(result, dict)
                        else "Firebase returned an unexpected response."
                    )

                    st.error(error_message)



# ==================================================
# 8. AI PROJECT ANALYZER
# ==================================================

def show_project_analyzer():

    st.title("🚀 AI Project Analyzer")

    st.caption(
        "Generate a Python project, detect bugs, generate tests, "
        "analyze code quality and safely review AI code suggestions."
    )

    task = st.text_area(
        "Describe the software project you want to build",
        value="",
        placeholder=(
            "Example: Build a Python Library Management System "
            "with add books, search books, issue books and return books."
        ),
        height=120,
        key="analysis_task"
    )

    if st.button(
        "⚡ GENERATE PROJECT & RUN FULL ANALYSIS",
        type="primary",
        use_container_width=True
    ):

        if not task.strip():

            st.warning(
                "Please describe the software project you want to build."
            )

        else:

            clear_analysis()

            output = io.StringIO()

            try:

                with st.spinner(
                    "AI Agent is generating your project and analyzing it..."
                ):

                    agent = SoftwareDeveloperAgent()

# Save the same agent instance for the chatbot
                    st.session_state.agent = agent

                    with redirect_stdout(output):

                     results = agent.run(task.strip())

                st.session_state.analysis_output = output.getvalue()

                if not isinstance(results, dict):

                    results = {}

                st.session_state.analysis_results = results

                # ---------------------------------------------
                # SAVE GENERATED PROJECT PATH
                # ---------------------------------------------

                generated_path = agent.generated_project_path

                if generated_path:

                    project_path = Path(
                        generated_path
                    ).resolve()

                else:

                    project_path = None

                if (
                    project_path
                    and project_path.is_dir()
                    and results.get("generation_report")
                ):

                    st.session_state.project_path = str(
                        project_path
                    )

                    target_file = agent.get_target_file()

                    st.session_state.target_file = target_file

                else:

                    st.session_state.project_path = None

                    st.session_state.target_file = None

                # ---------------------------------------------
                # FIND SUGGESTED CODE
                # ---------------------------------------------

                if (
                    st.session_state.project_path
                    and st.session_state.target_file
                ):

                    project_path = Path(
                        st.session_state.project_path
                    )

                    target_file = Path(
                        st.session_state.target_file
                    )

                    original_file = (
                        project_path / target_file
                    )

                    suggested_file = (
                        project_path
                        / "review"
                        / f"suggested_{target_file.name}"
                    )

                    st.session_state.suggested_file = str(
                        suggested_file
                    )

                    if (
                        original_file.is_file()
                        and suggested_file.is_file()
                    ):

                        original_code = original_file.read_text(
                            encoding="utf-8"
                        )

                        suggested_code = suggested_file.read_text(
                            encoding="utf-8"
                        )

                        is_valid, message = validate_suggested_code(
                            original_code,
                            suggested_code
                        )

                        st.session_state.validation_result = (
                            is_valid,
                            message
                        )

                        if is_valid:

                            st.session_state.suggested_code = (
                                suggested_code
                            )

                    else:

                        st.session_state.validation_result = (
                            False,
                            "Original or suggested code file was not found."
                        )

                else:

                    st.session_state.validation_result = (
                        False,
                        "Project generation failed or project path is unavailable."
                    )

                # ---------------------------------------------
                # INITIAL APPROVAL STATUS
                # ---------------------------------------------

                results["approval_status"] = (
                    "Pending"
                    if st.session_state.suggested_code
                    else "Not Available"
                )

                results["code_modified"] = False

                results["backup_path"] = None

                results["post_fix_tests"] = None

                results["rollback_result"] = None

                st.session_state.analysis_results = results

                st.session_state.analysis_completed = True

                refresh_final_report()

            except Exception as error:

                st.session_state.analysis_output = output.getvalue()

                st.session_state.analysis_error = str(error)

    # ==================================================
    # DISPLAY ANALYSIS RESULTS
    # ==================================================

    if st.session_state.analysis_completed:

        st.divider()

        st.subheader("📋 AI Analysis Report")

        st.success("Project analysis completed.")

        if st.session_state.project_path:

            st.info(
                f"Generated project location: "
                f"{st.session_state.project_path}"
            )

        with st.expander(
            "View Complete Analysis",
            expanded=True
        ):

            st.code(
                st.session_state.analysis_output,
                language="text"
            )

        # ==================================================
        # AI SUGGESTED CODE
        # ==================================================

        if st.session_state.suggested_code:

            st.divider()

            st.subheader("✨ AI Suggested Code")

            st.code(
                st.session_state.suggested_code,
                language="python"
            )

            is_valid, message = (
                st.session_state.validation_result
            )

            if is_valid:

                st.success(message)

                st.warning(
                    "Review the suggested code carefully before approval."
                )

                col1, col2 = st.columns(2)

                # ---------------------------------------------
                # APPROVE AND APPLY
                # ---------------------------------------------

                with col1:

                    if st.button(
                        "✅ APPROVE & APPLY FIX",
                        type="primary",
                        use_container_width=True
                    ):

                        try:

                            project_path = Path(
                                st.session_state.project_path
                            )

                            target_file = (
                                st.session_state.target_file
                            )

                            original_file = (
                                project_path / target_file
                            )

                            suggested_file = Path(
                                st.session_state.suggested_file
                            )

                            if not original_file.is_file():

                                st.error(
                                    "Original project file not found."
                                )

                            elif not suggested_file.is_file():

                                st.error(
                                    "Suggested code file not found."
                                )

                            else:

                                original_code = original_file.read_text(
                                    encoding="utf-8"
                                )

                                suggested_code = suggested_file.read_text(
                                    encoding="utf-8"
                                )

                                # Revalidate before applying.
                                valid, validation_message = (
                                    validate_suggested_code(
                                        original_code,
                                        suggested_code
                                    )
                                )

                                if not valid:

                                    st.error(validation_message)

                                else:

                                    with st.spinner(
                                        "Applying approved code fix..."
                                    ):

                                        result = apply_approved_fix(
                                            str(project_path),
                                            target_file
                                        )

                                    result = str(result)

                                    st.session_state.fix_result = result

                                    if result.startswith(
                                        "Approved fix applied successfully!"
                                    ):

                                        results = (
                                            st.session_state.analysis_results
                                            or {}
                                        )

                                        results["approval_status"] = "Approved"

                                        results["code_modified"] = True

                                        backup_name = get_backup_name(
                                            result
                                        )

                                        if backup_name:

                                            backup_path = (
                                                project_path
                                                / "backups"
                                                / backup_name
                                            )

                                            results["backup_path"] = str(
                                                backup_path
                                            )

                                            # Run tests after applying fix.
                                            with st.spinner(
                                                "Running tests on updated project..."
                                            ):

                                                test_result = run_tests(
                                                    str(project_path)
                                                )

                                            test_result = str(test_result)

                                            st.session_state.test_result = (
                                                test_result
                                            )

                                            results["post_fix_tests"] = (
                                                test_result
                                            )

                                            # All tests passed.
                                            if (
                                                "Pytest exit code: 0"
                                                in test_result
                                            ):

                                                st.session_state.rollback_result = None

                                                results["rollback_result"] = (
                                                    "Not required. All tests passed."
                                                )

                                                st.success(
                                                    "All tests passed. "
                                                    "Updated code has been retained."
                                                )

                                            # Tests failed: restore backup.
                                            else:

                                                with st.spinner(
                                                    "Tests failed. Restoring original code..."
                                                ):

                                                    rollback_result = (
                                                        restore_backup(
                                                            str(project_path),
                                                            target_file,
                                                            backup_name
                                                        )
                                                    )

                                                rollback_result = str(
                                                    rollback_result
                                                )

                                                st.session_state.rollback_result = (
                                                    rollback_result
                                                )

                                                results["rollback_result"] = (
                                                    rollback_result
                                                )

                                                if (
                                                    "success"
                                                    in rollback_result.lower()
                                                    or "restored"
                                                    in rollback_result.lower()
                                                ):

                                                    results["approval_status"] = (
                                                        "Rolled Back"
                                                    )

                                                    results["code_modified"] = False

                                                    st.warning(
                                                        "Tests failed. "
                                                        "Original code was restored."
                                                    )

                                                else:

                                                    results["approval_status"] = (
                                                        "Rollback Failed"
                                                    )

                                                    st.error(
                                                        "Tests failed and automatic "
                                                        "rollback could not be confirmed."
                                                    )

                                        else:

                                            results["approval_status"] = (
                                                "Applied - Backup Not Found"
                                            )

                                            results["backup_path"] = None

                                            st.warning(
                                                "Fix applied, but backup could "
                                                "not be identified. Post-fix "
                                                "verification was skipped."
                                            )

                                        st.session_state.analysis_results = (
                                            results
                                        )

                                        refresh_final_report()

                                    else:

                                        st.error(
                                            "The approved fix was not applied. "
                                            "Check the result below."
                                        )

                            st.rerun()

                        except Exception as error:

                            st.session_state.analysis_error = str(error)

                            st.error(
                                f"Unable to apply fix: {error}"
                            )

                # ---------------------------------------------
                # REJECT AND GENERATE NEW SUGGESTION
                # ---------------------------------------------

                with col2:

                    if st.button(
                        "❌ REJECT & GENERATE NEW SUGGESTION",
                        use_container_width=True
                    ):

                        try:

                            project_path = Path(
                                st.session_state.project_path
                            )

                            target_file = Path(
                                st.session_state.target_file
                            )

                            original_file = (
                                project_path / target_file
                            )

                            suggested_file = Path(
                                st.session_state.suggested_file
                            )

                            if not original_file.is_file():

                                st.error(
                                    "Original source file was not found."
                                )

                            else:

                                # Read original source without changing it.
                                original_code = original_file.read_text(
                                    encoding="utf-8"
                                )

                                previous_suggestion = (
                                    st.session_state.suggested_code
                                )

                                results = (
                                    st.session_state.analysis_results or {}
                                )

                                bug_report = results.get(
                                    "bug_report",
                                    "No bug report available."
                                )

                                with st.spinner(
                                    "Gemini is generating a new alternative suggestion..."
                                ):

                                    agent = SoftwareDeveloperAgent()

                                    agent.project_path = str(project_path)

                                    agent.target_file = str(target_file)

                                    if not agent.code_fixer:

                                        st.error(
                                            "Gemini CodeFixer is unavailable. "
                                            "Check your API configuration."
                                        )

                                    else:

                                        new_suggestion = (
                                            agent.code_fixer.suggest_alternative_fix(
                                                source_code=original_code,
                                                previous_suggestion=previous_suggestion,
                                                bug_report=bug_report,
                                                rejection_feedback=(
                                                    "The user rejected the previous "
                                                    "suggestion. Generate a different "
                                                    "and improved solution."
                                                )
                                            )
                                        )

                                        if (
                                            not isinstance(new_suggestion, str)
                                            or new_suggestion.startswith(
                                                "[AI_FIX_FAILED]"
                                            )
                                        ):

                                            st.error(
                                                str(new_suggestion)
                                            )

                                        else:

                                            valid, validation_message = (
                                                validate_suggested_code(
                                                    original_code,
                                                    new_suggestion
                                                )
                                            )

                                            if not valid:

                                                st.error(
                                                    "New suggestion failed validation: "
                                                    + str(validation_message)
                                                )

                                            else:

                                                # Save the new suggestion.
                                                save_result = (
                                                    agent.save_code_suggestion(
                                                        new_suggestion
                                                    )
                                                )

                                                if (
                                                    isinstance(save_result, str)
                                                    and any(
                                                        word in save_result.lower()
                                                        for word in (
                                                            "error",
                                                            "failed",
                                                            "failure"
                                                        )
                                                    )
                                                ):

                                                    st.error(save_result)

                                                elif not suggested_file.is_file():

                                                    st.error(
                                                        "New suggestion file was not saved."
                                                    )

                                                else:

                                                    saved_code = (
                                                        suggested_file.read_text(
                                                            encoding="utf-8"
                                                        )
                                                    )

                                                    # Ensure the saved code is
                                                    # actually the new suggestion.
                                                    if (
                                                        saved_code.strip()
                                                        != new_suggestion.strip()
                                                    ):

                                                        st.error(
                                                            "The saved suggestion "
                                                            "does not match the new "
                                                            "AI response."
                                                        )

                                                    else:

                                                        st.session_state.suggested_code = (
                                                            saved_code
                                                        )

                                                        st.session_state.validation_result = (
                                                            True,
                                                            "New alternative suggestion "
                                                            "generated and validated successfully."
                                                        )

                                                        results["approval_status"] = (
                                                            "New Suggestion Pending Review"
                                                        )

                                                        results["code_modified"] = False

                                                        results["backup_path"] = None

                                                        st.session_state.analysis_results = (
                                                            results
                                                        )

                                                        st.session_state.fix_result = None

                                                        st.session_state.test_result = None

                                                        st.session_state.rollback_result = None

                                                        refresh_final_report()

                                                        st.success(
                                                            "Previous suggestion rejected. "
                                                            "A new AI suggestion is ready "
                                                            "for your review!"
                                                        )

                                                        st.rerun()

                        except Exception as error:

                            st.error(
                                f"Unable to generate alternative suggestion: {error}"
                            )

            else:

                st.error(message)

                st.info(
                    "Suggested code cannot be approved because validation failed."
                )

        # ==================================================
        # FIX RESULT
        # ==================================================

        if st.session_state.fix_result:

            st.divider()

            st.subheader("🛠️ Code Fix Result")

            st.code(
                st.session_state.fix_result,
                language="text"
            )

        # ==================================================
        # POST-FIX TEST RESULTS
        # ==================================================

        if st.session_state.test_result:

            st.subheader("🧪 Post-Fix Test Results")

            st.code(
                st.session_state.test_result,
                language="text"
            )

            if (
                "Pytest exit code: 0"
                in st.session_state.test_result
            ):

                st.success(
                    "All tests passed. Updated code has been retained."
                )

            else:

                st.error(
                    "Some tests failed after the fix."
                )

                if st.session_state.rollback_result:

                    st.subheader("🔄 Automatic Rollback")

                    st.code(
                        st.session_state.rollback_result,
                        language="text"
                    )

        # ==================================================
        # FINAL REPORT
        # ==================================================

        show_final_report()

    # ==================================================
    # ANALYSIS ERROR
    # ==================================================

    if st.session_state.analysis_error:

        st.error(
            f"Analysis error: {st.session_state.analysis_error}"
        )
# ==================================================
# 9. FINAL REPORT DISPLAY AND DOWNLOAD
# ==================================================

def show_final_report():

    report = st.session_state.get("final_report", "")

    if not report:
        return

    st.divider()

    st.subheader("📑 Final Software Analysis Report")

    st.caption(
        "This report includes analysis, code review, approval, "
        "testing and rollback information."
    )

    with st.expander(
        "📄 View Complete Final Report",
        expanded=True
    ):

        st.text(report)

    col1, col2 = st.columns(2)

    with col1:

        st.download_button(
            label="📥 Download TXT Report",
            data=report,
            file_name="CODEMIND_AI_Final_Report.txt",
            mime="text/plain",
            use_container_width=True
        )

    with col2:

        try:

            pdf_data = create_pdf_report(report)

            st.download_button(
                label="📥 Download PDF Report",
                data=pdf_data,
                file_name="CODEMIND_AI_Final_Report.pdf",
                mime="application/pdf",
                use_container_width=True
            )

        except ImportError:

            st.warning(
                "PDF support requires ReportLab. "
                "Install it using: pip install reportlab"
            )

        except Exception as error:

            st.error(
                f"Unable to generate PDF: {error}"
            )


# ==================================================
# ==================================================
# 10. DASHBOARD
# ==================================================
# ==================================================
# 10. DASHBOARD
# ==================================================

def get_generated_projects():
    """Return saved project folders, newest first."""
    projects_root = Path(__file__).resolve().parent / "generated_projects"

    if not projects_root.exists():
        return []

    projects = [
        folder for folder in projects_root.iterdir()
        if folder.is_dir()
    ]
    return sorted(
        projects,
        key=lambda folder: folder.stat().st_mtime,
        reverse=True
    )


def make_project_zip(project_path):
    """Create an in-memory ZIP file for a generated project."""
    project_path = Path(project_path)
    buffer = io.BytesIO()

    excluded_parts = {
        "__pycache__", ".pytest_cache", ".venv", "venv",
        "node_modules", ".git"
    }

    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for file_path in project_path.rglob("*"):
            if not file_path.is_file():
                continue

            relative_path = file_path.relative_to(project_path)

            if any(part in excluded_parts for part in relative_path.parts):
                continue

            archive.write(file_path, arcname=relative_path.as_posix())

    buffer.seek(0)
    return buffer.getvalue()


def show_dashboard():

    user = st.session_state.user or {}

    name = (
        st.session_state.signup_name
        or user.get("displayName")
        or user.get("email", "Developer").split("@")[0]
    )

    st.html("""
    <div class="dashboard-banner">
        <p>✦ AI SOFTWARE ENGINEERING WORKSPACE</p>
        <h1>Welcome to Your AI Developer Studio</h1>
        <p>
            Analyze. Debug. Test. Improve.
            Build smarter software with AI.
        </p>
    </div>
    """)

    st.subheader(f"Hello, {name} 👋")
    st.caption("Your intelligent development command center.")

    projects = get_generated_projects()
    latest_results = st.session_state.get("analysis_results") or {}

    issue_text = str(latest_results.get("bug_report") or "")
    issue_match = re.search(
        r"Potential issues found:\\s*(\\d+)",
        issue_text,
        re.IGNORECASE
    )
    issue_count = int(issue_match.group(1)) if issue_match else 0

    test_text = str(latest_results.get("test_execution") or "")
    test_match = re.search(r"(\\d+)\\s+passed", test_text, re.IGNORECASE)
    passed_count = int(test_match.group(1)) if test_match else 0

    c1, c2, c3 = st.columns(3)
    c1.metric("📁 Saved Projects", len(projects))
    c2.metric("🐞 Issues (latest analysis)", issue_count)
    c3.metric("🧪 Tests Passed (latest analysis)", passed_count)

    st.caption(
        "Saved Projects counts folders on disk. Issues and Tests Passed "
        "refer to the latest analysis in this active session."
    )

    st.divider()
    st.subheader("⚡ Quick Actions")

    quick1, quick2 = st.columns(2)
    with quick1:
        if st.button(
            "🚀 Start New Analysis",
            type="primary",
            use_container_width=True
        ):
            st.session_state.page = "Project Analyzer"
            st.rerun()
    with quick2:
        if st.button(
            "📄 View Final Report",
            use_container_width=True
        ):
            st.session_state.page = "Final Report"
            st.rerun()

    st.write("")
    st.subheader("🧰 Development Toolkit")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.html("""
        <div class="tool-card">
            <h3>🔍 Bug Intelligence</h3>
            <p>Find potential bugs in your codebase.</p>
        </div>
        """)

    with col2:
        st.html("""
        <div class="tool-card">
            <h3>🧪 Test Studio</h3>
            <p>Generate and execute automated test cases.</p>
        </div>
        """)

    with col3:
        st.html("""
        <div class="tool-card">
            <h3>✨ AI Code Reviewer</h3>
            <p>Review and improve suggested code.</p>
        </div>
        """)

    col4, col5, col6 = st.columns(3)

    with col4:
        st.html("""
        <div class="tool-card">
            <h3>📊 Code Analytics</h3>
            <p>Understand code quality and structure.</p>
        </div>
        """)

    with col5:
        st.html("""
        <div class="tool-card">
            <h3>🔗 Impact Analyzer</h3>
            <p>Analyze the impact of code changes.</p>
        </div>
        """)

    with col6:
        st.html("""
        <div class="tool-card">
            <h3>🛡️ Safe Code Fixer</h3>
            <p>Validate, approve and apply code fixes.</p>
        </div>
        """)

    st.divider()
    st.subheader("📂 My Projects / Project History")

    if not projects:
        st.info(
            "No generated projects found yet. Create a project from "
            "Project Analyzer and it will appear here."
        )
    else:
        st.write(f"**{len(projects)} saved project(s) found.**")

        for index, project in enumerate(projects):
            project_files = sorted(
                file_path for file_path in project.rglob("*")
                if file_path.is_file()
                and not any(
                    part in {
                        "__pycache__", ".pytest_cache", ".venv",
                        "venv", "node_modules", ".git"
                    }
                    for part in file_path.relative_to(project).parts
                )
            )

            with st.expander(
                f"📁 {project.name}  ·  {len(project_files)} file(s)",
                expanded=(index == 0)
            ):
                st.caption(f"Location: {project}")

                                # ==========================================
                # RENAME AND DELETE PROJECT
                # ==========================================

               
                # ==========================================
                # PROJECT MANAGEMENT
                # ==========================================

                st.markdown("### ⚙️ Project Management")

                action_col1, action_col2 = st.columns(2)

                with action_col1:

                    new_name = st.text_input(
                        "Rename Project",
                        value=project.name,
                        key=f"rename_input_{index}"
                    )

                    if st.button(
                        "✏️ Rename Project",
                        key=f"rename_btn_{index}",
                        use_container_width=True
                    ):

                        new_name = new_name.strip()
                        invalid_chars = '<>:"/\\|?*'

                        if not new_name or new_name in {".", ".."}:
                            st.error("Enter a valid project name.")

                        elif any(char in invalid_chars for char in new_name):
                            st.error("Project name contains invalid characters.")

                        elif new_name == project.name:
                            st.info("Project name is unchanged.")

                        elif (project.parent / new_name).exists():
                            st.error("A project with this name already exists.")

                        else:
                            try:
                                project.rename(project.parent / new_name)
                                st.success("Project renamed successfully!")
                                st.rerun()

                            except OSError as error:
                                st.error(f"Rename failed: {error}")

                with action_col2:

                    confirm_delete = st.checkbox(
                        "Confirm deletion",
                        key=f"confirm_delete_{index}"
                    )

                    if st.button(
                        "🗑️ Delete Project",
                        key=f"delete_btn_{index}",
                        use_container_width=True
                    ):

                        if not confirm_delete:
                            st.warning("Please confirm before deleting.")

                        else:
                            try:
                                shutil.rmtree(project)
                                st.success("Project deleted successfully!")
                                st.rerun()

                            except OSError as error:
                                st.error(f"Delete failed: {error}")

                # ==========================================
                # PROJECT FILES AND CONTENT PREVIEW
                # ==========================================

                st.markdown("### 📂 Project Files")

                if not project_files:

                    st.info("This project folder contains no files.")

                else:

                    for file_index, file_path in enumerate(project_files):

                        relative_path = file_path.relative_to(project)

                        with st.expander(
                            f"📄 {relative_path.as_posix()}",
                            expanded=False
                        ):

                            try:

                                file_content = file_path.read_bytes()

                                try:

                                    text_content = file_content.decode("utf-8")

                                    if file_path.suffix.lower() == ".md":

                                        st.markdown(text_content)

                                    else:

                                        language = {
                                            ".py": "python",
                                            ".js": "javascript",
                                            ".html": "html",
                                            ".css": "css",
                                            ".json": "json",
                                            ".sql": "sql",
                                            ".java": "java",
                                            ".txt": "text",
                                            ".xml": "xml",
                                            ".yaml": "yaml",
                                            ".yml": "yaml"
                                        }.get(
                                            file_path.suffix.lower(),
                                            "text"
                                        )

                                        st.code(
                                            text_content,
                                            language=language
                                        )

                                except UnicodeDecodeError:

                                    st.info(
                                        "Binary file included in project ZIP."
                                    )

                            except OSError as error:

                                st.error(
                                    f"Unable to read file: {error}"
                                )

                    # ==========================================
                    # DOWNLOAD COMPLETE PROJECT
                    # ==========================================

                    zip_data = make_project_zip(project)

                    st.download_button(
                        label="📦 Download Complete Project",
                        data=zip_data,
                        file_name=f"{project.name}.zip",
                        mime="application/zip",
                        key=f"download_complete_project_{index}",
                        use_container_width=True
                    )



# 11. PROFILE
# ==================================================

def show_profile():

    user = st.session_state.get("user") or {}

    name = (
        user.get("displayName")
        or st.session_state.get("signup_name")
        or user.get("email", "Developer").split("@")[0]
    )

    email = user.get("email", "")
    id_token = user.get("idToken", "")

    # ---------------- PROFILE HEADER ----------------

    st.html("""
    <div class="profile-banner">
        <p style="color:#c4b5fd; letter-spacing:3px;">
            ACCOUNT CENTER
        </p>
        <h1 style="color:white;">
            My Profile
        </h1>
    </div>
    """)

    # ---------------- PROFILE OVERVIEW ----------------

    c1, c2 = st.columns([1, 2])

    with c1:

        st.markdown(
            "<h1 style='text-align:center;font-size:80px;'>👩‍💻</h1>",
            unsafe_allow_html=True
        )

        st.markdown(
            f"<h3 style='text-align:center;'>{escape(name)}</h3>",
            unsafe_allow_html=True
        )

        st.markdown(
            "<p style='text-align:center;color:#38bdf8;'>"
            "● Active Account</p>",
            unsafe_allow_html=True
        )

    with c2:

        st.text_input(
            "Registered Email",
            value=email,
            disabled=True,
            key="profile_display_email"
        )

    st.divider()

    # ---------------- EDIT PROFILE ----------------

    st.subheader("✏️ Change Name")

    with st.form("edit_profile_form"):

        new_name = st.text_input(
            "Full Name",
            value=name,
            max_chars=60
        )

        update_name = st.form_submit_button(
            "Save Changes",
            use_container_width=True
        )

        if update_name:

            new_name = new_name.strip()

            if not new_name:
                st.error("Please enter your name.")

            elif new_name == name:
                st.info("No changes made.")

            elif not id_token:
                st.error("Please log in again.")

            else:

                with st.spinner("Updating name..."):

                    result = update_display_name(
                        id_token,
                        new_name
                    )

                if result.get("success"):

                    updated_data = result.get("data") or {}

                    user.update(updated_data)
                    user["displayName"] = new_name

                    st.session_state.user = user
                    st.session_state.signup_name = new_name

                    st.success("Name updated successfully!")
                    st.rerun()

                else:
                    st.error(
                        result.get("error", "Unable to update name.")
                    )

    st.divider()

    # ---------------- CHANGE PASSWORD ----------------

    st.subheader("🔐 Change Password")

    with st.form("change_password_form", clear_on_submit=True):

        current_password = st.text_input(
            "Current Password",
            type="password",
            placeholder="Enter current password"
        )

        new_password = st.text_input(
            "New Password",
            type="password",
            placeholder="Enter new password"
        )

        confirm_password = st.text_input(
            "Confirm New Password",
            type="password",
            placeholder="Confirm new password"
        )

        change_password_button = st.form_submit_button(
            "Update Password",
            use_container_width=True
        )

        if change_password_button:

            if not current_password or not new_password or not confirm_password:
                st.error("Please fill in all fields.")

            elif len(new_password) < 6:
                st.error("Password must contain at least 6 characters.")

            elif new_password != confirm_password:
                st.error("Passwords do not match.")

            elif current_password == new_password:
                st.error("New password must be different.")

            elif not email:
                st.error("Email is missing. Please log in again.")

            else:

                with st.spinner("Updating password..."):

                    result = change_password(
                        email,
                        current_password,
                        new_password
                    )

                if result.get("success"):

                    updated_data = result.get("data") or {}

                    if updated_data.get("idToken"):
                        user["idToken"] = updated_data["idToken"]

                    if updated_data.get("refreshToken"):
                        user["refreshToken"] = updated_data["refreshToken"]

                    st.session_state.user = user

                    st.success("Password changed successfully!")

                else:
                    st.error(
                        result.get("error", "Unable to change password.")
                    )


# ==================================================
# 12. SIDEBAR NAVIGATION
# ==================================================

def show_sidebar():

    with st.sidebar:

        st.markdown(
            """
            <div class="sidebar-brand">
                <div class="codemind-logo-wrap">
                    <svg width="92" height="66" viewBox="0 0 184 132" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="CODEMIND AI logo">
                        <defs>
                            <linearGradient id="cmSilver" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ffffff"/><stop offset=".48" stop-color="#94a3b8"/><stop offset="1" stop-color="#e2e8f0"/></linearGradient>
                            <linearGradient id="cmGold" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fde68a"/><stop offset=".55" stop-color="#d97706"/><stop offset="1" stop-color="#fef3c7"/></linearGradient>
                        </defs>
                        <text x="14" y="91" font-size="88" font-weight="900" font-family="Arial,sans-serif" fill="url(#cmSilver)" letter-spacing="-12">CM</text>
                        <path d="M12 104 C54 126 131 115 164 52" fill="none" stroke="url(#cmGold)" stroke-width="7" stroke-linecap="round"/>
                        <path d="M151 48 L166 45 L161 61" fill="none" stroke="#fbbf24" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
                        <path d="M151 17 L155 28 L166 32 L155 36 L151 47 L147 36 L136 32 L147 28 Z" fill="#fde68a"/>
                    </svg>
                </div>
                <h2>CODEMIND <span style="color:#fbbf24">AI</span></h2>
                <p>INTELLIGENT CODING • DEBUGGING • REVIEWING</p>
            </div>
            """,
            unsafe_allow_html=True
        )

        user = st.session_state.user or {}

        name = (
            st.session_state.signup_name
            or user.get("displayName")
            or user.get("email", "Developer").split("@")[0]
        )

        email = user.get("email", "Account active")

        st.markdown(
            f"""
            <div class="sidebar-user">
                <div class="sidebar-user-label">Signed in as</div>
                <div class="sidebar-user-name">👋 {escape(str(name))}</div>
                <div class="sidebar-user-email">{escape(str(email))}</div>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown(
            '<div class="sidebar-section-label">WORKSPACE</div>',
            unsafe_allow_html=True
        )

        pages = [
            ("📊", "Dashboard"),
            ("🚀", "Project Analyzer"),
            ("📄", "Final Report"),
            ("👤", "My Profile")
        ]

        for icon, page in pages:

            if st.button(
                f"{icon}  {page}",
                key=f"nav_{page}",
                use_container_width=True,
                type=(
                    "primary"
                    if st.session_state.page == page
                    else "secondary"
                )
            ):
                st.session_state.page = page
                st.rerun()

        st.markdown(
            '<div class="sidebar-section-label">ACCOUNT</div>',
            unsafe_allow_html=True
        )

        if st.button(
            "🏠  Home",
            key="sidebar_home",
            use_container_width=True
        ):
            st.session_state.page = "Home"
            st.rerun()

        if st.button(
            "🚪  Logout",
            key="sidebar_logout",
            use_container_width=True
        ):
            st.session_state.logged_in = False
            st.session_state.user = None
            st.session_state.signup_name = ""
            st.session_state.page = "Home"
            clear_analysis()
            st.rerun()

        st.markdown(
            """
            <div style="
                margin-top:18px;
                padding:12px 8px 4px;
                border-top:1px solid #293954;
                text-align:center;
                color:#718096;
                font-size:11px;
                line-height:1.7;
            ">
                Built with Python • Streamlit • Gemini AI
                <br>CODEMIND AI Workspace
            </div>
            """,
            unsafe_allow_html=True
        )


# ==================================================
# 13. APPLICATION ROUTING
# ==================================================


def main():

    # Initialize AI Agent
    if "agent" not in st.session_state:
        st.session_state.agent = SoftwareDeveloperAgent()

    # Initialize project path
    if "project_path" not in st.session_state:
        st.session_state.project_path = None

    # Public pages
    if not st.session_state.logged_in:

        if st.session_state.page == "Signup":
            show_signup()

        elif st.session_state.page == "Login":
            show_login()

        else:
            show_homepage()

    # Authenticated pages
    else:

        show_sidebar()

        if st.session_state.page == "Dashboard":
            show_dashboard()

        elif st.session_state.page == "Project Analyzer":
            show_project_analyzer()

        elif st.session_state.page == "Final Report":
            show_final_report()

            if not st.session_state.get("final_report"):
                st.info(
                    "Run a project analysis first to generate your final report."
                )

        elif st.session_state.page == "My Profile":
            show_profile()

        elif st.session_state.page == "Home":
            show_dashboard()

        else:
            st.session_state.page = "Dashboard"
            show_dashboard()

        # FLOATING AI CHATBOT
        active_project = st.session_state.get("project_path")

        floating_chatbot(
            st.session_state.get("agent"),
            project_path=active_project
        )


# ==================================================
# 14. RUN APPLICATION
# ==================================================

if __name__ == "__main__":
    main()

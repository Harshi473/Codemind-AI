
import streamlit as st
from pathlib import Path
import re


# ==================================================
# READ ACTIVE PROJECT FILES
# ==================================================

def read_project_files(project_path, max_total_chars=50000):

    if not project_path:
        return "No generated project is currently selected."

    try:
        project = Path(project_path).resolve()

        if not project.exists() or not project.is_dir():
            return "The selected project folder does not exist."

        allowed_extensions = {
            ".py", ".html", ".css", ".js",
            ".sql", ".json", ".md", ".txt",
            ".xml", ".yaml", ".yml"
        }

        ignored_dirs = {
            ".git", ".venv", "venv", "__pycache__",
            "node_modules", ".pytest_cache",
            ".streamlit", "site-packages"
        }

        ignored_names = {
            ".env", ".env.local", ".env.production",
            "secrets.toml", "credentials.json",
            "service-account.json",
            "firebase-adminsdk.json"
        }

        file_context = []
        total_chars = 0
        max_files = 15

        for file_path in sorted(project.rglob("*")):

            if not file_path.is_file():
                continue

            # Skip files inside unwanted folders
            if any(part in ignored_dirs for part in file_path.parts):
                continue

            if file_path.name.lower() in ignored_names:
                continue

            if file_path.suffix.lower() not in allowed_extensions:
                continue

            if any(
                word in file_path.name.lower()
                for word in ("secret", "credential", "private_key")
            ):
                continue

            try:
                resolved_file = file_path.resolve()

                # Do not read files outside the selected project
                resolved_file.relative_to(project)

                content = resolved_file.read_text(
                    encoding="utf-8",
                    errors="replace"
                )

                # Redact common secret assignments
                content = re.sub(
                    r'(?im)^(\s*(?:API_KEY|GEMINI_API_KEY|FIREBASE_API_KEY|SECRET_KEY|PASSWORD|ACCESS_TOKEN)\s*=\s*)["\'][^"\']*["\']',
                    r'\1"[REDACTED]"',
                    content
                )

                relative_name = resolved_file.relative_to(project)

                remaining = max_total_chars - total_chars

                if remaining <= 0:
                    break

                content = content[:min(12000, remaining)]

                file_context.append(
                    f"\n\n===== FILE: {relative_name} =====\n"
                    f"{content}"
                )

                total_chars += len(content)

                if len(file_context) >= max_files:
                    break

            except (OSError, ValueError):
                continue

        if not file_context:
            return "No supported source files were found in this project."

        return "\n".join(file_context)

    except Exception as error:
        return f"Unable to read project files: {error}"


# ==================================================
# FLOATING CHATBOT
# ==================================================

def floating_chatbot(agent, project_path=None):

    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    if "chat_open" not in st.session_state:
        st.session_state.chat_open = False

    # Use the active generated project path
    if not project_path and agent:
        project_path = getattr(
            agent,
            "generated_project_path",
            None
        )

    # Clear old chat when active project changes
    current_project = str(project_path or "")

    if st.session_state.get("chat_project_path") != current_project:

        st.session_state.chat_messages = []
        st.session_state.chat_project_path = current_project

    # ==================================================
    # FLOATING CHATBOT CSS
    # ==================================================

    st.markdown("""
    <style>

    .st-key-floating_chat_button {
        position: fixed !important;
        right: 25px !important;
        bottom: 25px !important;
        width: auto !important;
        z-index: 999999 !important;
    }

    .st-key-floating_chat_button button {
        background: linear-gradient(135deg, #713BFF, #A855F7) !important;
        color: white !important;
        border: none !important;
        border-radius: 50px !important;
        padding: 14px 22px !important;
        font-weight: bold !important;
        box-shadow: 0 5px 20px rgba(0,0,0,0.3) !important;
    }

    .st-key-chatbot_panel {
        position: fixed !important;
        right: 25px !important;
        bottom: 100px !important;
        width: 360px !important;
        height: 470px !important;
        z-index: 999998 !important;
        background: #151B2B !important;
        border: 1px solid #7045FF !important;
        border-radius: 15px !important;
        padding: 15px !important;
        box-shadow: 0 5px 30px rgba(0,0,0,0.4) !important;
        overflow-y: auto !important;
    }

    </style>
    """, unsafe_allow_html=True)

    # ==================================================
    # FLOATING BUTTON
    # ==================================================

    if st.button(
        "🤖 CODEMIND AI",
        key="floating_chat_button"
    ):

        st.session_state.chat_open = (
            not st.session_state.chat_open
        )

        st.rerun()

    # ==================================================
    # CHAT WINDOW
    # ==================================================

    if st.session_state.chat_open:

        with st.container(key="chatbot_panel"):

            st.markdown("### 🤖 CODEMIND AI")

            if project_path:
                st.caption(
                    f"Project connected: {Path(project_path).name}"
                )
            else:
                st.caption("General Programming Assistant")

            if st.button("✖ Close", key="close_chat_window"):
                st.session_state.chat_open = False
                st.rerun()

            st.divider()

            # Display chat history
            for message in st.session_state.chat_messages:

                with st.chat_message(message["role"]):
                    st.markdown(message["content"])

            # User input
            with st.form("chatbot_form", clear_on_submit=True):

                question = st.text_input(
                    "Ask about your project...",
                    placeholder="Explain my code, find bugs..."
                )

                send = st.form_submit_button("Send")

            if send and question.strip():

                st.session_state.chat_messages.append({
                    "role": "user",
                    "content": question
                })

                try:

                    if not agent or not getattr(agent, "client", None):

                        answer = (
                            "Gemini AI is unavailable. "
                            "Please check your API key and configuration."
                        )

                    else:

                        # Read active project files
                        project_context = read_project_files(
                            project_path
                        )

                        prompt = f"""
You are CODEMIND AI, an intelligent software development assistant.

You have been given the user's generated project source files.

PROJECT FILE CONTEXT:
{project_context}

USER QUESTION:
{question}

INSTRUCTIONS:
1. First use the supplied project files to answer project-related questions.
2. Mention actual file names and function names when relevant.
3. Explain code in simple English.
4. Identify bugs only when supported by the provided code.
5. Never invent files, functions, errors, or project features.
6. If the available files do not contain enough information, clearly say so.
7. Give practical suggestions and code examples when useful.
8. Never claim that you executed or tested code.
9. If the question is general programming-related, answer it normally.
10. Do not reveal secrets or credentials.

Answer the user's question clearly.
"""

                        response = agent.client.models.generate_content(
                            model=agent.model,
                            contents=prompt
                        )

                        answer = (
                            response.text
                            if response and response.text
                            else "No response generated."
                        )

                except Exception as error:

                    answer = f"Chatbot Error: {error}"

                st.session_state.chat_messages.append({
                    "role": "assistant",
                    "content": answer
                })

                st.rerun()

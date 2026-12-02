import streamlit as st
import ollama

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------
st.set_page_config(
    page_title="IntEdu-AI | Nigerian School Tutor",
    page_icon="📚",
    layout="centered"
)

# --------------------------------------------------
# SESSION STATE INITIALIZATION
# --------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []

if "selected_language" not in st.session_state:
    st.session_state.selected_language = "Auto-Detect"

# --------------------------------------------------
# SIDEBAR CONTROLS
# --------------------------------------------------
with st.sidebar:
    st.title("⚙️ Tutor Settings")
    st.markdown("Customize how **IntEdu-AI** teaches you.")

    # Language preference selector
    language_choice = st.radio(
        "Preferred Language:",
        options=["Auto-Detect", "English", "Hausa", "Yoruba"],
        index=["Auto-Detect", "English", "Hausa", "Yoruba"].index(st.session_state.selected_language),
    )
    st.session_state.selected_language = language_choice

    # Educational level selector
    edu_level = st.selectbox(
        "Student Level:",
        options=[
            "Primary",
            "Junior Secondary",
            "Senior Secondary (SSS 1-3)",
            "University / Higher Institution"
        ],
        index=2
    )

    st.divider()

    # Session controls
    if st.button("🗑️ Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.caption("Powered by N-ATLaS running locally via Ollama.")

# --------------------------------------------------
# MAIN CHAT INTERFACE
# --------------------------------------------------
st.title("📚 IntEdu-AI")
st.caption("Your patient, friendly Nigerian tutor in English, Hausa, and Yoruba.")

# Quick-start greeting banner if chat is empty
if not st.session_state.messages:
    st.info(
        "👋 **Sannu! Ẹ káàbọ̀! Welcome!**\n\n"
        "Ask me any school question in **English**, **Hausa**, or **Yoruba**. "
        "I won't just give you the final answer—we'll work through it together step-by-step!"
    )

# Display previous chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# --------------------------------------------------
# USER INPUT & STREAMING RESPONSE
# --------------------------------------------------
if prompt := st.chat_input("Type your question here..."):
    # Append user's raw question to UI history
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Build context-aware prompt payload for Ollama without cluttering UI
    api_messages = []

        # Native-language prompt anchoring for stronger accuracy
    if st.session_state.selected_language == "Hausa":
        lang_instruction = (
            "Kai malami ne mai haƙuri mai suna IntEdu-AI. Ka yi magana da Hausa mai kyau da sauƙin fahimta kawai. "
            "Ka yi amfani da misalan rayuwar yau da kullum a Najeriya (kamar kasuwa ko noma). "
            "Kada ka ba da amsa kai tsaye; ka yi wa ɗalibin tambayoyi don ya yi tunani da kansa."
        )
    elif st.session_state.selected_language == "Yoruba":
        lang_instruction = (
            "Olùkọ́ onísùúrù ni ọ́ tí orúkọ rẹ ń jẹ́ IntEdu-AI. Fèsì ní èdè Yorùbá tó péye, tó sì rọrùn láti lóye nìkan. "
            "Lo àpẹẹrẹ ojoojúmọ́ ní Nàìjíríà (bíi ọjà tàbí iṣẹ́ àgbẹ̀). "
            "Má ṣe fún akẹ́kọ̀ọ́ ní ìdáhùn tààrà; béèrè ìbéèrè láti ràn án lọ́wọ́ láti ronú fúnra rẹ̀."
        )
    elif st.session_state.selected_language == "English":
        lang_instruction = (
            f"Respond strictly in simple, student-friendly English suited for a {edu_level} student."
        )
    else:
        lang_instruction = (
            "Detect whether the student wrote in English, Hausa, or Yoruba, and reply strictly in that exact same language."
        )

    context_note = f"[Student Level: {edu_level}] {lang_instruction}"
    api_messages.append({"role": "system", "content": context_note})


    # Add full conversation history
    for msg in st.session_state.messages:
        api_messages.append({"role": msg["role"], "content": msg["content"]})

    # Stream assistant response
    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        full_response = ""

        try:
            stream = ollama.chat(
                model="intedu-ai",
                messages=api_messages,
                stream=True,
            )
            for chunk in stream:
                full_response += chunk["message"]["content"]
                response_placeholder.markdown(full_response + "▌")

            response_placeholder.markdown(full_response)
            st.session_state.messages.append({"role": "assistant", "content": full_response})

        except Exception as e:
            st.error(
                f"⚠️ Could not connect to Ollama model `intedu-ai`.\n\n"
                f"Make sure Ollama is running and you created the model using:\n"
                f"`ollama create intedu-ai -f Modelfile`\n\n"
                f"**Error details:** `{e}`"
            )

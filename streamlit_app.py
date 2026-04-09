import streamlit as st
from google import genai
import tempfile
import os

st.title("HRI Study Critique")
st.write(
    "Upload an HRI study design as a PDF or paste as plaintext, Gemini will provide feedback on your study design. "
    "Get a Gemini API key at [Google AI Studio](https://aistudio.google.com/app/apikey)."
)

GOOGLE_API_KEY = st.text_input("Google Gemini API Key", type="password")
if not GOOGLE_API_KEY:
    st.info("Please provide your Google Gemini API key to continue...", icon="🗝️")
else:
    client = genai.Client(api_key=GOOGLE_API_KEY)

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "gemini_file" not in st.session_state:
        st.session_state.gemini_file = None
    if "study_text" not in st.session_state:
        st.session_state.study_text = None

    # --- Input mode selection ---
    input_mode = st.radio("How would you like to provide the study design?", ["Upload PDF", "Paste Text"], horizontal=True)

    if input_mode == "Upload PDF":
        st.session_state.study_text = None

        uploaded_file = st.file_uploader("Upload an HRI study (PDF)", type="pdf")

        if uploaded_file is not None and st.session_state.gemini_file is None:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                tmp.write(uploaded_file.read())
                tmp_path = tmp.name

            with st.spinner("Uploading PDF to Gemini..."):
                st.session_state.gemini_file = client.files.upload(
                    file=tmp_path,
                    config=dict(mime_type="application/pdf")
                )

            os.unlink(tmp_path)
            st.success(f"'{uploaded_file.name}' uploaded successfully. You can now ask questions about it.")

        if uploaded_file is None and st.session_state.gemini_file is not None:
            st.session_state.gemini_file = None
            st.session_state.messages = []

    else:  # Paste Text
        pasted_text = st.text_area("Paste the study text here", height=200)
        if pasted_text:
            st.session_state.study_text = pasted_text
            st.success(f"Text loaded ({len(pasted_text)} characters). You can now ask questions about it.")
        else:
            st.session_state.study_text = None

    # Display existing chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Ask a question about the study..."):

        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Build conversation history in the new client style
        history = [
            genai.types.Content(
                role="user" if m["role"] == "user" else "model",
                parts=[genai.types.Part(text=m["content"])]
            )
            for m in st.session_state.messages[:-1]
        ]

        # Build current message parts based on input mode
        if st.session_state.gemini_file is not None:
            current_parts = [
                genai.types.Part(
                    file_data=genai.types.FileData(file_uri=st.session_state.gemini_file.uri)
                ),
                genai.types.Part(text=prompt)
            ]
        elif st.session_state.study_text is not None:
            current_parts = [genai.types.Part(text=f"Here is the study text:\n\n{st.session_state.study_text}\n\n{prompt}")]
        else:
            current_parts = [genai.types.Part(text=prompt)]

        stream = client.models.generate_content_stream(
            model="gemini-2.5-flash",
            contents=history + [
                genai.types.Content(role="user", parts=current_parts)
            ]
        )

        with st.chat_message("assistant"):
            response = st.write_stream(
                (chunk.text for chunk in stream if hasattr(chunk, "text") and chunk.text)
            )

        st.session_state.messages.append({"role": "assistant", "content": response})

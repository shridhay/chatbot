import streamlit as st
import google.generativeai as genai

# Show title and description.
st.title("HRI Study Critique")
st.write(
    "This is a simple chatbot that uses Google Gemni's Vertex AI models to generate responses. "
    "To use this app, you need to provide an OpenAI API key, which you can get [here](https://platform.openai.com/account/api-keys). "
    "You can also learn how to build this app step by step by [following our tutorial](https://docs.streamlit.io/develop/tutorials/llms/build-conversational-apps)."
)

# Ask user for their OpenAI API key via `st.text_input`.
# Alternatively, you can store the API key in `./.streamlit/secrets.toml` and access it
# via `st.secrets`, see https://docs.streamlit.io/develop/concepts/connections/secrets-management
GOOGLE_API_KEY = st.text_input("Google Gemini API Key", type="password")
if not GOOGLE_API_KEY:
    st.info("Please add your Google Gemini API key to continue.", icon="🗝️")
else:

    # Create an Google Gemini client.
    genai.configure(api_key=GOOGLE_API_KEY)
    model = genai.GenerativeModel("gemini-1.5-flash")

    # Create a session state variable to store the chat messages. This ensures that the
    # messages persist across reruns.
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Display existing chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Paste an HRI study abstract or ask a question..."):

        # Store and display the user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Build conversation history in Gemini's format
        history = [
            {
                "role": "user" if m["role"] == "user" else "model",
                "parts": [m["content"]]
            }
            for m in st.session_state.messages[:-1]  # exclude the latest message
        ]
        
        # Start a chat session with history and stream the response
        chat = model.start_chat(history=history)
        stream = chat.send_message(prompt, stream=True)

        with st.chat_message("assistant"):
            response = st.write_stream(
                (chunk.text for chunk in stream if hasattr(chunk, "text") and chunk.text)
            )

        st.session_state.messages.append({"role": "assistant", "content": response})

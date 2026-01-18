import streamlit as st
import re
from youtube_transcript_api import YouTubeTranscriptApi
import google.generativeai as genai

st.set_page_config(page_title="YouTube Lecture Notes Chatbot", layout="centered")

# Gemini setup (API key will come from Streamlit Secrets)
genai.configure(api_key=st.secrets["AIzaSyColeJd8zAeu5Ai8q_2owcR1GTtnzwbwtY"])
model = genai.GenerativeModel("gemini-pro")

def extract_video_id(url):
    if "v=" in url:
        return url.split("v=")[1].split("&")[0]
    if "youtu.be/" in url:
        return url.split("youtu.be/")[1]
    return None

def get_transcript(video_id):
    transcript = YouTubeTranscriptApi.get_transcript(video_id)
    return " ".join([x["text"] for x in transcript])

def clean_text(text):
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def chunk_text(text, size=800):
    return [text[i:i+size] for i in range(0, len(text), size)]

def generate_notes(chunks):
    notes = []
    for chunk in chunks:
        prompt = f"""
Create structured study notes from the lecture text below.
Rules:
- Bullet points only
- No new information

Text:
{chunk}
"""
        response = model.generate_content(prompt)
        notes.append(response.text)
    return "\n".join(notes)

# UI
st.title("📚 YouTube Lecture Notes Chatbot")

url = st.text_input("Paste YouTube lecture URL")

if st.button("Generate Notes"):
    try:
        video_id = extract_video_id(url)
        transcript = get_transcript(video_id)
        clean = clean_text(transcript)
        chunks = chunk_text(clean)
        notes = generate_notes(chunks)

        st.session_state.notes = notes
        st.success("Notes generated!")

    except Exception as e:
        st.error("Could not extract captions for this video.")

if "notes" in st.session_state:
    st.subheader("📌 Lecture Notes")
    st.text_area("", st.session_state.notes, height=300)

    question = st.text_input("Ask a question")

    if st.button("Ask"):
        prompt = f"""
Answer ONLY from the notes below.
If not found, say: Not covered in lecture.

Notes:
{st.session_state.notes}

Question:
{question}
"""
        answer = model.generate_content(prompt).text
        st.write("### Answer")
        st.write(answer)

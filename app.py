import streamlit as st
import re

from youtube_transcript_api import (
    YouTubeTranscriptApi,
    NoTranscriptFound,
    TranscriptsDisabled
)

import google.generativeai as genai


# ===================== PAGE CONFIG =====================
st.set_page_config(
    page_title="YouTube Lecture Notes Chatbot",
    page_icon="📚",
    layout="centered"
)

# ===================== GEMINI CONFIG =====================
# Streamlit Cloud Secret
genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
model = genai.GenerativeModel("gemini-pro")


# ===================== HELPER FUNCTIONS =====================

def extract_video_id(url: str) -> str:
    if "v=" in url:
        return url.split("v=")[1].split("&")[0]
    if "youtu.be/" in url:
        return url.split("youtu.be/")[1].split("?")[0]
    return ""


def get_transcript(video_id: str) -> str:
    """
    Robust transcript extraction:
    1. Try manual English captions
    2. Fallback to auto-generated English captions
    """
    transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)

    try:
        transcript = transcript_list.find_manually_created_transcript(['en'])
    except:
        transcript = transcript_list.find_generated_transcript(['en'])

    transcript_data = transcript.fetch()
    return " ".join([item["text"] for item in transcript_data])


def clean_text(text: str) -> str:
    text = re.sub(r"\[.*?\]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def chunk_text(text: str, size=800, overlap=100):
    chunks = []
    start = 0
    while start < len(text):
        chunks.append(text[start:start + size])
        start += size - overlap
    return chunks


def generate_notes(chunks):
    notes = []
    for chunk in chunks:
        prompt = f"""
You are an expert note-maker.

Create structured study notes from the lecture text below.

Rules:
- Use headings and bullet points
- Do NOT add new information
- If something is unclear, write "Not clearly explained in lecture"

Lecture text:
{chunk}
"""
        response = model.generate_content(prompt)
        notes.append(response.text)
    return "\n\n".join(notes)


# ===================== UI =====================

st.title("📚 YouTube Lecture Notes Chatbot")
st.write("Paste a YouTube **lecture** URL to generate notes and chat with it.")

youtube_url = st.text_input("🔗 YouTube Lecture URL")

if st.button("🚀 Generate Notes"):
    if not youtube_url.strip():
        st.warning("Please enter a YouTube URL.")
    else:
        try:
            with st.spinner("Extracting captions and generating notes..."):
                video_id = extract_video_id(youtube_url)

                if not video_id:
                    st.error("Invalid YouTube URL.")
                else:
                    transcript = get_transcript(video_id)
                    cleaned = clean_text(transcript)
                    chunks = chunk_text(cleaned)
                    notes = generate_notes(chunks)

                    st.session_state.notes = notes

            st.success("✅ Notes generated successfully!")

        except NoTranscriptFound:
            st.error("❌ No captions found for this video.")
        except TranscriptsDisabled:
            st.error("❌ Captions are disabled for this video.")
        except Exception as e:
            st.error("❌ Could not extract captions for this video.")


# ===================== CHAT SECTION =====================

if "notes" in st.session_state:
    st.subheader("📌 Lecture Notes")
    st.text_area("", st.session_state.notes, height=300)

    st.subheader("💬 Ask Questions from the Lecture")
    question = st.text_input("Your question")

    if st.button("Ask"):
        prompt = f"""
Answer ONLY using the lecture notes below.
If the answer is not present, say exactly:
"This was not covered in the lecture."

Lecture Notes:
{st.session_state.notes}

Question:
{question}
"""
        answer = model.generate_content(prompt).text
        st.markdown("### ✅ Answer")
        st.write(answer)

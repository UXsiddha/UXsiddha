from pathlib import Path

import streamlit as st

from src.pipeline import extract_skill, list_generated_skills, transcribe_video, write_skill_repo

st.set_page_config(page_title="Skill Reel Extractor", page_icon="🎬", layout="wide")

out_base = Path("generated_skills")

st.title("🎬 Reel → Skill Repository")
st.caption(
    "Upload reels or paste captions to extract step-by-step skills and auto-organize into design, development, and effects."
)

with st.sidebar:
    st.header("Apple HIG-inspired UX")
    st.markdown("- **Clarity:** simple language and obvious hierarchy.")
    st.markdown("- **Deference:** content-first, minimal clutter.")
    st.markdown("- **Depth:** richer details via metadata and saved docs.")

source_mode = st.radio("Input mode", ["Upload reel", "Paste transcript/captions"], horizontal=True)

transcript_text = ""
if source_mode == "Upload reel":
    upload = st.file_uploader("Upload a reel/video", type=["mp4", "mov", "m4v", "webm"])
    transcribe_model = st.text_input("Transcription model", value="gpt-4o-mini-transcribe")
    if upload is not None:
        st.video(upload)
        if st.button("Transcribe video", type="secondary"):
            with st.spinner("Transcribing video..."):
                try:
                    transcript_text = transcribe_video(upload.getvalue(), upload.name, transcribe_model)
                    st.session_state["transcript"] = transcript_text
                except Exception as exc:
                    st.error(f"Transcription failed: {exc}")

    transcript_text = st.text_area(
        "Transcript (editable)",
        value=st.session_state.get("transcript", ""),
        height=220,
        placeholder="Click 'Transcribe video' or paste your own transcript here.",
    )
else:
    transcript_text = st.text_area(
        "Paste transcript/captions",
        height=260,
        placeholder="Paste caption text, OCR, or transcript from the reel...",
    )

extract_model = st.text_input("Extraction model", value="gpt-4.1-mini")

if st.button("Extract skill and save", type="primary"):
    if not transcript_text.strip():
        st.error("Please provide transcript/captions text.")
    else:
        with st.spinner("Extracting skill..."):
            result = extract_skill(transcript_text, extract_model)
            path = write_skill_repo(result, out_base)

        st.success(f"Saved skill to {path}")
        left, right = st.columns([2, 1])
        with left:
            st.subheader(result.title)
            st.write(result.summary)
            st.markdown("### Steps")
            for idx, step in enumerate(result.steps, start=1):
                st.markdown(f"{idx}. {step}")
        with right:
            st.markdown("### Classification")
            st.json(
                {
                    "category": result.category,
                    "tools": result.tools,
                    "tags": result.tags,
                }
            )

st.markdown("---")
st.subheader("Generated skill repo")
skills = list_generated_skills(out_base)
if not skills:
    st.info("No generated skills yet.")
else:
    selected_category = st.selectbox("Filter by category", ["all", *skills.keys()])
    for category, items in skills.items():
        if selected_category != "all" and selected_category != category:
            continue
        st.markdown(f"#### {category.title()}")
        if not items:
            st.write("No skills in this category yet.")
        else:
            for item in items:
                st.markdown(f"- `{item}`")

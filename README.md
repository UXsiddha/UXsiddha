# Reel-to-Skill Extractor (Albo-style for Creator Skills)

This app turns reels into structured skill docs so you can build a local skill repository instead of jumping through external links.

## Features
- Upload reel videos (`mp4`, `mov`, `webm`) and transcribe with OpenAI.
- Or paste transcript/caption text directly.
- Extracts implementation-ready skills and classifies into:
  - `design`
  - `development`
  - `effects`
  - `general`
- Generates a local skill repo with:
  - `SKILL.md`
  - `metadata.json`
- Includes category filtering in the UI and Apple HIG-inspired content hierarchy.

## Run (dev)
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Environment
Set API key for transcription + model extraction:

```bash
export OPENAI_API_KEY=your_key_here
```

If API key is not set, extraction falls back to heuristic classification from transcript text.

## Output Structure
```text
generated_skills/
  design/
    <skill-slug>/
      SKILL.md
      metadata.json
  development/
  effects/
  general/
```

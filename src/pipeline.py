from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openai import OpenAI

CATEGORIES = ["design", "development", "effects", "general"]


@dataclass
class SkillExtractionResult:
    title: str
    category: str
    summary: str
    steps: list[str]
    tools: list[str]
    tags: list[str]
    source_excerpt: str


SYSTEM_PROMPT = """You extract concise, implementation-ready skills from short-form social video content.
Return valid JSON with keys:
- title: short clear skill title
- category: one of design|development|effects|general
- summary: 1-2 sentence summary
- steps: array of imperative, practical steps
- tools: array of tool/framework names
- tags: array of short tags
Rules:
- Prefer design for UI/UX/visual systems.
- Prefer development for coding/APIs/CLI/engineering.
- Prefer effects for editing/motion/VFX/transition craft.
- No markdown, JSON only.
"""


def _safe_json(text: str) -> dict[str, Any]:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if not match:
            return {}
        return json.loads(match.group(0))


def extract_steps_heuristic(text: str) -> SkillExtractionResult:
    lines = [ln.strip("-• \t") for ln in text.splitlines() if ln.strip()]
    if not lines:
        lines = [s.strip() for s in re.split(r"[.!?]", text) if s.strip()]

    lowered = text.lower()
    category = "general"
    if any(k in lowered for k in ["figma", "ui", "ux", "typography", "layout", "design"]):
        category = "design"
    elif any(k in lowered for k in ["python", "api", "javascript", "typescript", "cli", "debug", "deploy", "code"]):
        category = "development"
    elif any(k in lowered for k in ["transition", "keyframe", "after effects", "motion", "vfx", "effect"]):
        category = "effects"

    steps = lines[:10] if lines else ["Review the reel and identify the core skill demonstrated."]
    title = lines[0][:80] if lines else "Extracted Skill"

    return SkillExtractionResult(
        title=title,
        category=category,
        summary="Heuristic extraction from provided transcript/captions.",
        steps=steps,
        tools=[],
        tags=[category, "reel", "skill"],
        source_excerpt="\n".join(lines[:6])[:800],
    )


def transcribe_video(uploaded_bytes: bytes, filename: str, model: str = "gpt-4o-mini-transcribe") -> str:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is required for video transcription.")

    suffix = Path(filename).suffix or ".mp4"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_bytes)
        tmp_path = Path(tmp.name)

    try:
        client = OpenAI(api_key=api_key)
        with tmp_path.open("rb") as f:
            transcript = client.audio.transcriptions.create(
                model=model,
                file=f,
            )
        return getattr(transcript, "text", "").strip()
    finally:
        tmp_path.unlink(missing_ok=True)


def extract_skill(text: str, model: str = "gpt-4.1-mini") -> SkillExtractionResult:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return extract_steps_heuristic(text)

    client = OpenAI(api_key=api_key)
    response = client.responses.create(
        model=model,
        input=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text[:24000]},
        ],
        text={"format": {"type": "json_object"}},
    )
    payload = _safe_json(response.output_text)

    category = str(payload.get("category", "general")).strip().lower()
    if category not in CATEGORIES:
        category = "general"

    steps = [str(s).strip() for s in payload.get("steps", []) if str(s).strip()]
    if not steps:
        return extract_steps_heuristic(text)

    return SkillExtractionResult(
        title=str(payload.get("title", "Extracted Skill")),
        category=category,
        summary=str(payload.get("summary", "")).strip(),
        steps=steps,
        tools=[str(s).strip() for s in payload.get("tools", []) if str(s).strip()],
        tags=[str(s).strip() for s in payload.get("tags", []) if str(s).strip()],
        source_excerpt=text[:800],
    )


def slugify(value: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")
    return clean[:64] or "skill"


def write_skill_repo(result: SkillExtractionResult, base_dir: Path) -> Path:
    category_dir = base_dir / result.category
    category_dir.mkdir(parents=True, exist_ok=True)
    skill_dir = category_dir / slugify(result.title)
    skill_dir.mkdir(parents=True, exist_ok=True)

    md_lines = [
        f"# {result.title}",
        "",
        f"**Category:** {result.category}",
        "",
        "## Summary",
        result.summary,
        "",
        "## Steps",
    ]
    md_lines.extend([f"{idx}. {step}" for idx, step in enumerate(result.steps, start=1)])

    if result.tools:
        md_lines.extend(["", "## Tools", *[f"- {tool}" for tool in result.tools]])
    if result.tags:
        md_lines.extend(["", "## Tags", *[f"- {tag}" for tag in result.tags]])
    if result.source_excerpt:
        md_lines.extend(["", "## Source Excerpt", result.source_excerpt])

    (skill_dir / "SKILL.md").write_text("\n".join(md_lines), encoding="utf-8")
    (skill_dir / "metadata.json").write_text(
        json.dumps(
            {
                "title": result.title,
                "category": result.category,
                "summary": result.summary,
                "tools": result.tools,
                "tags": result.tags,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return skill_dir


def list_generated_skills(base_dir: Path) -> dict[str, list[str]]:
    if not base_dir.exists():
        return {}
    output: dict[str, list[str]] = {}
    for category_dir in sorted([p for p in base_dir.iterdir() if p.is_dir()], key=lambda p: p.name):
        output[category_dir.name] = sorted([p.name for p in category_dir.iterdir() if p.is_dir()])
    return output

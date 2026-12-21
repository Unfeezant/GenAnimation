"""Module A: Story development loader, validator, and Markdown exporter."""

from __future__ import annotations

import json
from pathlib import Path

from studio.models.schemas import EpisodeScript


def load_script(script_path: Path) -> EpisodeScript:
    raw = json.loads(script_path.read_text(encoding="utf-8"))
    return EpisodeScript.model_validate(raw)


def save_script(script: EpisodeScript, episode_dir: Path) -> tuple[Path, Path]:
    episode_dir.mkdir(parents=True, exist_ok=True)
    json_path = episode_dir / "script.json"
    md_path = episode_dir / "script.md"
    json_path.write_text(script.model_dump_json(indent=2), encoding="utf-8")

    lines = [
        f"# {script.title}",
        "",
        f"- **Episode ID:** `{script.episode_id}`",
        f"- **Topic:** {script.topic}",
        f"- **Language:** {script.language}",
        f"- **Target Duration:** {script.target_duration_sec:.0f}s",
        f"- **Style:** {script.style}",
        f"- **Characters:** {', '.join(script.characters) or 'None'}",
        f"- **Locations:** {', '.join(script.locations) or 'None'}",
        f"- **Props:** {', '.join(script.props) or 'None'}",
        "",
        "## Scenes",
    ]
    for s in script.scenes:
        lines.extend([
            "",
            f"### {s.scene_id} — {s.title} ({s.duration_sec:.1f}s)",
            f"- **Source Type:** `{s.provenance.category}` ({s.provenance.reference or 'no ref'})",
            f"- **Environment:** {s.environment}",
            f"- **Characters:** {', '.join(s.characters) or 'None'}",
            f"- **Narration:** {s.narration}",
        ])
        for d in s.dialogues:
            lines.append(f"- **Dialogue ({d.speaker}):** {d.text}")

    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return json_path, md_path


def create_demo_script(episode_id: str = "ep001_demo") -> EpisodeScript:
    """Create a ~60s 4-scene Hindi/English-friendly milestone demo episode."""
    return EpisodeScript.model_validate({
        "episode_id": episode_id,
        "topic": "The Dawn of Ayodhya & Hanuman's Devotion (Demo)",
        "title": "The Light of Dharma — Demo Episode",
        "language": "hi",
        "target_duration_sec": 60,
        "style": "reverent mythological storybook",
        "characters": ["Lord Rama", "Hanuman"],
        "locations": ["Ayodhya Sunrise Balcony", "Quiet Forest Grove", "Ancient Stone Temple", "Twilight Horizon"],
        "props": ["Kodanda Bow", "Gada (Mace)", "Sacred Diya"],
        "scenes": [
            {
                "scene_id": "scene_01",
                "title": "Dawn Over Ayodhya",
                "description": "Soft golden sunrise washes over the towering arches of ancient Ayodhya as morning bells echo across the Sarayu river.",
                "narration": "सदियों पहले, सरयू के तट पर बसी अयोध्या में एक नई सुबह की स्वर्णिम किरणें उतरीं।",
                "dialogues": [],
                "characters": [],
                "environment": "Ayodhya Sunrise Balcony",
                "props": ["Sacred Diya"],
                "camera_angle": "wide establishing",
                "camera_movement": "zoom_in",
                "actions": ["Slow golden light rises across rooftops", "Lamp flame gently flickers"],
                "duration_sec": 15,
                "provenance": {"category": "creative_addition", "reference": "Atmospheric opening inspired by Ayodhya imagery"},
                "visual_palette": "golden_hour",
            },
            {
                "scene_id": "scene_02",
                "title": "The Quiet Resolve of Dharma",
                "description": "In a serene forest grove, a calm warrior stands beside his bow, embodying patience, duty, and quiet strength.",
                "narration": "धर्म केवल शक्ति का नहीं, बल्कि धैर्य, करुणा और अपने कर्तव्य के प्रति अटूट निष्ठा का मार्ग है।",
                "dialogues": [],
                "characters": ["Lord Rama"],
                "environment": "Quiet Forest Grove",
                "props": ["Kodanda Bow"],
                "camera_angle": "medium shot",
                "camera_movement": "pan_right",
                "actions": ["Calm breathing posture", "Warm sunbeams filter through trees"],
                "duration_sec": 15,
                "provenance": {"category": "documented_interpretation", "reference": "Dharma theme emphasized in Valmiki Ramayana commentary"},
                "visual_palette": "forest_dusk",
            },
            {
                "scene_id": "scene_03",
                "title": "A Messenger of Unwavering Devotion",
                "description": "Before an ancient carved temple wall, Hanuman bows with folded hands, radiating humble strength and unwavering devotion.",
                "narration": "और जब भक्ति और साहस एक साथ चलते हैं, तो असंभव दिखने वाला हर कार्य संभव हो जाता है।",
                "dialogues": [
                    {"speaker": "Hanuman", "text": "जहाँ सत्य है, वहाँ विजय निश्चित है।", "language": "hi", "delivery": "calm resolute"}
                ],
                "characters": ["Hanuman"],
                "environment": "Ancient Stone Temple",
                "props": ["Gada (Mace)"],
                "camera_angle": "medium close-up",
                "camera_movement": "zoom_out",
                "actions": ["Hands folded in namaskar", "Soft dust motes drift in temple glow"],
                "duration_sec": 15,
                "provenance": {"category": "traditional_source", "reference": "Devotional portrayal rooted in Ramayana tradition"},
                "visual_palette": "temple_warm",
            },
            {
                "scene_id": "scene_04",
                "title": "The Timeless Lesson",
                "description": "Under a deep indigo twilight sky scattered with stars, a single warm lamp glows steadily in the quiet distance.",
                "narration": "युग बदलते हैं, पर सत्य, सेवा और धर्म की यह ज्योति आज भी हमारा मार्गदर्शन करती है।",
                "dialogues": [],
                "characters": [],
                "environment": "Twilight Horizon",
                "props": ["Sacred Diya"],
                "camera_angle": "wide closing",
                "camera_movement": "static",
                "actions": ["Diya glows gently", "Fade smoothly to closing dark"],
                "duration_sec": 15,
                "provenance": {"category": "creative_addition", "reference": "Closing reflection for YouTube audience"},
                "visual_palette": "midnight_cosmic",
            },
        ],
    })

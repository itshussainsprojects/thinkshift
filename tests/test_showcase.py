"""Check the static showcase without adding a browser to the Python test suite."""

import json
import re
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def test_replay_matches_published_native_record():
    record = json.loads((ROOT / "examples/native-review/record.json").read_text(encoding="utf-8"))
    script = (DOCS / "showcase.js").read_text(encoding="utf-8")
    events = record["events"]
    assert [event["task_name"] for event in events] == [
        "work_0",
        "work_1",
        "review_0",
        "repair_1",
        "review_1",
    ]
    assert events[2]["result"]["issues"][0]["target"] == "B"
    assert events[4]["result"]["decision"] == "approve"
    for key, line in {
        "a": events[0]["result"]["text"],
        "b": record["items"]["B"],
        "c": events[1]["result"]["text"],
        "fixed": events[3]["result"]["changes"]["B"],
    }.items():
        assert f"{key}: {json.dumps(line)}" in script
    efforts = [e["requested"] for e in events]
    assert re.findall(r'effort:\s*"([^"]+)"', script) == [" + ".join(efforts[:2]), *efforts[2:]]


def test_showcase_links_and_assets():
    page = (DOCS / "index.html").read_text(encoding="utf-8")
    ids = re.findall(r'\bid="([^"]+)"', page)
    assert len(ids) == len(set(ids))
    assert set(re.findall(r'href="#([^"]+)"', page)) <= set(ids)
    for source in re.findall(r'(?:src|href)="([^"#]+)"', page):
        if not source.startswith("https://"):
            assert (DOCS / source).is_file()
    for language in ("README.md", "README.zh-CN.md"):
        text = (ROOT / language).read_text(encoding="utf-8")
        for fragment in ("install", "examples", "replay"):
            assert fragment in ids and f"#{fragment}" in text
        for source in re.findall(r"\./assets/[\w.-]+", text):
            assert (ROOT / source).is_file()
    for root in (ROOT / "assets", DOCS):
        for image in root.glob("*.svg"):
            assert ElementTree.parse(image).getroot().tag.endswith("}svg")
    assert (DOCS / "social-preview.png").is_file()
    assert (ROOT / ".github/ISSUE_TEMPLATE/share_example.yml").is_file()

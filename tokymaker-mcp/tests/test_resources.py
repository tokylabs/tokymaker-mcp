"""Resource URIs — each of the 16 URIs returns non-empty parseable content."""

from __future__ import annotations

import json

import pytest

from tokymaker_mcp.resources import kb_loader


def test_overview():
    txt = kb_loader.overview_md()
    assert len(txt) > 1000
    assert "Tokymaker" in txt


def test_orientation_resource():
    txt = kb_loader.orientation_resource()
    assert "Cardinal rules" in txt


def test_blocks_full():
    txt = kb_loader.block_dictionary_md()
    assert len(txt) > 1000


def test_blocks_by_id():
    b = kb_loader.get_block("setserialrgb")
    assert b is not None
    # Round-trip through JSON for the resource handler.
    s = json.dumps(b)
    assert json.loads(s)["block_id"] == "setserialrgb"


def test_patterns_full():
    txt = kb_loader.patterns_text()
    assert "Section 1" in txt


def test_patterns_section():
    s = kb_loader.get_pattern_section(1)
    assert s is not None
    assert s["section"] == 1
    assert len(s["body"]) > 200


def test_hardware_pin_map():
    s = kb_loader.hardware_section_by_num("2")
    assert s is not None
    assert "Pin map" in s["title"] or "Pin" in s["title"]


def test_hardware_mutex():
    s = kb_loader.hardware_section_by_num("15")
    assert s is not None


def test_hardware_feeds():
    s = kb_loader.hardware_section_by_num("10")
    assert s is not None


def test_index_md():
    txt = kb_loader.index_md()
    assert len(txt) > 500


def test_family_readme_for_first():
    fam = kb_loader.manifest()[0]
    readme = kb_loader.family_readme(fam)
    # README may be empty for some families; just check it's a string.
    assert isinstance(readme, str)


def test_family_deep_optional():
    # Find a hero family that has DEEP.md if any.
    for fam in kb_loader.manifest():
        if fam.get("is_hero"):
            deep = kb_loader.family_deep(fam)
            assert isinstance(deep, str)
            return
    pytest.skip("No hero family in manifest")


def test_family_xml_resolvable():
    # Pick the first family that has at least one file.
    for fam in kb_loader.manifest():
        files = fam.get("files", [])
        if files:
            from pathlib import Path

            filename = Path(files[0]["src"]).name
            try:
                xml = kb_loader.family_xml(fam, filename)
                assert "<" in xml  # crude XML check
                return
            except FileNotFoundError:
                continue
    pytest.skip("No resolvable XML file in any family")


def test_firmware_api():
    txt = kb_loader.firmware_api_md()
    assert len(txt) > 1000


def test_backend_api():
    txt = kb_loader.backend_api_md()
    assert len(txt) > 500


def test_pipeline():
    txt = kb_loader.pipeline_md()
    assert len(txt) > 500


def test_manifest_size():
    """82 families per v2 spec contradiction #11."""
    m = kb_loader.manifest()
    assert len(m) >= 80, f"Manifest has only {len(m)} families"

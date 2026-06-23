"""Phase 6g — regression tests for the XML field/value-shape checks.

Three checks live in :mod:`tokymaker_mcp.validators.checks.xml_shape`:

- ``param_field_used_as_value``
- ``param_value_used_as_field``
- ``value_missing_child_block``

Each was added to catch a specific real-user bug from the live testing
session: a Claude-authored ``setserialrgb`` program where the RGB inputs
were written as ``<field>`` literals instead of ``<value>`` slots
containing ``math_number`` blocks. The C++ generator silently dropped
those args (``serialRgbSet(18,1,,,)``) and the board hung.
"""

from __future__ import annotations

from pathlib import Path

from tokymaker_mcp.validators import validate

FIXTURES = Path(__file__).parent / "fixtures" / "xml_samples"


def _codes(findings):
    return [f.code for f in findings]


def test_bad_field_as_value_fixture_fires_check():
    """`setserialrgb.pin` is kind=field but the fixture uses <value>."""
    body = (FIXTURES / "bad_field_as_value.xml").read_text()
    r = validate(body)
    assert not r.ok
    assert "param_field_used_as_value" in _codes(r.errors)


def test_bad_value_as_field_fixture_fires_check():
    """`setserialrgb.red/green/blue/index` are kind=value_input but the
    fixture uses raw <field name="red">100</field>. This is the exact
    bug Claude shipped tonight."""
    body = (FIXTURES / "bad_value_as_field.xml").read_text()
    r = validate(body)
    assert not r.ok
    codes = _codes(r.errors)
    assert "param_value_used_as_field" in codes
    # Should fire for at least red, green, blue, index (4 params).
    n = sum(1 for c in codes if c == "param_value_used_as_field")
    assert n >= 4, f"expected >=4 value-as-field findings, got {n}"


def test_bad_value_no_child_fixture_fires_check():
    """Empty <value>…raw text…</value> with no child <block>."""
    body = (FIXTURES / "bad_value_no_child.xml").read_text()
    r = validate(body)
    assert not r.ok
    assert "value_missing_child_block" in _codes(r.errors)


def test_bad_next_chain_fixture_fails_parse():
    """Mis-nested </next> is caught by the XML parser."""
    body = (FIXTURES / "bad_next_chain.xml").read_text()
    r = validate(body)
    assert not r.ok
    assert "xml_parse_failed" in _codes(r.errors)


def test_good_hello_blue_blink_fixture_validates_clean():
    """The known-good file shipped in the live session must pass."""
    body = (FIXTURES / "good_hello_blue_blink.xml").read_text()
    r = validate(body)
    assert r.ok, f"unexpected errors: {_codes(r.errors)}"


def test_param_field_used_as_value_message_mentions_param():
    body = (FIXTURES / "bad_field_as_value.xml").read_text()
    r = validate(body)
    msgs = [f.message for f in r.errors if f.code == "param_field_used_as_value"]
    assert any('"pin"' in m for m in msgs)


def test_param_value_used_as_field_message_mentions_empty_args():
    body = (FIXTURES / "bad_value_as_field.xml").read_text()
    r = validate(body)
    msgs = [f.message for f in r.errors if f.code == "param_value_used_as_field"]
    assert any("empty args" in m for m in msgs)


def test_value_missing_child_block_message_mentions_param():
    body = (FIXTURES / "bad_value_no_child.xml").read_text()
    r = validate(body)
    msgs = [f.message for f in r.errors if f.code == "value_missing_child_block"]
    assert any('name="red"' in m or '"red"' in m for m in msgs)


def test_taxonomy_lists_three_new_codes():
    from tokymaker_mcp.validators.error_taxonomy import NUMBERED

    for code in (
        "param_field_used_as_value",
        "param_value_used_as_field",
        "value_missing_child_block",
    ):
        assert code in NUMBERED, f"{code} missing from NUMBERED taxonomy"


def test_blocks_json_has_kind_on_every_param():
    """Every Tokymaker param in blocks.json has a ``kind`` field after
    Phase 6g. Regression guard."""
    from tokymaker_mcp.resources import kb_loader

    data = kb_loader.blocks_data()
    missing = []
    for b in data.get("blocks", []):
        for p in b.get("params") or []:
            if not isinstance(p, dict):
                continue
            if "kind" not in p:
                missing.append(f"{b['block_id']}.{p.get('name')}")
    assert not missing, f"params missing kind: {missing[:10]}"

"""Schema-driven field/value validators + did-you-mean suggestions.

These checks are sourced from blocks.json (the block dictionary), not from any
hand-maintained list, so they track upstream block changes automatically.
"""

from tokymaker_mcp.validators import ValidationOptions, validate


def _codes(xml):
    r = validate(xml, ValidationOptions(target="arduino"))
    return {f.code: f for f in (r.errors + r.warnings + r.infos)}


def _wrap(inner):
    return (
        '<xml xmlns="http://www.w3.org/1999/xhtml"><block type="main_repeat">'
        f'<statement name="repeat_code">{inner}</statement></block></xml>'
    )


def test_unknown_block_suggests_correct_case():
    # screen_drawCircle (camelCase) does not exist; the id is screen_drawcircle.
    xml = _wrap('<block type="screen_drawCircle"><value name="Radius">'
                '<block type="math_number"><field name="NUM">10</field></block></value></block>')
    f = _codes(xml).get("unknown_block")
    assert f is not None
    assert f.extra.get("suggestion") == "screen_drawcircle"
    assert "Did you mean 'screen_drawcircle'" in f.message


def test_dropdown_label_used_instead_of_value():
    # text size field must be 1/2/3, not the label 'small'.
    xml = _wrap('<block type="screen_settextsize"><field name="size">small</field></block>')
    f = _codes(xml).get("field_value_invalid")
    assert f is not None
    assert f.extra.get("suggestion") == "1"


def test_numeric_value_out_of_range():
    # setserialrgb red channel is 0-100; 500 is out of range.
    xml = _wrap(
        '<block type="setserialrgb"><field name="pin">18</field>'
        '<value name="red"><block type="math_number"><field name="NUM">500</field></block></value>'
        '<value name="green"><block type="math_number"><field name="NUM">0</field></block></value>'
        '<value name="blue"><block type="math_number"><field name="NUM">0</field></block></value>'
        '<value name="index"><block type="math_number"><field name="NUM">1</field></block></value></block>'
    )
    assert "value_out_of_range" in _codes(xml)


def test_valid_dropdown_and_range_are_clean():
    # In-range + correct dropdown value must NOT trip the schema checks.
    xml = _wrap(
        '<block type="setserialrgb"><field name="pin">18</field>'
        '<value name="red"><block type="math_number"><field name="NUM">100</field></block></value>'
        '<value name="green"><block type="math_number"><field name="NUM">0</field></block></value>'
        '<value name="blue"><block type="math_number"><field name="NUM">0</field></block></value>'
        '<value name="index"><block type="math_number"><field name="NUM">1</field></block></value></block>'
    )
    codes = _codes(xml)
    assert "field_value_invalid" not in codes
    assert "value_out_of_range" not in codes


def test_dropdown_with_range_shorthand_is_lenient():
    # setserialrgb pin values are "onHead=18,OUT1..OUT5" — the .. shorthand means
    # we can't enumerate, so a plausible pin must not be falsely flagged.
    xml = _wrap(
        '<block type="setserialrgb"><field name="pin">23</field>'
        '<value name="red"><block type="math_number"><field name="NUM">50</field></block></value>'
        '<value name="green"><block type="math_number"><field name="NUM">0</field></block></value>'
        '<value name="blue"><block type="math_number"><field name="NUM">0</field></block></value>'
        '<value name="index"><block type="math_number"><field name="NUM">1</field></block></value></block>'
    )
    assert "field_value_invalid" not in _codes(xml)

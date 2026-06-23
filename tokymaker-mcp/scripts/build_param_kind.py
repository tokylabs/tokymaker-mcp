"""Phase 6g — derive per-param `kind` ("field" | "value_input") from the
working corpus and patch ``blocks.json`` in place.

Strategy
--------
For each (block_id, param_name) pair declared in blocks.json, scan all
~215 working XML programs under ``xml programs/`` and count how many
times the param appears as ``<field name=...>`` vs ``<value name=...>``
nested directly inside a block of that type. The corpus is the ground
truth — these XMLs successfully compiled and ran on real boards.

When the param is never observed in the corpus, we fall back to a type
heuristic:

  - ``type: "dropdown"``                 -> kind: "field"
  - ``type: "Number"|"String"|"variable"`` etc. with a free-form value
                                          -> kind: "value_input"
  - ``type: "Boolean"``                  -> kind: "value_input"
  - ``type: "button"``                   -> kind: "field" (UI-only)

Inferred entries are marked with ``"inferred": true``.

Output: same blocks.json with the new ``kind`` field on each param and an
``"observed_in_xmls"`` count, written back to the source path.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BLOCKS_JSON = ROOT / "blocks.json"
CORPUS_DIR = ROOT / "xml programs"

FIELD_TYPES_DEFAULT_FIELD = {"dropdown", "button"}
# Anything else with a name -> value_input by default.


def scan_corpus(block_ids: set[str]) -> dict[str, dict[str, Counter]]:
    """Return ``{block_id: {param_name: Counter({'field': n, 'value': m})}}``."""
    # Lazy regex-based scanner — we don't need a full XML parser, and the
    # corpus has some malformed/empty files that lxml refuses. We match:
    #     <block type="X" ...>...</block>
    # then within that block's direct content (depth-1 only), count
    # <field name="Y"> and <value name="Y">.
    out: dict[str, dict[str, Counter]] = defaultdict(lambda: defaultdict(Counter))
    files_with_block: dict[str, set[str]] = defaultdict(set)

    block_open_re = re.compile(r'<block\s+[^>]*type="([^"]+)"[^>]*>')
    field_re = re.compile(r'<field\s+name="([^"]+)"')
    value_re = re.compile(r'<value\s+name="([^"]+)"')

    xml_files = sorted(CORPUS_DIR.rglob("*.xml"))
    for f in xml_files:
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        # Walk every block, slice its direct content using a simple depth tracker.
        i = 0
        # Build a list of (start_idx, block_type, end_idx_of_open_tag).
        for m in block_open_re.finditer(text):
            btype = m.group(1)
            if btype not in block_ids:
                continue
            # Find the matching </block> at depth zero relative to this open.
            depth = 1
            j = m.end()
            n = len(text)
            while j < n and depth > 0:
                next_open = text.find("<block", j)
                next_close = text.find("</block>", j)
                if next_close == -1:
                    break
                if next_open != -1 and next_open < next_close:
                    # Make sure it really is a <block ...> open (not <blockxxx)
                    if text[next_open + 6 : next_open + 7] in (" ", "\t", "\n", ">"):
                        depth += 1
                        j = next_open + 6
                        continue
                    j = next_open + 6
                    continue
                depth -= 1
                j = next_close + len("</block>")
            inner = text[m.end() : max(m.end(), j - len("</block>"))]
            # We only want direct children — strip nested block subtrees.
            stripped = _strip_nested_blocks(inner)
            for fm in field_re.finditer(stripped):
                out[btype][fm.group(1)]["field"] += 1
            for vm in value_re.finditer(stripped):
                out[btype][vm.group(1)]["value"] += 1
            files_with_block[btype].add(str(f))
    return out, files_with_block


def _strip_nested_blocks(s: str) -> str:
    """Remove all nested <block ...>...</block> subtrees so we only see
    fields/values that belong to the outermost block."""
    out = []
    i = 0
    n = len(s)
    while i < n:
        nb = s.find("<block", i)
        if nb == -1:
            out.append(s[i:])
            break
        # confirm it's <block followed by space or >
        if nb + 6 < n and s[nb + 6] not in (" ", "\t", "\n", ">"):
            out.append(s[i : nb + 1])
            i = nb + 1
            continue
        out.append(s[i:nb])
        # find matching </block>
        depth = 1
        j = nb + 6
        while j < n and depth > 0:
            no = s.find("<block", j)
            nc = s.find("</block>", j)
            if nc == -1:
                j = n
                break
            if no != -1 and no < nc and no + 6 < n and s[no + 6] in (" ", "\t", "\n", ">"):
                depth += 1
                j = no + 6
            else:
                depth -= 1
                j = nc + len("</block>")
        i = j
    return "".join(out)


def infer_kind(param_type: str) -> str:
    t = (param_type or "").lower()
    if t in FIELD_TYPES_DEFAULT_FIELD:
        return "field"
    return "value_input"


def main() -> int:
    data = json.loads(BLOCKS_JSON.read_text(encoding="utf-8"))
    blocks = data.get("blocks", [])
    block_ids = {b["block_id"] for b in blocks if "block_id" in b}

    print(f"Scanning corpus {CORPUS_DIR} for {len(block_ids)} block types ...")
    observed, files_with = scan_corpus(block_ids)

    total_params = 0
    field_count = 0
    value_count = 0
    mixed_count = 0
    inferred_count = 0
    inferred_field = 0
    inferred_value = 0

    for b in blocks:
        bid = b["block_id"]
        params = b.get("params") or []
        files_seen = len(files_with.get(bid, set()))
        b["corpus_observed_in_xmls"] = files_seen
        for p in params:
            if not isinstance(p, dict):
                continue
            total_params += 1
            pname = p.get("name") or ""
            counts = observed.get(bid, {}).get(pname, Counter())
            nf = counts.get("field", 0)
            nv = counts.get("value", 0)
            if nf and nv:
                kind = "field" if nf >= nv else "value_input"
                p["kind"] = kind
                p["corpus_field_count"] = nf
                p["corpus_value_count"] = nv
                mixed_count += 1
                if kind == "field":
                    field_count += 1
                else:
                    value_count += 1
            elif nf:
                p["kind"] = "field"
                p["corpus_field_count"] = nf
                field_count += 1
            elif nv:
                p["kind"] = "value_input"
                p["corpus_value_count"] = nv
                value_count += 1
            else:
                guessed = infer_kind(p.get("type", ""))
                p["kind"] = guessed
                p["inferred"] = True
                inferred_count += 1
                if guessed == "field":
                    inferred_field += 1
                else:
                    inferred_value += 1

    BLOCKS_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=None) + "\n", encoding="utf-8")
    # Validate roundtrip:
    json.loads(BLOCKS_JSON.read_text(encoding="utf-8"))

    print()
    print("Summary")
    print(f"  total blocks       : {len(blocks)}")
    print(f"  total params       : {total_params}")
    print(f"  observed as field  : {field_count}")
    print(f"  observed as value  : {value_count}")
    print(f"  observed as mixed  : {mixed_count}")
    print(f"  inferred (unused)  : {inferred_count}")
    print(f"    -> field         : {inferred_field}")
    print(f"    -> value_input   : {inferred_value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

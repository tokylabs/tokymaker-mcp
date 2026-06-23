"""Design-block checks 39-42."""

from __future__ import annotations

import os
from typing import List

from ..xml_validator import ValidationContext, ValidationFinding
from ._helpers import block_fields, block_id, blocks_of_type, finding

_EMPTY_FOLDER_SENTINELS = {"", "OPEN FOLDER", "open folder", "OPEN-FOLDER"}


def _check_folder(ctx: ValidationContext, block_type_name: str, code: str) -> List[ValidationFinding]:
    out = []
    for b in blocks_of_type(ctx, block_type_name):
        f = block_fields(b)
        folder = f.get("FOLDER_BTN") or f.get("FOLDER") or ""
        if folder.strip() in _EMPTY_FOLDER_SENTINELS:
            out.append(
                finding(
                    code,
                    message=f"`{block_type_name}` has empty/'OPEN FOLDER' FOLDER_BTN.",
                    block_id_=block_id(b),
                )
            )
    return out


def check_agent_design_missing_folder(ctx: ValidationContext) -> List[ValidationFinding]:
    return _check_folder(ctx, "aiAgent_design", "agent_design_missing_folder")


def check_webapp_design_missing_folder(ctx: ValidationContext) -> List[ValidationFinding]:
    return _check_folder(ctx, "webApp_design", "webapp_design_missing_folder")


def check_ml_model_design_missing_folder(ctx: ValidationContext) -> List[ValidationFinding]:
    return _check_folder(ctx, "aiModel_design", "ml_model_design_missing_folder")


def check_ml_model_design_no_metadata(ctx: ValidationContext) -> List[ValidationFinding]:
    """If we have an aiModel_design with a folder and the folder is missing
    metadata.json, warn. Without FS access (no folder set), we silently skip."""
    out = []
    for b in blocks_of_type(ctx, "aiModel_design"):
        f = block_fields(b)
        folder = (f.get("FOLDER_BTN") or "").strip()
        if folder in _EMPTY_FOLDER_SENTINELS:
            continue  # caught by missing_folder
        # If folder is a path that exists locally, check for metadata.json.
        # Otherwise emit at info level.
        path = os.path.expanduser(folder)
        if os.path.isabs(path) and os.path.isdir(path):
            if not os.path.exists(os.path.join(path, "metadata.json")):
                out.append(
                    finding(
                        "ml_model_design_no_metadata",
                        message=f"`{folder}` exists but has no metadata.json.",
                        block_id_=block_id(b),
                        folder=folder,
                    )
                )
        else:
            # Can't inspect FS — still surface a hint.
            out.append(
                finding(
                    "ml_model_design_no_metadata",
                    message=f"Could not inspect `{folder}` — ensure metadata.json exists.",
                    block_id_=block_id(b),
                    folder=folder,
                )
            )
    return out

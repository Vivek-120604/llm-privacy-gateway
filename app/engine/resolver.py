"""The local tool has no network access. No raw argument leaves this module."""

import re
import secrets

from pydantic import BaseModel, ConfigDict
from typing import Literal


class ToolCall(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tool: Literal["validate_pan"]
    token: Literal["<PAN_1>"]
    completion_id: str


def resolve(record, call):
    scope = record.get("scope")
    if (
        not scope
        or not call.completion_id.isascii()
        or not secrets.compare_digest(scope, call.completion_id)
        or record.get("policy") != "IN-DPDP"
    ):
        return None
    value = record["mappings"].get(call.token)
    if not value:
        return None
    normalized = re.sub("[ -]", "", value).upper()
    return {
        "tool": call.tool,
        "token": call.token,
        "format_valid": bool(re.fullmatch("[A-Z]{5}[0-9]{4}[A-Z]", normalized)),
    }

"""분석 출력의 구조·출처·인용 검사. 의미적 진실성과 사용자 승인은 판정하지 않는다."""

import hashlib
import json
import uuid

from .events import reject_constant


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def strict_json(text):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate_json_key")
            result[key] = value
        return result
    return json.loads(text, parse_constant=reject_constant, object_pairs_hook=unique)


def obj(properties):
    return dict(type="object", properties=properties, required=list(properties), additionalProperties=False)


TEXT = {"type": "string", "minLength": 1, "maxLength": 8192}
NULL_TEXT = {"anyOf": [TEXT, {"type": "null"}]}
STRINGS = {"type": "array", "items": TEXT, "maxItems": 32}
REF = obj(dict(
    local_id=TEXT, task_id=TEXT, source_id=TEXT,
    source_type={"type": "string", "enum": ["event", "change"]},
    event_sequence={"anyOf": [{"type": "integer", "minimum": 1}, {"type": "null"}]},
    change_id=NULL_TEXT, source_locator=TEXT, source_hash=TEXT, quote=NULL_TEXT,
))
DECISION = obj(dict(
    local_id=TEXT, what=TEXT, why=NULL_TEXT, how=NULL_TEXT,
    rationale_kind={"type": "string", "enum": ["explicit", "inferred"]},
    evidence_status={"type": "string", "enum": ["supported", "insufficient", "unverifiable"]},
    evidence_refs={"type": "array", "items": REF, "maxItems": 16},
    code_change_refs=STRINGS, limitations=STRINGS,
))
OUTPUT_SCHEMA = obj(dict(
    schema_version={"type": "integer", "enum": [1]}, task_id=TEXT,
    decisions={"type": "array", "items": DECISION, "maxItems": 32}, limitations=STRINGS,
))


def check_schema(value, schema):
    """위 고정 스키마에서 사용하는 키워드만 구현한다 (범용 JSON Schema 엔진 아님)."""
    if "anyOf" in schema:
        for option in schema["anyOf"]:
            try:
                check_schema(value, option)
                return
            except ValueError:
                pass
        raise ValueError("schema_union")
    kind = schema["type"]
    expected = {"object": dict, "array": list, "string": str, "integer": int, "null": type(None)}[kind]
    if type(value) is not expected:
        raise ValueError("schema_type")
    if "enum" in schema and value not in schema["enum"]:
        raise ValueError("schema_enum")
    if kind == "object":
        if set(value) != set(schema["properties"]):
            raise ValueError("schema_fields")
        for key, item in value.items():
            check_schema(item, schema["properties"][key])
    elif kind == "array":
        if len(value) > schema["maxItems"]:
            raise ValueError("schema_array_limit")
        for item in value:
            check_schema(item, schema["items"])
    elif kind == "string":
        if not value.strip() or len(value) > schema.get("maxLength", 8192):
            raise ValueError("schema_text_limit")
        value.encode("utf-8")
    elif kind == "integer" and value < schema.get("minimum", 0):
        raise ValueError("schema_integer")


def validate_output(text, manifest, analysis_id):
    if len(text.encode("utf-8")) > 262144:
        raise ValueError("output_bytes_limit")
    value = strict_json(text)
    check_schema(value, OUTPUT_SCHEMA)
    if value["task_id"] != manifest["task_id"]:
        raise ValueError("foreign_task")
    if not value["decisions"] and not value["limitations"]:
        raise ValueError("empty_decisions_require_reason")
    sources = {s["source_id"]: s for s in manifest["sources"]}
    changes = {s["change_id"] for s in sources.values() if s["source_type"] == "change"}
    seen = set()
    decisions = []
    namespace = uuid.UUID(analysis_id)
    for decision in value["decisions"]:
        if decision["local_id"] in seen:
            raise ValueError("duplicate_id")
        seen.add(decision["local_id"])
        decision_id = str(uuid.uuid5(namespace, "decision:" + decision["local_id"]))
        references = []
        explicit_quote = False
        for ref in decision["evidence_refs"]:
            if ref["local_id"] in seen:
                raise ValueError("duplicate_id")
            seen.add(ref["local_id"])
            if ref["task_id"] != value["task_id"]:
                raise ValueError("foreign_task")
            source = sources.get(ref["source_id"])
            if source is None:
                raise ValueError("unknown_or_omitted_source")
            for key in ("task_id", "source_type", "event_sequence", "change_id", "source_locator", "source_hash"):
                if ref[key] != source[key]:
                    raise ValueError("reference_mismatch")
            if digest(source["text"]) != ref["source_hash"]:
                raise ValueError("source_hash_mismatch")
            if ref["quote"] is not None and ref["quote"] not in source["text"]:
                raise ValueError("quote_mismatch")
            explicit_quote |= source["source_type"] == "event" and ref["quote"] is not None
            references.append(dict(ref, evidence_id=str(uuid.uuid5(namespace, "evidence:" + ref["local_id"])),
                                   decision_id=decision_id, validation_status="reference_verified",
                                   semantic_status="human_review_required"))
        links = decision["code_change_refs"]
        if len(set(links)) != len(links) or any(link not in changes for link in links):
            raise ValueError("invalid_change_relationship")
        if not links and not decision["limitations"]:
            raise ValueError("missing_change_link_requires_reason")
        status = decision["evidence_status"]
        if not references or decision["why"] is None:
            status = "insufficient"
        elif manifest["omissions"] and status == "supported":
            status = "unverifiable"
        if decision["rationale_kind"] == "explicit" and decision["why"] is not None and not explicit_quote:
            raise ValueError("explicit_reason_requires_event_quote")
        if status != "supported" and not decision["limitations"]:
            raise ValueError("limited_evidence_requires_reason")
        decisions.append(dict(decision, decision_id=decision_id, evidence_refs=references,
                              model_evidence_status=decision["evidence_status"], evidence_status=status,
                              review_status="unreviewed", semantic_status="human_review_required"))
    return dict(schema_version=1, analysis_id=analysis_id, task_id=value["task_id"], decisions=decisions,
                limitations=value["limitations"], validation_status="passed",
                evidence_status="insufficient" if not decisions or any(d["evidence_status"] == "insufficient" for d in decisions)
                else "unverifiable" if any(d["evidence_status"] == "unverifiable" for d in decisions) else "supported",
                semantic_status="human_review_required")

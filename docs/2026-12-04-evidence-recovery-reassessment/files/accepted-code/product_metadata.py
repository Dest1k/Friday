"""Bounded offline G1 validators for PRODUCT-METADATA-R2; no CLI or product I/O."""

import hashlib
import json
import os
from pathlib import Path
import re
import stat


__all__ = [
    "MetadataError",
    "validate_release_data_format",
    "validate_backup_observed_format",
    "canonical_json_bytes",
    "canonical_safe_digest",
    "evaluate_qualified_acceptance",
]

MAX_JSON_BYTES = 1_000_000
MAX_DEPTH = 40
MAX_NODES = 100_000
MAX_STRING_BYTES = 16_384
MAX_CONTAINER_ITEMS = 4096
MAX_INT = 2**63 - 1
DOMAIN_SEPARATOR = b"friday.product.metadata.digest.v1\0"
SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")
HEX40_RE = re.compile(r"[0-9a-f]{40}\Z")


class MetadataError(ValueError):
    def __init__(self, code, path="$", detail=None):
        self.code = code
        self.path = path
        self.detail = detail
        message = f"{code} at {path}"
        if detail:
            message += f": {detail}"
        super().__init__(message)


def _fail(code, path, detail=None):
    raise MetadataError(code, path, detail)


def _object_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            _fail("DUPLICATE_KEY", "$", key)
        result[key] = value
    return result


def _reject_constant(value):
    _fail("NON_FINITE_NUMBER", "$", value)


def _reject_float(value):
    _fail("FLOAT_NOT_ALLOWED", "$", value)


def _parse_int(value):
    number = int(value)
    if abs(number) > MAX_INT:
        _fail("INTEGER_OUT_OF_RANGE", "$")
    return number


def _read_path(path):
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        _fail("JSON_READ_ERROR", str(path), str(exc))
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            _fail("JSON_NOT_REGULAR", str(path))
        if info.st_size > MAX_JSON_BYTES:
            _fail("JSON_TOO_LARGE", str(path))
        with os.fdopen(fd, "rb") as stream:
            fd = -1
            raw = stream.read(MAX_JSON_BYTES + 1)
    finally:
        if fd >= 0:
            os.close(fd)
    if len(raw) > MAX_JSON_BYTES:
        _fail("JSON_TOO_LARGE", str(path))
    return raw


def _parse_json(source):
    if isinstance(source, Path):
        raw = _read_path(source)
    elif isinstance(source, bytes):
        if len(source) > MAX_JSON_BYTES:
            _fail("JSON_TOO_LARGE")
        raw = source
    elif isinstance(source, str):
        raw = source.encode("utf-8")
        if len(raw) > MAX_JSON_BYTES:
            _fail("JSON_TOO_LARGE")
    else:
        return source
    if raw.startswith(b"\xef\xbb\xbf"):
        _fail("JSON_BOM_NOT_ALLOWED")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        _fail("JSON_UTF8_ERROR", "$", str(exc))
    try:
        return json.loads(
            text,
            object_pairs_hook=_object_pairs,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
            parse_int=_parse_int,
        )
    except MetadataError:
        raise
    except (json.JSONDecodeError, RecursionError) as exc:
        _fail("JSON_PARSE_ERROR", "$", str(exc))


def _check_json(value, path="$", depth=0, counter=None):
    if counter is None:
        counter = [0]
    counter[0] += 1
    if counter[0] > MAX_NODES:
        _fail("JSON_TOO_COMPLEX", path)
    if depth > MAX_DEPTH:
        _fail("JSON_TOO_DEEP", path)
    if value is None or type(value) is bool or type(value) is int:
        if type(value) is int and abs(value) > MAX_INT:
            _fail("INTEGER_OUT_OF_RANGE", path)
        return
    if type(value) is float:
        _fail("NON_FINITE_NUMBER" if not -float("inf") < value < float("inf") else "FLOAT_NOT_ALLOWED", path)
    if type(value) is str:
        if len(value.encode("utf-8")) > MAX_STRING_BYTES:
            _fail("STRING_TOO_LONG", path)
        return
    if type(value) is list:
        if len(value) > MAX_CONTAINER_ITEMS:
            _fail("ARRAY_TOO_LARGE", path)
        for index, item in enumerate(value):
            _check_json(item, f"{path}[{index}]", depth + 1, counter)
        return
    if type(value) is dict:
        if len(value) > MAX_CONTAINER_ITEMS:
            _fail("OBJECT_TOO_LARGE", path)
        for key, item in value.items():
            if type(key) is not str:
                _fail("NON_STRING_KEY", path)
            _check_json(item, f"{path}.{key}", depth + 1, counter)
        return
    _fail("NON_JSON_VALUE", path, type(value).__name__)


def _ascii(value, path, *, nonempty=True):
    if type(value) is not str or not value.isascii() or any(ord(c) < 32 or ord(c) == 127 for c in value):
        _fail("SCHEMA_MISMATCH", path, "expected ASCII text")
    if nonempty and not value:
        _fail("SCHEMA_MISMATCH", path, "empty text")
    return value


def _bool(value, path):
    if type(value) is not bool:
        _fail("SCHEMA_MISMATCH", path, "expected boolean")
    return value


def _int(value, path):
    if type(value) is not int or not 0 <= value <= MAX_INT:
        _fail("SCHEMA_MISMATCH", path, "expected nonnegative signed-64 integer")
    return value


def _sha(value, path):
    if type(value) is not str or SHA256_RE.fullmatch(value) is None:
        _fail("SCHEMA_MISMATCH", path, "expected lowercase SHA-256")
    return value


def _hex40(value, path):
    if type(value) is not str or HEX40_RE.fullmatch(value) is None:
        _fail("SCHEMA_MISMATCH", path, "expected lowercase 40-hex identity")
    return value


def _enum(value, allowed, path):
    if value not in allowed:
        _fail("SCHEMA_MISMATCH", path, f"expected one of {sorted(allowed)}")
    return value


def _object(value, keys, path):
    if type(value) is not dict:
        _fail("SCHEMA_MISMATCH", path, "expected object")
    expected = set(keys)
    actual = set(value)
    for key in sorted(actual - expected):
        _fail("ADDITIONAL_KEY", f"{path}.{key}")
    for key in sorted(expected - actual):
        _fail("MISSING_KEY", f"{path}.{key}")
    return value


def _list(value, path):
    if type(value) is not list:
        _fail("SCHEMA_MISMATCH", path, "expected array")
    return value


def _raw_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _sort_key(field, value):
    if field in {"supersedes", "unknowns", "scope_classes", "durable_sidecar_classes", "required_recovery_roles", "historical_evidence_refs", "unknown_effect_classes"}:
        return value
    if field in {"source_refs", "migration_evidence_refs", "immutable_source_refs", "evidence_refs"}:
        return value["path"], value["sha256"], value["role"]
    if field == "stores":
        return value["store_kind"]
    if field in {"catalog_classes", "workspace_cache_runtime", "effect_receipt_classes", "route_ledger_classes", "delivery_ledger_classes"}:
        return value["class_name"]
    if field == "compatibility":
        return value["edge_id"]
    if field == "generation_bindings":
        return value["store_kind"], _raw_json(value["release_id"])
    if field == "selected_generation_bindings":
        return value["store_kind"], value["release_id"]
    if field == "cohorts":
        return value["scope_class"], value["store_kind"]
    if field == "source_backup_members":
        return value["member_class"], value["presence"], value["observation_class"], _raw_json(value["raw_digest"])
    _fail("UNCLASSIFIED_ARRAY", "$", field)


def _unique_key(field, value):
    if field == "stores":
        return value["store_kind"]
    if field == "compatibility":
        return value["edge_id"]
    if field in {"catalog_classes", "workspace_cache_runtime", "effect_receipt_classes", "route_ledger_classes", "delivery_ledger_classes"}:
        return value["class_name"]
    if field == "cohorts":
        return value["scope_class"], value["store_kind"]
    if field == "generation_bindings":
        return value["store_kind"], _raw_json(value["release_id"])
    if field == "selected_generation_bindings":
        return value["store_kind"], value["release_id"]
    if field in {"supersedes", "unknowns", "scope_classes", "durable_sidecar_classes", "required_recovery_roles", "historical_evidence_refs", "unknown_effect_classes"}:
        return value
    return None


def _sort_array(items, field, path, *, preserve=False):
    serialized = [_raw_json(item) for item in items]
    if len(set(serialized)) != len(serialized):
        _fail("DUPLICATE_ENTRY", path)
    if preserve:
        return items
    result = sorted(items, key=lambda item: _sort_key(field, item))
    unique = _unique_key(field, result[0]) if result else None
    if result and unique is not None:
        for index in range(1, len(result)):
            current = _unique_key(field, result[index])
            previous = _unique_key(field, result[index - 1])
            if current == previous:
                _fail("DUPLICATE_ENTRY", path, str(current))
    return result


def _canonical_value(value, field=None, path="$"):
    if type(value) is dict:
        return {key: _canonical_value(value[key], key, f"{path}.{key}") for key in sorted(value)}
    if type(value) is list:
        items = [_canonical_value(item, None, f"{path}[{index}]") for index, item in enumerate(value)]
        if field is None:
            _fail("UNCLASSIFIED_ARRAY", path)
        return _sort_array(items, field, path, preserve=field == "preconditions")
    return value


def _closed_projection(value):
    if "schema" in value:
        return value
    for marker in ("scope_classes", "preconditions", "count"):
        if marker in value:
            _object(value, {marker}, "$")
            break
    return value


def canonical_json_bytes(source):
    value = _parse_json(source)
    _check_json(value)
    if type(value) is not dict:
        _fail("SCHEMA_MISMATCH", "$", "canonical projection must be an object")
    if value.get("schema") == "friday.product.release-data-format.v1":
        value = validate_release_data_format(value)
    elif value.get("schema") == "friday.product.backup-observed-format.v1":
        value = validate_backup_observed_format(value)
    value = _closed_projection(value)
    return _raw_json(_canonical_value(value)).encode("utf-8")


def canonical_safe_digest(source):
    return hashlib.sha256(DOMAIN_SEPARATOR + canonical_json_bytes(source)).hexdigest()


def _typed(value, statuses, path):
    _object(value, {"status", "value"}, path)
    status = _enum(value["status"], statuses, f"{path}.status")
    return status


def _generation(value, path):
    status = _typed(value, {"DECLARED", "UNKNOWN"}, path)
    if status == "DECLARED":
        _ascii(value["value"], f"{path}.value")
    elif value["value"] is not None:
        _fail("SCHEMA_MISMATCH", f"{path}.value")
    return {"status": status, "value": value["value"]}


def _historical(value, path):
    status = _typed(value, {"KNOWN", "UNKNOWN"}, path)
    if status == "KNOWN":
        _ascii(value["value"], f"{path}.value")
    elif value["value"] is not None:
        _fail("SCHEMA_MISMATCH", f"{path}.value")
    return {"status": status, "value": value["value"]}


def _migration(value, path):
    status = _typed(value, {"PRESENT", "NOT_APPLICABLE", "UNKNOWN"}, path)
    if status == "PRESENT":
        _sha(value["value"], f"{path}.value")
        if value["value"] == "0" * 64:
            _fail("SCHEMA_MISMATCH", f"{path}.value", "placeholder zero digest")
    elif value["value"] is not None:
        _fail("SCHEMA_MISMATCH", f"{path}.value")
    return {"status": status, "value": value["value"]}


def _observed_digest(value, path, *, member=False):
    statuses = {"OBSERVED", "UNKNOWN"} | ({"NOT_APPLICABLE"} if member else set())
    status = _typed(value, statuses, path)
    if status == "OBSERVED":
        _sha(value["value"], f"{path}.value")
    elif value["value"] is not None:
        _fail("SCHEMA_MISMATCH", f"{path}.value")
    return {"status": status, "value": value["value"]}


def _observed_text(value, path):
    status = _typed(value, {"OBSERVED", "UNKNOWN"}, path)
    if status == "OBSERVED":
        _ascii(value["value"], f"{path}.value")
    elif value["value"] is not None:
        _fail("SCHEMA_MISMATCH", f"{path}.value")
    return {"status": status, "value": value["value"]}


def _observed_int(value, path):
    status = _typed(value, {"OBSERVED", "UNKNOWN"}, path)
    if status == "OBSERVED":
        _int(value["value"], f"{path}.value")
    elif value["value"] is not None:
        _fail("SCHEMA_MISMATCH", f"{path}.value")
    return {"status": status, "value": value["value"]}


def _count(value, path):
    if type(value) is not dict:
        _fail("SCHEMA_MISMATCH", path, "expected count object")
    status = value.get("status")
    if status == "PARTIAL":
        _object(value, {"status", "minimum", "maximum"}, path)
        minimum = _int(value["minimum"], f"{path}.minimum")
        maximum = value["maximum"]
        if maximum is not None:
            _int(maximum, f"{path}.maximum")
            if minimum > maximum:
                _fail("SCHEMA_MISMATCH", f"{path}.maximum", "minimum exceeds maximum")
        return {"status": status, "minimum": minimum, "maximum": maximum}
    _object(value, {"status", "value"}, path)
    _enum(status, {"OBSERVED", "UNKNOWN"}, f"{path}.status")
    if status == "OBSERVED":
        _int(value["value"], f"{path}.value")
    elif value["value"] is not None:
        _fail("SCHEMA_MISMATCH", f"{path}.value")
    return {"status": status, "value": value["value"]}


def _release_reference(value, path):
    status = _typed(value, {"OBSERVED", "NOT_APPLICABLE", "UNKNOWN"}, path)
    if status == "OBSERVED":
        _ascii(value["value"], f"{path}.value")
    elif value["value"] is not None:
        _fail("SCHEMA_MISMATCH", f"{path}.value")
    return {"status": status, "value": value["value"]}


def _refs(value, path, field):
    result = []
    for index, item in enumerate(_list(value, path)):
        at = f"{path}[{index}]"
        _object(item, {"path", "sha256", "role"}, at)
        result.append({"path": _ascii(item["path"], f"{at}.path"), "sha256": _sha(item["sha256"], f"{at}.sha256"), "role": _ascii(item["role"], f"{at}.role")})
    seen = {}
    for item in result:
        key = item["path"], item["role"]
        if key in seen and seen[key] != item["sha256"]:
            _fail("CONFLICT", path, f"conflicting digests for {key}")
        seen[key] = item["sha256"]
    return _sort_array(result, field, path)


def _strings(value, path, field, *, nonempty=False):
    items = [_ascii(item, f"{path}[{index}]") for index, item in enumerate(_list(value, path))]
    if nonempty and not items:
        _fail("SCHEMA_MISMATCH", path, "array must not be empty")
    return _sort_array(items, field, path)


def _scope_classes(value, path):
    items = _list(value, path)
    if not items:
        _fail("SCHEMA_MISMATCH", path, "array must not be empty")
    normalized = []
    for index, item in enumerate(items):
        at = f"{path}[{index}]"
        _ascii(item, at)
        normalized.append(_enum(item, {"GLOBAL", "PROFILE", "SHARED"}, at))
    return _sort_array(normalized, "scope_classes", path)


def _release_projection(value, path):
    keys = {"sqlite_schema_class", "fts_storage_class", "catalog_classes", "occurrence_class", "display_trigger_class", "display_cache_class", "uid_cohort_class", "ledger_contract_class", "ack_column_class", "origin_marker_class", "durable_sidecar_classes"}
    _object(value, keys, path)
    catalog = []
    for index, item in enumerate(_list(value["catalog_classes"], f"{path}.catalog_classes")):
        at = f"{path}.catalog_classes[{index}]"
        _object(item, {"class_name", "class_value"}, at)
        catalog.append({"class_name": _ascii(item["class_name"], f"{at}.class_name"), "class_value": _ascii(item["class_value"], f"{at}.class_value")})
    result = {key: _ascii(value[key], f"{path}.{key}") for key in keys - {"catalog_classes", "durable_sidecar_classes"}}
    result["catalog_classes"] = _sort_array(catalog, "catalog_classes", f"{path}.catalog_classes")
    result["durable_sidecar_classes"] = _strings(value["durable_sidecar_classes"], f"{path}.durable_sidecar_classes", "durable_sidecar_classes")
    return result


def validate_release_data_format(source):
    value = _parse_json(source)
    _check_json(value)
    root = {"schema", "declaration_id", "status", "issued_at", "issuer", "release", "provenance", "stores", "compatibility", "unknowns"}
    _object(value, root, "$")
    if value["schema"] != "friday.product.release-data-format.v1":
        _fail("SCHEMA_MISMATCH", "$.schema")
    status = _enum(value["status"], {"DRAFT_UNATTESTED", "QUALIFIED_DECLARATION", "LEGACY_NEWLY_QUALIFIED_DECLARATION", "WITHDRAWN"}, "$.status")
    result = {
        "schema": value["schema"],
        "declaration_id": _ascii(value["declaration_id"], "$.declaration_id"),
        "status": status,
        "issued_at": _ascii(value["issued_at"], "$.issued_at"),
    }
    issuer = _object(value["issuer"], {"role", "identity_ref"}, "$.issuer")
    result["issuer"] = {"role": _ascii(issuer["role"], "$.issuer.role"), "identity_ref": _ascii(issuer["identity_ref"], "$.issuer.identity_ref")}
    release = _object(value["release"], {"product", "release_id", "source_commit", "source_tree", "native_receipt_sha256", "project_map_sha256", "variant_id"}, "$.release")
    result["release"] = {
        "product": _ascii(release["product"], "$.release.product"),
        "release_id": _ascii(release["release_id"], "$.release.release_id"),
        "source_commit": _hex40(release["source_commit"], "$.release.source_commit"),
        "source_tree": _hex40(release["source_tree"], "$.release.source_tree"),
        "native_receipt_sha256": _sha(release["native_receipt_sha256"], "$.release.native_receipt_sha256"),
        "project_map_sha256": _sha(release["project_map_sha256"], "$.release.project_map_sha256"),
        "variant_id": _ascii(release["variant_id"], "$.release.variant_id"),
    }
    provenance = _object(value["provenance"], {"declaration_origin", "historical_generation_discovered", "historical_generation_value", "supersedes", "source_refs", "migration_evidence_refs"}, "$.provenance")
    discovered = _bool(provenance["historical_generation_discovered"], "$.provenance.historical_generation_discovered")
    historical = _historical(provenance["historical_generation_value"], "$.provenance.historical_generation_value")
    if discovered != (historical["status"] == "KNOWN"):
        _fail("SCHEMA_MISMATCH", "$.provenance.historical_generation_discovered")
    result["provenance"] = {
        "declaration_origin": _ascii(provenance["declaration_origin"], "$.provenance.declaration_origin"),
        "historical_generation_discovered": discovered,
        "historical_generation_value": historical,
        "supersedes": _strings(provenance["supersedes"], "$.provenance.supersedes", "supersedes"),
        "source_refs": _refs(provenance["source_refs"], "$.provenance.source_refs", "source_refs"),
        "migration_evidence_refs": _refs(provenance["migration_evidence_refs"], "$.provenance.migration_evidence_refs", "migration_evidence_refs"),
    }
    stores = []
    for index, store in enumerate(_list(value["stores"], "$.stores")):
        at = f"$.stores[{index}]"
        _object(store, {"store_kind", "scope_classes", "generation_id", "format_projection", "migration_declaration"}, at)
        generation = _generation(store["generation_id"], f"{at}.generation_id")
        migration = _migration(store["migration_declaration"], f"{at}.migration_declaration")
        if status != "DRAFT_UNATTESTED" and (generation["status"] != "DECLARED" or migration["status"] == "UNKNOWN"):
            _fail("SCHEMA_MISMATCH", at, "qualified status requires declared generation and resolved migration")
        stores.append({
            "store_kind": _ascii(store["store_kind"], f"{at}.store_kind"),
            "scope_classes": _scope_classes(store["scope_classes"], f"{at}.scope_classes"),
            "generation_id": generation,
            "format_projection": _release_projection(store["format_projection"], f"{at}.format_projection"),
            "migration_declaration": migration,
        })
    if not stores:
        _fail("SCHEMA_MISMATCH", "$.stores", "at least one store is required")
    result["stores"] = _sort_array(stores, "stores", "$.stores")
    edges = []
    edge_signatures = {}
    for index, edge in enumerate(_list(value["compatibility"], "$.compatibility")):
        at = f"$.compatibility[{index}]"
        keys = {"edge_id", "source_release_id", "source_generation_id", "target_release_id", "target_generation_id", "operation", "result", "migration_required", "preconditions", "migration_declaration", "evidence_refs"}
        _object(edge, keys, at)
        operation = _enum(edge["operation"], {"READ", "WRITE", "MIGRATE", "RESTORE"}, f"{at}.operation")
        outcome = _enum(edge["result"], {"COMPATIBLE", "INCOMPATIBLE", "REQUIRES_MIGRATION", "RESTORE_ONLY", "UNKNOWN"}, f"{at}.result")
        source_generation = _generation(edge["source_generation_id"], f"{at}.source_generation_id")
        target_generation = _generation(edge["target_generation_id"], f"{at}.target_generation_id")
        if status != "DRAFT_UNATTESTED" and (source_generation["status"] != "DECLARED" or target_generation["status"] != "DECLARED"):
            _fail("SCHEMA_MISMATCH", at, "qualified edge requires declared generations")
        preconditions = []
        for p_index, precondition in enumerate(_list(edge["preconditions"], f"{at}.preconditions")):
            p_at = f"{at}.preconditions[{p_index}]"
            _object(precondition, {"condition_class", "requires_migration"}, p_at)
            preconditions.append({"condition_class": _ascii(precondition["condition_class"], f"{p_at}.condition_class"), "requires_migration": _bool(precondition["requires_migration"], f"{p_at}.requires_migration")})
        preconditions = _sort_array(preconditions, "preconditions", f"{at}.preconditions", preserve=True)
        expected = operation == "MIGRATE" or outcome == "REQUIRES_MIGRATION" or any(item["requires_migration"] for item in preconditions)
        required = _bool(edge["migration_required"], f"{at}.migration_required")
        if required != expected:
            _fail("SCHEMA_MISMATCH", f"{at}.migration_required")
        migration = _migration(edge["migration_declaration"], f"{at}.migration_declaration")
        if expected:
            if migration["status"] == "UNKNOWN" and status == "DRAFT_UNATTESTED":
                pass
            elif migration["status"] != "PRESENT":
                _fail("SCHEMA_MISMATCH", f"{at}.migration_declaration")
        elif migration["status"] != "NOT_APPLICABLE":
            _fail("SCHEMA_MISMATCH", f"{at}.migration_declaration")
        normalized = {
            "edge_id": _ascii(edge["edge_id"], f"{at}.edge_id"),
            "source_release_id": _ascii(edge["source_release_id"], f"{at}.source_release_id"),
            "source_generation_id": source_generation,
            "target_release_id": _ascii(edge["target_release_id"], f"{at}.target_release_id"),
            "target_generation_id": target_generation,
            "operation": operation,
            "result": outcome,
            "migration_required": required,
            "preconditions": preconditions,
            "migration_declaration": migration,
            "evidence_refs": _refs(edge["evidence_refs"], f"{at}.evidence_refs", "evidence_refs"),
        }
        signature = (normalized["source_release_id"], _raw_json(source_generation), normalized["target_release_id"], _raw_json(target_generation), operation)
        if signature in edge_signatures:
            _fail("CONFLICT", at, "duplicate directional operation")
        edge_signatures[signature] = normalized
        edges.append(normalized)
    result["compatibility"] = _sort_array(edges, "compatibility", "$.compatibility")
    result["unknowns"] = _strings(value["unknowns"], "$.unknowns", "unknowns")
    if status == "LEGACY_NEWLY_QUALIFIED_DECLARATION":
        if result["provenance"]["declaration_origin"] != "NEW_SOURCE_QUALIFIED_DECLARATION" or discovered or historical["status"] != "UNKNOWN":
            _fail("SCHEMA_MISMATCH", "$.provenance", "invalid new-qualified legacy provenance")
    return result


def _class_counts(value, path, field):
    result = []
    for index, item in enumerate(_list(value, path)):
        at = f"{path}[{index}]"
        _object(item, {"class_name", "count"}, at)
        result.append({"class_name": _ascii(item["class_name"], f"{at}.class_name"), "count": _count(item["count"], f"{at}.count")})
    return _sort_array(result, field, path)


def _observed_projection(value, path):
    keys = {"sqlite_schema_version", "fts_storage_version", "occurrence_column", "display_trigger_class", "display_cache_class", "uid_cohort_class", "ledger_contract_class", "ack_column_class", "origin_marker_class", "wal_class", "shm_present", "durable_sidecar_classes", "catalog_classes"}
    _object(value, keys, path)
    catalog = []
    for index, item in enumerate(_list(value["catalog_classes"], f"{path}.catalog_classes")):
        at = f"{path}.catalog_classes[{index}]"
        _object(item, {"class_name", "class_value"}, at)
        catalog.append({"class_name": _ascii(item["class_name"], f"{at}.class_name"), "class_value": _observed_text(item["class_value"], f"{at}.class_value")})
    return {
        "sqlite_schema_version": _observed_int(value["sqlite_schema_version"], f"{path}.sqlite_schema_version"),
        "fts_storage_version": _observed_int(value["fts_storage_version"], f"{path}.fts_storage_version"),
        "occurrence_column": _enum(value["occurrence_column"], {"PRESENT", "ABSENT", "UNKNOWN"}, f"{path}.occurrence_column"),
        "display_trigger_class": _observed_text(value["display_trigger_class"], f"{path}.display_trigger_class"),
        "display_cache_class": _observed_text(value["display_cache_class"], f"{path}.display_cache_class"),
        "uid_cohort_class": _observed_text(value["uid_cohort_class"], f"{path}.uid_cohort_class"),
        "ledger_contract_class": _observed_text(value["ledger_contract_class"], f"{path}.ledger_contract_class"),
        "ack_column_class": _observed_text(value["ack_column_class"], f"{path}.ack_column_class"),
        "origin_marker_class": _observed_text(value["origin_marker_class"], f"{path}.origin_marker_class"),
        "wal_class": _enum(value["wal_class"], {"ABSENT", "EMPTY", "POPULATED", "UNKNOWN"}, f"{path}.wal_class"),
        "shm_present": _enum(value["shm_present"], {"ABSENT", "PRESENT", "UNKNOWN"}, f"{path}.shm_present"),
        "durable_sidecar_classes": _strings(value["durable_sidecar_classes"], f"{path}.durable_sidecar_classes", "durable_sidecar_classes"),
        "catalog_classes": _sort_array(catalog, "catalog_classes", f"{path}.catalog_classes"),
    }


def _has_unknown(value):
    if type(value) is dict:
        if value.get("status") in {"UNKNOWN", "PARTIAL"}:
            return True
        return any(_has_unknown(item) for item in value.values())
    if type(value) is list:
        return any(_has_unknown(item) for item in value)
    return value == "UNKNOWN"


def _member_roster(projection, members, path, *, exact=False):
    required = {"MAIN", "WAL", "SHM", "JOURNAL", *projection["durable_sidecar_classes"]}
    by_class = {}
    for member in members:
        by_class.setdefault(member["member_class"], []).append(member)
    for role in sorted(required):
        rows = by_class.get(role, [])
        if not rows:
            _fail("MISSING_MEMBER", path, role)
        if len(rows) != 1:
            _fail("DUPLICATE_MEMBER", path, role)
    if exact and set(by_class) != required:
        _fail("INVALID_CURRENT_CUT", path, "unexpected or ambiguous member classes")
    for role, field, present_values in (
        ("WAL", "wal_class", {"EMPTY", "POPULATED"}),
        ("SHM", "shm_present", {"PRESENT"}),
    ):
        state = projection[field]
        expected = "PRESENT" if state in present_values else "ABSENT" if state == "ABSENT" else "UNKNOWN"
        if by_class[role][0]["presence"] != expected:
            _fail("SCHEMA_MISMATCH", path, f"{role} presence disagrees with {field}")
    return required


def validate_backup_observed_format(source, *, require_current=False):
    value = _parse_json(source)
    _check_json(value)
    root = {"schema", "backup_id", "backup_operation_id", "cut_id", "cut_kind", "cut_status", "observed_at", "writer_exclusion", "same_cut_proof_sha256", "backup_payload_manifest_sha256", "install_binding", "deployment", "cohorts", "recovery_role_counts", "declared_compatibility", "unknowns"}
    _object(value, root, "$")
    if value["schema"] != "friday.product.backup-observed-format.v1":
        _fail("SCHEMA_MISMATCH", "$.schema")
    result = {"schema": value["schema"]}
    for key in ("backup_id", "backup_operation_id", "cut_id", "observed_at"):
        result[key] = _ascii(value[key], f"$.{key}")
    result["cut_kind"] = _enum(value["cut_kind"], {"ORDINARY_STOPPED_PRODUCT_BACKUP"}, "$.cut_kind")
    result["cut_status"] = _enum(value["cut_status"], {"COMPLETE", "PARTIAL", "UNKNOWN"}, "$.cut_status")
    result["writer_exclusion"] = _enum(value["writer_exclusion"], {"PROVEN", "NOT_PROVEN", "UNKNOWN"}, "$.writer_exclusion")
    result["same_cut_proof_sha256"] = _sha(value["same_cut_proof_sha256"], "$.same_cut_proof_sha256")
    result["backup_payload_manifest_sha256"] = _sha(value["backup_payload_manifest_sha256"], "$.backup_payload_manifest_sha256")
    binding = _object(value["install_binding"], {"runtime_install_receipt_sha256", "release_artifact_manifest_sha256", "release_declaration_sha256", "release_id", "generation_bindings", "binding_status"}, "$.install_binding")
    bindings = []
    for index, item in enumerate(_list(binding["generation_bindings"], "$.install_binding.generation_bindings")):
        at = f"$.install_binding.generation_bindings[{index}]"
        _object(item, {"store_kind", "release_id", "generation_id"}, at)
        bindings.append({"store_kind": _ascii(item["store_kind"], f"{at}.store_kind"), "release_id": _observed_text(item["release_id"], f"{at}.release_id"), "generation_id": _observed_text(item["generation_id"], f"{at}.generation_id")})
    result["install_binding"] = {
        "runtime_install_receipt_sha256": _observed_digest(binding["runtime_install_receipt_sha256"], "$.install_binding.runtime_install_receipt_sha256"),
        "release_artifact_manifest_sha256": _observed_digest(binding["release_artifact_manifest_sha256"], "$.install_binding.release_artifact_manifest_sha256"),
        "release_declaration_sha256": _observed_digest(binding["release_declaration_sha256"], "$.install_binding.release_declaration_sha256"),
        "release_id": _observed_text(binding["release_id"], "$.install_binding.release_id"),
        "generation_bindings": _sort_array(bindings, "generation_bindings", "$.install_binding.generation_bindings"),
        "binding_status": _enum(binding["binding_status"], {"MATCH", "MISMATCH", "UNKNOWN"}, "$.install_binding.binding_status"),
    }
    deployment = _object(value["deployment"], {"release_class", "project_pin_match", "expected_role_relation_counts", "safe_project_role_map_sha256", "native_receipt_match", "variant_id"}, "$.deployment")
    counts = _object(deployment["expected_role_relation_counts"], {"saved_equal", "expected_variant", "missing", "unexpected_or_different", "unknown"}, "$.deployment.expected_role_relation_counts")
    result["deployment"] = {
        "release_class": _enum(deployment["release_class"], {"CORE315", "OTHER", "UNKNOWN"}, "$.deployment.release_class"),
        "project_pin_match": _enum(deployment["project_pin_match"], {"MATCH", "MISMATCH", "UNKNOWN"}, "$.deployment.project_pin_match"),
        "expected_role_relation_counts": {key: _count(counts[key], f"$.deployment.expected_role_relation_counts.{key}") for key in sorted(counts)},
        "safe_project_role_map_sha256": _observed_digest(deployment["safe_project_role_map_sha256"], "$.deployment.safe_project_role_map_sha256"),
        "native_receipt_match": _enum(deployment["native_receipt_match"], {"MATCH", "MISMATCH", "UNKNOWN"}, "$.deployment.native_receipt_match"),
        "variant_id": _observed_text(deployment["variant_id"], "$.deployment.variant_id"),
    }
    cohorts = []
    for index, cohort in enumerate(_list(value["cohorts"], "$.cohorts")):
        at = f"$.cohorts[{index}]"
        _object(cohort, {"scope_class", "store_kind", "equivalent_store_count", "observation_status", "format_projection", "format_descriptor_sha256", "source_backup_members"}, at)
        observation = _enum(cohort["observation_status"], {"OBSERVED", "PARTIAL", "UNKNOWN"}, f"{at}.observation_status")
        count = _count(cohort["equivalent_store_count"], f"{at}.equivalent_store_count")
        if observation == "OBSERVED" and count["status"] != "OBSERVED":
            _fail("SCHEMA_MISMATCH", f"{at}.equivalent_store_count")
        projection = _observed_projection(cohort["format_projection"], f"{at}.format_projection")
        if observation == "OBSERVED" and _has_unknown(projection):
            _fail("SCHEMA_MISMATCH", f"{at}.format_projection", "OBSERVED cohort contains UNKNOWN")
        members = []
        for m_index, member in enumerate(_list(cohort["source_backup_members"], f"{at}.source_backup_members")):
            m_at = f"{at}.source_backup_members[{m_index}]"
            _object(member, {"member_class", "presence", "raw_digest", "observation_class"}, m_at)
            presence = _enum(member["presence"], {"PRESENT", "ABSENT", "UNKNOWN"}, f"{m_at}.presence")
            digest = _observed_digest(member["raw_digest"], f"{m_at}.raw_digest", member=True)
            expected = {"PRESENT": "OBSERVED", "ABSENT": "NOT_APPLICABLE", "UNKNOWN": "UNKNOWN"}[presence]
            if digest["status"] != expected:
                _fail("SCHEMA_MISMATCH", f"{m_at}.raw_digest")
            members.append({"member_class": _ascii(member["member_class"], f"{m_at}.member_class"), "presence": presence, "raw_digest": digest, "observation_class": _ascii(member["observation_class"], f"{m_at}.observation_class")})
        if observation == "OBSERVED" and any(member["presence"] == "UNKNOWN" for member in members):
            _fail("SCHEMA_MISMATCH", f"{at}.source_backup_members", "OBSERVED cohort contains UNKNOWN member")
        members = _sort_array(members, "source_backup_members", f"{at}.source_backup_members")
        _member_roster(projection, members, f"{at}.source_backup_members")
        normalized = {
            "scope_class": _enum(cohort["scope_class"], {"GLOBAL", "PROFILE", "SHARED"}, f"{at}.scope_class"),
            "store_kind": _ascii(cohort["store_kind"], f"{at}.store_kind"),
            "equivalent_store_count": count,
            "observation_status": observation,
            "format_projection": projection,
            "format_descriptor_sha256": _sha(cohort["format_descriptor_sha256"], f"{at}.format_descriptor_sha256"),
            "source_backup_members": members,
        }
        expected_digest = canonical_safe_digest(projection)
        if normalized["format_descriptor_sha256"] != expected_digest:
            _fail("DIGEST_MISMATCH", f"{at}.format_descriptor_sha256")
        cohorts.append(normalized)
    result["cohorts"] = _sort_array(cohorts, "cohorts", "$.cohorts")
    pairs = {(item["scope_class"], item["store_kind"]) for item in cohorts}
    for scope in ("GLOBAL", "PROFILE", "SHARED"):
        if (scope, "SESSION_STATE") not in pairs:
            _fail("MISSING_COHORT", "$.cohorts", f"{scope}/SESSION_STATE")
    kinds = {item["store_kind"] for item in cohorts}
    for kind in ("ROUTE_LEDGER", "DELIVERY_LEDGER"):
        if kind not in kinds:
            _fail("MISSING_COHORT", "$.cohorts", kind)
    recovery = _object(value["recovery_role_counts"], {"workspace_cache_runtime", "effect_receipt_classes", "protected_install_state_class", "route_ledger_classes", "delivery_ledger_classes", "unknown_effect_classes"}, "$.recovery_role_counts")
    result["recovery_role_counts"] = {
        "workspace_cache_runtime": _class_counts(recovery["workspace_cache_runtime"], "$.recovery_role_counts.workspace_cache_runtime", "workspace_cache_runtime"),
        "effect_receipt_classes": _class_counts(recovery["effect_receipt_classes"], "$.recovery_role_counts.effect_receipt_classes", "effect_receipt_classes"),
        "protected_install_state_class": _observed_text(recovery["protected_install_state_class"], "$.recovery_role_counts.protected_install_state_class"),
        "route_ledger_classes": _class_counts(recovery["route_ledger_classes"], "$.recovery_role_counts.route_ledger_classes", "route_ledger_classes"),
        "delivery_ledger_classes": _class_counts(recovery["delivery_ledger_classes"], "$.recovery_role_counts.delivery_ledger_classes", "delivery_ledger_classes"),
        "unknown_effect_classes": _strings(recovery["unknown_effect_classes"], "$.recovery_role_counts.unknown_effect_classes", "unknown_effect_classes"),
    }
    declared = _object(value["declared_compatibility"], {"compatibility_attestation_sha256", "source_release_id", "target_release_id"}, "$.declared_compatibility")
    result["declared_compatibility"] = {
        "compatibility_attestation_sha256": _observed_digest(declared["compatibility_attestation_sha256"], "$.declared_compatibility.compatibility_attestation_sha256"),
        "source_release_id": _observed_text(declared["source_release_id"], "$.declared_compatibility.source_release_id"),
        "target_release_id": _release_reference(declared["target_release_id"], "$.declared_compatibility.target_release_id"),
    }
    result["unknowns"] = _strings(value["unknowns"], "$.unknowns", "unknowns")
    if require_current:
        if result["cut_status"] != "COMPLETE" or result["writer_exclusion"] != "PROVEN":
            _fail("INVALID_CURRENT_CUT", "$", "incomplete or writer-exclusion failure")
        if result["install_binding"]["binding_status"] != "MATCH":
            _fail("MISMATCH", "$.install_binding.binding_status")
        if result["deployment"]["project_pin_match"] != "MATCH" or result["deployment"]["native_receipt_match"] != "MATCH":
            _fail("MISMATCH", "$.deployment")
        if any(item["observation_status"] != "OBSERVED" for item in result["cohorts"]):
            _fail("INVALID_CURRENT_CUT", "$.cohorts")
        for cohort in result["cohorts"]:
            _member_roster(cohort["format_projection"], cohort["source_backup_members"], "$.cohorts.source_backup_members", exact=True)
        if result["unknowns"] or result["recovery_role_counts"]["unknown_effect_classes"] or _has_unknown(result):
            _fail("INVALID_CURRENT_CUT", "$", "UNKNOWN/PARTIAL remains")
    return result


_FACT_KEYS = {
    "status", "issuer_identity", "declaration_origin", "historical_generation_discovered", "historical_generation_status",
    "producer_present", "producer_validated", "producer_result", "producer_identity",
    "reviewer_present", "reviewer_validated", "reviewer_result", "reviewer_identity", "reviewer_role", "reviewer_participated",
    "release_id_match", "source_commit_match", "declaration_digest_match", "provenance_digest_match", "payload_digest_match",
    "source_receipt_match", "manifest_match", "stale", "identity_refs_resolved", "identity_refs_unambiguous",
}


def evaluate_qualified_acceptance(facts):
    if type(facts) is not dict:
        return {"decision": "DECLARATION_REJECTED", "reasons": ["MISSING_FACTS"]}
    if set(facts) != _FACT_KEYS:
        return {"decision": "DECLARATION_REJECTED", "reasons": ["MISSING_OR_ADDITIONAL_FACTS"]}
    reasons = []
    if facts["status"] not in {"QUALIFIED_DECLARATION", "LEGACY_NEWLY_QUALIFIED_DECLARATION"}:
        reasons.append("STATUS_NOT_QUALIFIED")
    for role in ("producer", "reviewer"):
        if facts[f"{role}_present"] is not True:
            reasons.append(f"{role.upper()}_MISSING")
        if facts[f"{role}_validated"] is not True:
            reasons.append(f"{role.upper()}_NOT_VALIDATED")
        if facts[f"{role}_result"] != "PASS":
            reasons.append(f"{role.upper()}_NOT_PASS")
    for field in ("release_id_match", "source_commit_match", "declaration_digest_match", "provenance_digest_match", "payload_digest_match", "source_receipt_match", "manifest_match"):
        if facts[field] is not True:
            reasons.append(field.upper())
    if facts["stale"] is not False:
        reasons.append("STALE_ARTIFACT_FAMILY")
    if facts["identity_refs_resolved"] is not True or facts["identity_refs_unambiguous"] is not True:
        reasons.append("IDENTITY_UNRESOLVED_OR_AMBIGUOUS")
    identities = [facts["issuer_identity"], facts["producer_identity"], facts["reviewer_identity"]]
    if any(type(identity) is not str or not identity or not identity.isascii() for identity in identities):
        reasons.append("IDENTITY_UNRESOLVED_OR_AMBIGUOUS")
    if facts["reviewer_role"] != "INDEPENDENT_NON_AUTHOR" or facts["reviewer_participated"] is not False:
        reasons.append("REVIEWER_NOT_INDEPENDENT")
    if facts["reviewer_identity"] in {facts["issuer_identity"], facts["producer_identity"]}:
        reasons.append("REVIEWER_NOT_INDEPENDENT")
    if facts["status"] == "LEGACY_NEWLY_QUALIFIED_DECLARATION":
        if facts["declaration_origin"] != "NEW_SOURCE_QUALIFIED_DECLARATION" or facts["historical_generation_discovered"] is not False or facts["historical_generation_status"] != "UNKNOWN":
            reasons.append("INVALID_LEGACY_PROVENANCE")
    reasons = list(dict.fromkeys(reasons))
    return {"decision": "DECLARATION_REJECTED" if reasons else "ACCEPT", "reasons": reasons}

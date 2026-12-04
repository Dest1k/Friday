import copy
import hashlib
import json

import pytest

from scripts import product_metadata as pm


def h(value):
    return hashlib.sha256(value.encode()).hexdigest()


def unknown():
    return {"status": "UNKNOWN", "value": None}


def observed(value):
    return {"status": "OBSERVED", "value": value}


def count(value):
    return {"status": "OBSERVED", "value": value}


def make_release():
    return {
        "schema": "friday.product.release-data-format.v1",
        "declaration_id": "draft-synthetic",
        "status": "DRAFT_UNATTESTED",
        "issued_at": "2026-12-03",
        "issuer": {"role": "DRAFT_AUTHOR", "identity_ref": "author"},
        "release": {
            "product": "synthetic",
            "release_id": "Source",
            "source_commit": "1" * 40,
            "source_tree": "2" * 40,
            "native_receipt_sha256": h("native"),
            "project_map_sha256": h("project"),
            "variant_id": "SYNTHETIC",
        },
        "provenance": {
            "declaration_origin": "NEW_SOURCE_QUALIFIED_DECLARATION",
            "historical_generation_discovered": False,
            "historical_generation_value": unknown(),
            "supersedes": ["z-draft", "a-draft"],
            "source_refs": [
                {"path": "src/z", "sha256": h("z"), "role": "SOURCE"},
                {"path": "src/a", "sha256": h("a"), "role": "SOURCE"},
            ],
            "migration_evidence_refs": [{"path": "src/migration", "sha256": h("migration-evidence"), "role": "MIGRATION"}],
        },
        "stores": [{
            "store_kind": "SESSION_STATE",
            "scope_classes": ["PROFILE", "GLOBAL"],
            "generation_id": unknown(),
            "format_projection": {
                "sqlite_schema_class": "SCHEMA_CLASS",
                "fts_storage_class": "FTS_CLASS",
                "catalog_classes": [
                    {"class_name": "z", "class_value": "Z"},
                    {"class_name": "a", "class_value": "A"},
                ],
                "occurrence_class": "OCCURRENCE",
                "display_trigger_class": "TRIGGER",
                "display_cache_class": "CACHE",
                "uid_cohort_class": "UID",
                "ledger_contract_class": "LEDGER",
                "ack_column_class": "ACK",
                "origin_marker_class": "ORIGIN",
                "durable_sidecar_classes": ["WAL", "SHM"],
            },
            "migration_declaration": {"status": "NOT_APPLICABLE", "value": None},
        }],
        "compatibility": [{
            "edge_id": "edge",
            "source_release_id": "Source",
            "source_generation_id": unknown(),
            "target_release_id": "Target",
            "target_generation_id": unknown(),
            "operation": "READ",
            "result": "COMPATIBLE",
            "migration_required": False,
            "preconditions": [
                {"condition_class": "A", "requires_migration": False},
                {"condition_class": "B", "requires_migration": False},
            ],
            "migration_declaration": {"status": "NOT_APPLICABLE", "value": None},
            "evidence_refs": [{"path": "src/edge", "sha256": h("edge-evidence"), "role": "EDGE"}],
        }],
        "unknowns": ["stores.generation_id"],
    }


def make_cohort(scope, store="SESSION_STATE"):
    projection = {
        "sqlite_schema_version": observed(31),
        "fts_storage_version": observed(3),
        "occurrence_column": "PRESENT",
        "display_trigger_class": observed("TRIGGER"),
        "display_cache_class": observed("CACHE"),
        "uid_cohort_class": observed("UID"),
        "ledger_contract_class": observed("LEDGER"),
        "ack_column_class": observed("ACK"),
        "origin_marker_class": observed("ORIGIN"),
        "wal_class": "ABSENT",
        "shm_present": "PRESENT",
        "durable_sidecar_classes": ["WAL", "SHM"],
        "catalog_classes": [{"class_name": "FORMAT", "class_value": observed("X")}],
    }
    return {
        "scope_class": scope,
        "store_kind": store,
        "equivalent_store_count": count(1),
        "observation_status": "OBSERVED",
        "format_projection": projection,
        "format_descriptor_sha256": pm.canonical_safe_digest(projection),
        "source_backup_members": [
            {"member_class": "WAL", "presence": "ABSENT", "raw_digest": {"status": "NOT_APPLICABLE", "value": None}, "observation_class": "PROVEN_ABSENCE"},
            {"member_class": "JOURNAL", "presence": "ABSENT", "raw_digest": {"status": "NOT_APPLICABLE", "value": None}, "observation_class": "PROVEN_ABSENCE"},
            {"member_class": "MAIN", "presence": "PRESENT", "raw_digest": observed(h(scope + store + "main")), "observation_class": "READ"},
            {"member_class": "SHM", "presence": "PRESENT", "raw_digest": observed(h(scope + store + "shm")), "observation_class": "READ"},
        ],
    }


def make_backup():
    cohorts = [
        make_cohort("GLOBAL", "DELIVERY_LEDGER"),
        make_cohort("PROFILE"),
        make_cohort("GLOBAL"),
        make_cohort("SHARED"),
        make_cohort("GLOBAL", "ROUTE_LEDGER"),
    ]
    return {
        "schema": "friday.product.backup-observed-format.v1",
        "backup_id": "synthetic-backup",
        "backup_operation_id": "synthetic-operation",
        "cut_id": "synthetic-cut",
        "cut_kind": "ORDINARY_STOPPED_PRODUCT_BACKUP",
        "cut_status": "COMPLETE",
        "observed_at": "2000-01-01T00:00:00Z",
        "writer_exclusion": "PROVEN",
        "same_cut_proof_sha256": h("cut"),
        "backup_payload_manifest_sha256": h("payload"),
        "install_binding": {
            "runtime_install_receipt_sha256": observed(h("receipt")),
            "release_artifact_manifest_sha256": observed(h("manifest")),
            "release_declaration_sha256": observed(h("declaration")),
            "release_id": observed("Core315"),
            "generation_bindings": [
                {"store_kind": kind, "release_id": observed("Core315"), "generation_id": observed("synthetic-generation")}
                for kind in ("SESSION_STATE", "ROUTE_LEDGER", "DELIVERY_LEDGER")
            ],
            "binding_status": "MATCH",
        },
        "deployment": {
            "release_class": "CORE315",
            "project_pin_match": "MATCH",
            "expected_role_relation_counts": {
                "saved_equal": count(0), "expected_variant": count(0), "missing": count(0),
                "unexpected_or_different": count(0), "unknown": count(0),
            },
            "safe_project_role_map_sha256": observed(h("roles")),
            "native_receipt_match": "MATCH",
            "variant_id": observed("SYNTHETIC"),
        },
        "cohorts": cohorts,
        "recovery_role_counts": {
            "workspace_cache_runtime": [{"class_name": "WORKSPACE", "count": count(0)}],
            "effect_receipt_classes": [{"class_name": "RECEIPT", "count": count(0)}],
            "protected_install_state_class": observed("PRESENT_CLASS"),
            "route_ledger_classes": [{"class_name": "ROUTE", "count": count(0)}],
            "delivery_ledger_classes": [{"class_name": "DELIVERY", "count": count(0)}],
            "unknown_effect_classes": [],
        },
        "declared_compatibility": {
            "compatibility_attestation_sha256": observed(h("compatibility")),
            "source_release_id": observed("Core315"),
            "target_release_id": {"status": "NOT_APPLICABLE", "value": None},
        },
        "unknowns": [],
    }


def at(document, path):
    value = document
    for part in path.split("."):
        value = value[int(part)] if part.isdigit() else value[part]
    return value


def error_code(exc):
    return exc.value.code


def test_v1_set_array_canonical_bytes_and_digest():
    left = {"scope_classes": ["PROFILE", "GLOBAL"]}
    right = {"scope_classes": ["GLOBAL", "PROFILE"]}
    expected = b'{"scope_classes":["GLOBAL","PROFILE"]}'
    assert pm.canonical_json_bytes(left) == expected == pm.canonical_json_bytes(right)
    assert pm.canonical_safe_digest(left) == pm.canonical_safe_digest(right) == "50607c2455bad8d97e48e07134ed235ff08880ca0e3e5e2f8426d68a7fd7d01d"


def test_v2_precondition_order_sensitive_vector():
    value = {"preconditions": [{"condition_class": "A", "requires_migration": False}, {"condition_class": "B", "requires_migration": False}]}
    assert pm.canonical_safe_digest(value) == "31724c4074f87333c77e097db6ac0bed68fa55480f00476f6468ee0ac63c9d71"
    assert pm.canonical_safe_digest({"preconditions": list(reversed(value["preconditions"]))}) != pm.canonical_safe_digest(value)
    release = make_release()
    normalized = pm.validate_release_data_format(release)
    assert [row["condition_class"] for row in normalized["compatibility"][0]["preconditions"]] == ["A", "B"]


def test_v3_additional_key_rejected_before_digest():
    vector = {"scope_classes": ["GLOBAL"], "extra": 1}
    with pytest.raises(pm.MetadataError) as exc:
        pm.canonical_json_bytes(vector)
    assert error_code(exc) == "ADDITIONAL_KEY"
    with pytest.raises(pm.MetadataError) as exc:
        pm.canonical_safe_digest(vector)
    assert error_code(exc) == "ADDITIONAL_KEY"


def test_full_release_additional_key_remains_rejected():
    release = make_release(); release["extra"] = 1
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_release_data_format(release)
    assert error_code(exc) == "ADDITIONAL_KEY"


def test_v4_unknown_retained_and_raw_digest_domain_differs():
    value = {"count": unknown()}
    canonical = pm.canonical_json_bytes(value)
    assert canonical == b'{"count":{"status":"UNKNOWN","value":null}}'
    assert pm.canonical_safe_digest(value) == "42a303f10981768555307f690f8c41f7ce7a4096dc987b493c88c2a5f069485e"
    assert hashlib.sha256(canonical).hexdigest() != pm.canonical_safe_digest(value)


@pytest.mark.parametrize("raw", [b'{"x":NaN}', b'{"x":Infinity}', b'{"x":-Infinity}'])
def test_nonfinite_json_rejected(raw):
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_release_data_format(raw)
    assert error_code(exc) == "NON_FINITE_NUMBER"


def test_duplicate_json_and_bounded_path_handling(tmp_path, monkeypatch):
    path = tmp_path / "metadata.json"
    path.write_text('{"schema":"one","schema":"two"}')
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_release_data_format(path)
    assert error_code(exc) == "DUPLICATE_KEY"
    path.write_text(json.dumps(make_release()))
    assert pm.validate_release_data_format(path)["schema"] == "friday.product.release-data-format.v1"
    monkeypatch.setattr(pm, "MAX_JSON_BYTES", 32)
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_release_data_format(path)
    assert error_code(exc) == "JSON_TOO_LARGE"


RELEASE_OBJECTS = [
    "issuer", "release", "provenance", "provenance.historical_generation_value",
    "provenance.source_refs.0", "provenance.migration_evidence_refs.0",
    "stores.0", "stores.0.generation_id", "stores.0.format_projection",
    "stores.0.format_projection.catalog_classes.0", "stores.0.migration_declaration",
    "compatibility.0", "compatibility.0.source_generation_id", "compatibility.0.preconditions.0",
    "compatibility.0.migration_declaration", "compatibility.0.evidence_refs.0",
]


@pytest.mark.parametrize("path", RELEASE_OBJECTS)
def test_release_every_nested_closed_object_rejects_additional_key(path):
    release = make_release()
    at(release, path)["extra"] = 1
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_release_data_format(release)
    assert error_code(exc) == "ADDITIONAL_KEY"


@pytest.mark.parametrize("path", RELEASE_OBJECTS)
def test_release_every_nested_closed_object_rejects_missing_key(path):
    release = make_release()
    target = at(release, path); target.pop(next(iter(target)))
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_release_data_format(release)
    assert error_code(exc) == "MISSING_KEY"


BACKUP_OBJECTS = [
    "install_binding", "install_binding.runtime_install_receipt_sha256", "install_binding.release_id",
    "install_binding.generation_bindings.0", "install_binding.generation_bindings.0.release_id",
    "install_binding.generation_bindings.0.generation_id",
    "deployment", "deployment.expected_role_relation_counts", "deployment.expected_role_relation_counts.saved_equal",
    "deployment.safe_project_role_map_sha256", "deployment.variant_id",
    "cohorts.0", "cohorts.0.equivalent_store_count", "cohorts.0.format_projection",
    "cohorts.0.format_projection.sqlite_schema_version", "cohorts.0.format_projection.catalog_classes.0",
    "cohorts.0.format_projection.catalog_classes.0.class_value", "cohorts.0.source_backup_members.0",
    "cohorts.0.source_backup_members.0.raw_digest", "recovery_role_counts",
    "recovery_role_counts.workspace_cache_runtime.0", "recovery_role_counts.workspace_cache_runtime.0.count",
    "recovery_role_counts.effect_receipt_classes.0", "recovery_role_counts.route_ledger_classes.0",
    "recovery_role_counts.delivery_ledger_classes.0", "recovery_role_counts.protected_install_state_class",
    "declared_compatibility", "declared_compatibility.compatibility_attestation_sha256",
    "declared_compatibility.source_release_id", "declared_compatibility.target_release_id",
]


@pytest.mark.parametrize("path", BACKUP_OBJECTS)
def test_backup_every_nested_closed_object_rejects_additional_key(path):
    backup = make_backup(); at(backup, path)["extra"] = 1
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup)
    assert error_code(exc) == "ADDITIONAL_KEY"


@pytest.mark.parametrize("path", BACKUP_OBJECTS)
def test_backup_every_nested_closed_object_rejects_missing_key(path):
    backup = make_backup(); target = at(backup, path); target.pop(next(iter(target)))
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup)
    assert error_code(exc) == "MISSING_KEY"


@pytest.mark.parametrize("mutation", ["additional", "missing"])
def test_partial_count_variant_has_closed_keys(mutation):
    backup = make_backup(); cohort = backup["cohorts"][0]
    cohort["observation_status"] = "PARTIAL"
    cohort["equivalent_store_count"] = {"status": "PARTIAL", "minimum": 0, "maximum": 2}
    target = cohort["equivalent_store_count"]
    if mutation == "additional":
        target["extra"] = 1
    else:
        target.pop("maximum")
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup)
    assert error_code(exc) == ("ADDITIONAL_KEY" if mutation == "additional" else "MISSING_KEY")


DUPLICATE_ARRAYS = [
    "provenance.supersedes", "provenance.source_refs", "provenance.migration_evidence_refs",
    "stores", "stores.0.scope_classes", "stores.0.format_projection.catalog_classes",
    "stores.0.format_projection.durable_sidecar_classes", "compatibility",
    "compatibility.0.preconditions", "compatibility.0.evidence_refs", "unknowns",
]


@pytest.mark.parametrize("path", DUPLICATE_ARRAYS)
def test_every_release_array_rejects_exact_duplicates(path):
    release = make_release(); target = at(release, path)
    target.append(copy.deepcopy(target[0]))
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_release_data_format(release)
    assert error_code(exc) in {"DUPLICATE_ENTRY", "CONFLICT"}


BACKUP_DUPLICATE_ARRAYS = [
    "install_binding.generation_bindings", "cohorts", "cohorts.0.format_projection.catalog_classes",
    "cohorts.0.format_projection.durable_sidecar_classes", "cohorts.0.source_backup_members",
    "recovery_role_counts.workspace_cache_runtime", "recovery_role_counts.effect_receipt_classes",
    "recovery_role_counts.route_ledger_classes", "recovery_role_counts.delivery_ledger_classes",
]


@pytest.mark.parametrize("path", BACKUP_DUPLICATE_ARRAYS)
def test_every_backup_array_rejects_exact_duplicates(path):
    backup = make_backup(); target = at(backup, path)
    target.append(copy.deepcopy(target[0]))
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup)
    assert error_code(exc) == "DUPLICATE_ENTRY"


def test_remaining_string_array_duplicates_rejected():
    backup = make_backup(); backup["recovery_role_counts"]["unknown_effect_classes"] = ["X", "X"]
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup)
    assert error_code(exc) == "DUPLICATE_ENTRY"
    backup = make_backup(); backup["unknowns"] = ["x", "x"]
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup)
    assert error_code(exc) == "DUPLICATE_ENTRY"
    for field in ("required_recovery_roles", "historical_evidence_refs"):
        with pytest.raises(pm.MetadataError):
            pm.canonical_json_bytes({field: ["X", "X"]})


def test_array_canonical_order_and_uniqueness():
    release = make_release()
    second = copy.deepcopy(release["stores"][0]); second["store_kind"] = "ROUTE_LEDGER"
    release["stores"].append(second)
    normalized = pm.validate_release_data_format(release)
    assert normalized["provenance"]["supersedes"] == ["a-draft", "z-draft"]
    assert [row["path"] for row in normalized["provenance"]["source_refs"]] == ["src/a", "src/z"]
    assert [row["store_kind"] for row in normalized["stores"]] == ["ROUTE_LEDGER", "SESSION_STATE"]
    assert normalized["stores"][1]["scope_classes"] == ["GLOBAL", "PROFILE"]
    assert [row["class_name"] for row in normalized["stores"][1]["format_projection"]["catalog_classes"]] == ["a", "z"]
    release["provenance"]["source_refs"].append(release["provenance"]["source_refs"][0])
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_release_data_format(release)
    assert error_code(exc) == "DUPLICATE_ENTRY"


def test_conflicting_source_ref_and_duplicate_cohort_rejected():
    release = make_release()
    release["provenance"]["source_refs"].append({"path": "src/a", "sha256": h("other"), "role": "SOURCE"})
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_release_data_format(release)
    assert error_code(exc) == "CONFLICT"
    backup = make_backup(); backup["cohorts"].append(copy.deepcopy(backup["cohorts"][0]))
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup)
    assert error_code(exc) == "DUPLICATE_ENTRY"


@pytest.mark.parametrize("scopes", [["BOGUS"], ["global"], ["GLOBAL", "BOGUS"], [1], [["GLOBAL"]]])
def test_release_scope_class_enum_rejects_invalid_nested_values(scopes):
    release = make_release(); release["stores"][0]["scope_classes"] = scopes
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_release_data_format(release)
    assert error_code(exc) == "SCHEMA_MISMATCH"


@pytest.mark.parametrize("scopes,expected", [
    (["GLOBAL"], ["GLOBAL"]),
    (["PROFILE", "GLOBAL"], ["GLOBAL", "PROFILE"]),
    (["SHARED", "PROFILE", "GLOBAL"], ["GLOBAL", "PROFILE", "SHARED"]),
])
def test_release_scope_class_enum_valid_sets(scopes, expected):
    release = make_release(); release["stores"][0]["scope_classes"] = scopes
    assert pm.validate_release_data_format(release)["stores"][0]["scope_classes"] == expected


@pytest.mark.parametrize("operation,result,required,migration,valid", [
    ("READ", "COMPATIBLE", False, "NOT_APPLICABLE", True),
    ("READ", "INCOMPATIBLE", False, "NOT_APPLICABLE", True),
    ("RESTORE", "RESTORE_ONLY", False, "NOT_APPLICABLE", True),
    ("MIGRATE", "UNKNOWN", True, "UNKNOWN", True),
    ("MIGRATE", "REQUIRES_MIGRATION", True, "PRESENT", True),
    ("MIGRATE", "REQUIRES_MIGRATION", True, "NOT_APPLICABLE", False),
    ("READ", "COMPATIBLE", True, "PRESENT", False),
])
def test_conditional_migration_grammar(operation, result, required, migration, valid):
    release = make_release(); edge = release["compatibility"][0]
    edge["operation"] = operation; edge["result"] = result; edge["migration_required"] = required
    edge["migration_declaration"] = {"status": migration, "value": h("migration") if migration == "PRESENT" else None}
    if valid:
        assert pm.validate_release_data_format(release)["compatibility"][0]["operation"] == operation
    else:
        with pytest.raises(pm.MetadataError):
            pm.validate_release_data_format(release)


def make_qualified_migration(digest):
    release = make_release(); release["status"] = "QUALIFIED_DECLARATION"
    release["stores"][0]["generation_id"] = {"status": "DECLARED", "value": "synthetic-generation"}
    edge = release["compatibility"][0]
    edge["source_generation_id"] = {"status": "DECLARED", "value": "source-generation"}
    edge["target_generation_id"] = {"status": "DECLARED", "value": "target-generation"}
    edge["operation"] = "MIGRATE"; edge["result"] = "REQUIRES_MIGRATION"
    edge["migration_required"] = True; edge["preconditions"] = []
    edge["migration_declaration"] = {"status": "PRESENT", "value": digest}
    return release


@pytest.mark.parametrize("qualified", [False, True])
def test_migration_all_zero_digest_is_never_present(qualified):
    release = make_qualified_migration("0" * 64) if qualified else make_release()
    if not qualified:
        edge = release["compatibility"][0]
        edge["operation"] = "MIGRATE"; edge["result"] = "REQUIRES_MIGRATION"
        edge["migration_required"] = True; edge["preconditions"] = []
        edge["migration_declaration"] = {"status": "PRESENT", "value": "0" * 64}
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_release_data_format(release)
    assert error_code(exc) == "SCHEMA_MISMATCH"


def test_qualified_migration_valid_nonzero_digest():
    release = make_qualified_migration(h("real-migration-declaration"))
    normalized = pm.validate_release_data_format(release)
    assert normalized["compatibility"][0]["migration_declaration"]["value"] == h("real-migration-declaration")


def test_precondition_migration_flag_is_normative_and_unknown_not_qualified():
    release = make_release(); edge = release["compatibility"][0]
    edge["preconditions"][0]["requires_migration"] = True
    edge["migration_required"] = True
    edge["migration_declaration"] = {"status": "PRESENT", "value": h("migration")}
    assert pm.validate_release_data_format(release)
    edge["migration_required"] = False
    with pytest.raises(pm.MetadataError):
        pm.validate_release_data_format(release)
    release = make_release(); release["status"] = "QUALIFIED_DECLARATION"
    with pytest.raises(pm.MetadataError):
        pm.validate_release_data_format(release)


@pytest.mark.parametrize("presence,digest_status,wal_class", [
    ("PRESENT", "OBSERVED", "POPULATED"),
    ("ABSENT", "NOT_APPLICABLE", "ABSENT"),
    ("UNKNOWN", "UNKNOWN", "UNKNOWN"),
])
def test_member_presence_and_digest_representations(presence, digest_status, wal_class):
    backup = make_backup(); cohort = backup["cohorts"][0]
    member = cohort["source_backup_members"][0]
    member["presence"] = presence
    member["raw_digest"] = {"status": digest_status, "value": h("member") if digest_status == "OBSERVED" else None}
    cohort["format_projection"]["wal_class"] = wal_class
    cohort["format_descriptor_sha256"] = pm.canonical_safe_digest(cohort["format_projection"])
    if presence == "UNKNOWN":
        cohort["observation_status"] = "PARTIAL"
    assert pm.validate_backup_observed_format(backup)


@pytest.mark.parametrize("presence,digest_status", [("PRESENT", "NOT_APPLICABLE"), ("ABSENT", "OBSERVED"), ("UNKNOWN", "OBSERVED")])
def test_member_placeholder_or_mismatch_rejected(presence, digest_status):
    backup = make_backup(); member = backup["cohorts"][0]["source_backup_members"][0]
    member["presence"] = presence
    member["raw_digest"] = {"status": digest_status, "value": h("fake") if digest_status == "OBSERVED" else None}
    with pytest.raises(pm.MetadataError):
        pm.validate_backup_observed_format(backup)


def test_observed_zero_partial_unknown_counts_are_distinct():
    backup = make_backup(); cohort = backup["cohorts"][0]
    cohort["equivalent_store_count"] = count(0)
    assert pm.validate_backup_observed_format(backup)
    cohort["equivalent_store_count"] = {"status": "PARTIAL", "minimum": 0, "maximum": 2}
    cohort["observation_status"] = "PARTIAL"
    assert pm.validate_backup_observed_format(backup)
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup, require_current=True)
    assert error_code(exc) == "INVALID_CURRENT_CUT"
    cohort["equivalent_store_count"] = {"status": "PARTIAL", "minimum": 2, "maximum": 1}
    with pytest.raises(pm.MetadataError):
        pm.validate_backup_observed_format(backup)
    cohort["equivalent_store_count"] = unknown()
    cohort["observation_status"] = "UNKNOWN"
    normalized = pm.validate_backup_observed_format(backup)
    assert normalized["cohorts"][0]["equivalent_store_count"] == unknown()
    cohort["equivalent_store_count"] = {"status": "UNKNOWN", "value": 0}
    with pytest.raises(pm.MetadataError):
        pm.validate_backup_observed_format(backup)


@pytest.mark.parametrize("missing", ["ALL", "MAIN", "WAL", "SHM", "ARCHIVE"])
def test_current_cut_member_roster_rejects_empty_and_missing_roles(missing):
    backup = make_backup(); cohort = backup["cohorts"][0]
    if missing == "ARCHIVE":
        cohort["format_projection"]["durable_sidecar_classes"].append("ARCHIVE")
        cohort["format_descriptor_sha256"] = pm.canonical_safe_digest(cohort["format_projection"])
    elif missing == "ALL":
        cohort["source_backup_members"] = []
    else:
        cohort["source_backup_members"] = [row for row in cohort["source_backup_members"] if row["member_class"] != missing]
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup, require_current=True)
    assert error_code(exc) == "MISSING_MEMBER"


def test_current_cut_valid_present_and_proven_absent_roster():
    backup = make_backup(); cohort = backup["cohorts"][0]
    cohort["format_projection"]["shm_present"] = "ABSENT"
    cohort["format_projection"]["durable_sidecar_classes"].append("ARCHIVE")
    shm = next(row for row in cohort["source_backup_members"] if row["member_class"] == "SHM")
    shm["presence"] = "ABSENT"; shm["raw_digest"] = {"status": "NOT_APPLICABLE", "value": None}
    cohort["source_backup_members"].append({
        "member_class": "ARCHIVE", "presence": "ABSENT",
        "raw_digest": {"status": "NOT_APPLICABLE", "value": None}, "observation_class": "PROVEN_ABSENCE",
    })
    cohort["format_descriptor_sha256"] = pm.canonical_safe_digest(cohort["format_projection"])
    normalized = pm.validate_backup_observed_format(backup, require_current=True)
    members = normalized["cohorts"][0]["source_backup_members"]
    assert {row["member_class"] for row in members} == {"MAIN", "WAL", "SHM", "JOURNAL", "ARCHIVE"}
    assert all(row["presence"] == "ABSENT" for row in members if row["member_class"] != "MAIN")


def test_current_observed_cohort_requires_journal_even_if_undeclared():
    backup = make_backup(); cohort = backup["cohorts"][0]
    assert "JOURNAL" not in cohort["format_projection"]["durable_sidecar_classes"]
    cohort["source_backup_members"] = [row for row in cohort["source_backup_members"] if row["member_class"] != "JOURNAL"]
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup, require_current=True)
    assert error_code(exc) == "MISSING_MEMBER"


def test_current_observed_cohort_proven_absent_journal_valid():
    backup = make_backup()
    normalized = pm.validate_backup_observed_format(backup, require_current=True)
    journal = next(row for row in normalized["cohorts"][0]["source_backup_members"] if row["member_class"] == "JOURNAL")
    assert journal["presence"] == "ABSENT"
    assert journal["raw_digest"] == {"status": "NOT_APPLICABLE", "value": None}


def test_current_observed_cohort_present_journal_valid_without_sql_credit():
    backup = make_backup(); cohort = backup["cohorts"][0]
    journal = next(row for row in cohort["source_backup_members"] if row["member_class"] == "JOURNAL")
    journal["presence"] = "PRESENT"; journal["raw_digest"] = observed(h("present-journal")); journal["observation_class"] = "PRESENT_JOURNAL"
    normalized = pm.validate_backup_observed_format(backup, require_current=True)
    stored = next(row for row in normalized["cohorts"][0]["source_backup_members"] if row["member_class"] == "JOURNAL")
    assert stored["presence"] == "PRESENT" and stored["raw_digest"]["value"] == h("present-journal")
    assert "clean_sql_credit" not in normalized


@pytest.mark.parametrize("presence,digest", [
    ("PRESENT", {"status": "NOT_APPLICABLE", "value": None}),
    ("ABSENT", {"status": "OBSERVED", "value": h("wrong-journal")}),
])
def test_current_observed_cohort_wrong_journal_state_rejected(presence, digest):
    backup = make_backup(); cohort = backup["cohorts"][0]
    journal = next(row for row in cohort["source_backup_members"] if row["member_class"] == "JOURNAL")
    journal["presence"] = presence; journal["raw_digest"] = digest
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup, require_current=True)
    assert error_code(exc) == "SCHEMA_MISMATCH"


def test_current_cut_duplicate_journal_rejected():
    backup = make_backup(); cohort = backup["cohorts"][0]
    duplicate = copy.deepcopy(next(row for row in cohort["source_backup_members"] if row["member_class"] == "JOURNAL"))
    duplicate["observation_class"] = "SECOND"
    cohort["source_backup_members"].append(duplicate)
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup, require_current=True)
    assert error_code(exc) == "DUPLICATE_MEMBER"


def test_current_cut_duplicate_required_role_and_unexpected_member_rejected():
    backup = make_backup(); cohort = backup["cohorts"][0]
    duplicate = copy.deepcopy(next(row for row in cohort["source_backup_members"] if row["member_class"] == "MAIN"))
    duplicate["raw_digest"] = observed(h("another-main")); duplicate["observation_class"] = "SECOND"
    cohort["source_backup_members"].append(duplicate)
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup, require_current=True)
    assert error_code(exc) == "DUPLICATE_MEMBER"
    backup = make_backup(); cohort = backup["cohorts"][0]
    cohort["source_backup_members"].append({"member_class": "UNDECLARED", "presence": "PRESENT", "raw_digest": observed(h("extra")), "observation_class": "READ"})
    assert pm.validate_backup_observed_format(backup)
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup, require_current=True)
    assert error_code(exc) == "INVALID_CURRENT_CUT"


@pytest.mark.parametrize("removed", [("GLOBAL", "ROUTE_LEDGER"), ("GLOBAL", "DELIVERY_LEDGER"), ("PROFILE", "SESSION_STATE")])
def test_full_cohort_roster_required(removed):
    backup = make_backup()
    backup["cohorts"] = [row for row in backup["cohorts"] if (row["scope_class"], row["store_kind"]) != removed]
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup)
    assert error_code(exc) == "MISSING_COHORT"


def test_populated_wal_is_preserved_without_extra_credit_and_digest_is_checked():
    backup = make_backup(); cohort = backup["cohorts"][0]
    cohort["format_projection"]["wal_class"] = "POPULATED"
    wal = next(row for row in cohort["source_backup_members"] if row["member_class"] == "WAL")
    wal["presence"] = "PRESENT"; wal["raw_digest"] = observed(h("populated-wal")); wal["observation_class"] = "READ"
    cohort["format_descriptor_sha256"] = pm.canonical_safe_digest(cohort["format_projection"])
    normalized = pm.validate_backup_observed_format(backup, require_current=True)
    assert normalized["cohorts"][0]["format_projection"]["wal_class"] == "POPULATED"
    cohort["format_descriptor_sha256"] = "0" * 64
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup)
    assert error_code(exc) == "DIGEST_MISMATCH"


@pytest.mark.parametrize("path,value", [
    ("cut_status", "PARTIAL"), ("writer_exclusion", "NOT_PROVEN"),
])
def test_cut_failures_do_not_become_current(path, value):
    backup = make_backup(); backup[path] = value
    assert pm.validate_backup_observed_format(backup)
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup, require_current=True)
    assert error_code(exc) == "INVALID_CURRENT_CUT"


def test_binding_mismatch_and_unknown_remain_fail_closed():
    backup = make_backup(); backup["install_binding"]["binding_status"] = "MISMATCH"
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup, require_current=True)
    assert error_code(exc) == "MISMATCH"
    backup = make_backup(); backup["unknowns"] = ["cohorts.unknown"]
    with pytest.raises(pm.MetadataError) as exc:
        pm.validate_backup_observed_format(backup, require_current=True)
    assert error_code(exc) == "INVALID_CURRENT_CUT"


def acceptance_facts():
    return {
        "status": "QUALIFIED_DECLARATION", "issuer_identity": "author",
        "declaration_origin": "RELEASE_SOURCE_DECLARATION", "historical_generation_discovered": False,
        "historical_generation_status": "UNKNOWN", "producer_present": True, "producer_validated": True,
        "producer_result": "PASS", "producer_identity": "producer", "reviewer_present": True,
        "reviewer_validated": True, "reviewer_result": "PASS", "reviewer_identity": "reviewer",
        "reviewer_role": "INDEPENDENT_NON_AUTHOR", "reviewer_participated": False,
        "release_id_match": True, "source_commit_match": True, "declaration_digest_match": True,
        "provenance_digest_match": True, "payload_digest_match": True, "source_receipt_match": True,
        "manifest_match": True, "stale": False, "identity_refs_resolved": True, "identity_refs_unambiguous": True,
    }


def test_valid_acceptance_and_legacy_new_qualified():
    assert pm.evaluate_qualified_acceptance(acceptance_facts()) == {"decision": "ACCEPT", "reasons": []}
    legacy = acceptance_facts(); legacy.update(status="LEGACY_NEWLY_QUALIFIED_DECLARATION", declaration_origin="NEW_SOURCE_QUALIFIED_DECLARATION")
    assert pm.evaluate_qualified_acceptance(legacy)["decision"] == "ACCEPT"


@pytest.mark.parametrize("field,value", [
    ("status", "WITHDRAWN"), ("status", "DRAFT_UNATTESTED"),
    ("producer_result", "HOLD"), ("reviewer_result", "HOLD"),
    ("producer_present", False), ("reviewer_present", False),
    ("producer_validated", False), ("reviewer_validated", False),
    ("release_id_match", False), ("source_commit_match", False),
    ("declaration_digest_match", False), ("provenance_digest_match", False),
    ("payload_digest_match", False), ("source_receipt_match", False), ("manifest_match", False),
    ("stale", True), ("identity_refs_resolved", False), ("identity_refs_unambiguous", False),
    ("reviewer_role", "AUTHOR"), ("reviewer_participated", True), ("reviewer_identity", "author"),
    ("reviewer_identity", "producer"),
])
def test_acceptance_rejects_hold_missing_wrong_hash_and_nonindependence(field, value):
    facts = acceptance_facts(); facts[field] = value
    assert pm.evaluate_qualified_acceptance(facts)["decision"] == "DECLARATION_REJECTED"


def test_legacy_acceptance_rejects_historical_fabrication_and_missing_facts():
    facts = acceptance_facts(); facts.update(status="LEGACY_NEWLY_QUALIFIED_DECLARATION", declaration_origin="DISCOVERED_HISTORICAL")
    assert pm.evaluate_qualified_acceptance(facts)["decision"] == "DECLARATION_REJECTED"
    facts = acceptance_facts(); facts.update(status="LEGACY_NEWLY_QUALIFIED_DECLARATION", declaration_origin="NEW_SOURCE_QUALIFIED_DECLARATION", historical_generation_discovered=True, historical_generation_status="KNOWN")
    assert pm.evaluate_qualified_acceptance(facts)["decision"] == "DECLARATION_REJECTED"
    facts = acceptance_facts(); facts.pop("manifest_match")
    assert pm.evaluate_qualified_acceptance(facts)["decision"] == "DECLARATION_REJECTED"


def test_draft_legacy_shape_and_import_safe_module():
    release = make_release()
    normalized = pm.validate_release_data_format(release)
    assert normalized["status"] == "DRAFT_UNATTESTED"
    assert normalized["stores"][0]["generation_id"] == unknown()
    assert normalized["provenance"]["historical_generation_value"] == unknown()
    assert not hasattr(pm, "main")

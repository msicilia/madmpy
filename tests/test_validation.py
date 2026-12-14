"""
The official RDA example corpus, against every supported schema version.

Three sets live under `data/rda_dmps/`, and the differences between them are themselves a
test: `1.1/` holds the examples as published for schema 1.0/1.1, with identifiers written
as resolver URLs — upstream overwrote these, so it is the only surviving copy — `1.2/`
holds them rewritten with bare identifiers, `ex9` also carrying the 1.2-only
`project_id`, and `1.3/` holds the current ones, which differ from `1.2/` only in the
`$schema` they declare and in `ex1` naming its funder by ROR. `data/madmpy_dmps/` holds
two plans of our own.

No file may fail against a version unless it is listed below, as a deviation or as
written in a shape an older version closes; anything else is a regression. Schema 1.3
only loosens 1.2 — it dropped `host.url` from `required`, and its other two rule changes
are looser too — so nothing valid against 1.2 may fail against 1.3.

Models are built directly rather than through `validate_DMP` because a `ValidationError`
names the field that failed and a bare `False` does not. `validate_DMP`'s own contract is
checked further down.
"""

import json
import warnings
from pathlib import Path

import pytest
from pydantic import ValidationError

import madmpy

DATA = Path(__file__).parent.parent / "data"
RDA = DATA / "rda_dmps"
VERSIONS = ["1.0", "1.1", "1.2", "1.3"]
EXAMPLES = [(corpus, path)
            for corpus in ("1.1", "1.2", "1.3")
            for path in sorted((RDA / corpus).glob("*.json"))]

# Files that legitimately fail, whatever the version.
KNOWN_DEVIATIONS = {
    ("1.2", "ex10-fairsharing.json"):
        "upstream bug: host.url holds a bare DOI where the schema types a URL",
    ("1.1", "ex9-dmp-long.json"):
        "upstream bug: funder_id carries an empty identifier, in a field the schema "
        "makes mandatory. Against v1.2 and later it also fails on project_id, which this "
        "pre-1.2 file writes as a bare string where schema 1.2 defines an array of objects",
    ("1.2", "ex9-dmp-long.json"):
        "upstream bug: funder_id carries an empty identifier, in a field the schema "
        "makes mandatory",
    ("1.3", "ex10-fairsharing.json"):
        "upstream bug, unchanged in 1.3: host.url holds a bare DOI where the schema types "
        "a URL",
    ("1.3", "ex9-dmp-long.json"):
        "upstream bug, unchanged in 1.3: funder_id carries an empty identifier, in a field "
        "the schema makes mandatory",
}

# Files that are valid, but written in a shape the older versions close: (corpus, file)
# -> (the versions that must refuse it, the one field they refuse it for).
CLOSED_TO_OLDER_VERSIONS = {
    # 1.0 and 1.1 close the funder identifier type to fundref, url and other; 1.2 made it
    # free text, and the 1.3 examples moved ex1's funder to the ROR the schema recommends.
    ("1.3", "ex1-header-fundedProject.json"):
        ({"1.0", "1.1"}, ("project", "funding", "funder_id", "type")),
}


def fields_of(location):
    """A pydantic error location without its list indices: ("dataset", 0, "title") -> ("dataset", "title")."""
    return tuple(part for part in location if not isinstance(part, int))


def test_the_three_corpora_are_complete():
    """
    Paths come from __file__ and the count is asserted, because an empty glob would make
    pytest skip the matrix below rather than fail it.
    """
    assert len(EXAMPLES) == 30, f"found {len(EXAMPLES)} examples under {DATA}"


@pytest.mark.parametrize("version", VERSIONS)
@pytest.mark.parametrize("corpus,path", EXAMPLES,
                         ids=[f"{c}-{p.stem.split('-')[0]}" for c, p in EXAMPLES])
def test_official_examples_validate(corpus, path, version):
    deviation = KNOWN_DEVIATIONS.get((corpus, path.name))
    refused_by, field = CLOSED_TO_OLDER_VERSIONS.get((corpus, path.name), ((), None))
    madmpy.set_version(version)

    if version in refused_by:
        with pytest.raises(ValidationError) as caught:
            madmpy.load().DMP(**json.loads(path.read_text())["dmp"])
        assert {fields_of(error["loc"]) for error in caught.value.errors()} == {field}
        return

    try:
        madmpy.load().DMP(**json.loads(path.read_text())["dmp"])
    except Exception:
        if deviation:
            pytest.xfail(deviation)
        raise
    assert not deviation, (
        f"{corpus}/{path.name} validates against v{version} now — "
        f"remove it from KNOWN_DEVIATIONS"
    )


# A plan of our own, because the official corpus barely touches what 1.2 added: of the
# eleven fields the version introduced, its ten files use one, `project_id` in ex9. This
# one uses all eleven, and was checked against the published schema with a JSON Schema
# validator before being committed.
MADMPY_1_2 = DATA / "madmpy_dmps" / "all-1_2-fields.json"

# And one for 1.3, because none of the ten official 1.3 examples uses what the version
# changed. A JSON Schema validator found it valid against 1.3, and invalid against 1.2 on
# the three rules 1.3 loosened and nothing else.
MADMPY_1_3 = DATA / "madmpy_dmps" / "all-1_3-fields.json"


def assert_every_field_1_2_added(plan):
    """The eleven fields 1.2 introduced, and the two shapes it let identifiers take."""
    dataset = plan.dataset[0]

    assert plan.alternate_identifier and plan.related_identifier
    assert dataset.alternate_identifier and dataset.related_identifier
    assert dataset.creator[0].affiliation
    assert dataset.is_reused is True
    assert dataset.rights
    assert dataset.distribution[0].issued
    assert dataset.distribution[0].host.host_id
    assert dataset.technical_resource[0].technical_resource_id
    assert plan.project[0].project_id
    assert plan.contact.affiliation
    # The two fields the schema lets hold either one object or several.
    assert isinstance(plan.contact.contact_id, list)
    assert isinstance(dataset.metadata[0].metadata_standard_id, list)


def test_the_1_2_fixture_exercises_every_field_the_version_added():
    """
    Guards the fixture itself. If a field is dropped from it the tests below keep
    passing while covering less, which is the one failure a fixture cannot report.
    """
    madmpy.set_version("1.2")
    assert_every_field_1_2_added(
        madmpy.load().DMP(**json.loads(MADMPY_1_2.read_text())["dmp"]))


def test_the_1_3_fixture_exercises_what_the_version_changed():
    """The same guard, for the three rules 1.3 relaxed and the values it began to suggest."""
    madmpy.set_version("1.3")
    module = madmpy.load()
    plan = module.DMP(**json.loads(MADMPY_1_3.read_text())["dmp"])
    distributions = plan.dataset[0].distribution
    hosts = [distribution.host for distribution in distributions]
    suggested = {member.value for member in module.PidSystem}

    assert_every_field_1_2_added(plan)
    assert module.DataAccess.RESTRICTED in {d.data_access for d in distributions}
    assert any(host.url is None for host in hosts)
    assert any(set(host.pid_system or []) - suggested for host in hosts)
    assert plan.project[0].funding[0].funder_id.type == "ror"
    assert "re3data" in {i.type for host in hosts for i in host.host_id or []}


@pytest.mark.parametrize("version", ["1.0", "1.1"])
def test_the_1_2_fixture_is_rejected_by_the_older_versions(version):
    """It is written in shapes 1.2 introduced, so accepting it would mean those are too lax."""
    madmpy.set_version(version)
    with pytest.raises(Exception):
        madmpy.load().DMP(**json.loads(MADMPY_1_2.read_text())["dmp"])


@pytest.mark.parametrize("version", ["1.0", "1.1", "1.2"])
def test_the_1_3_fixture_is_rejected_by_the_older_versions(version):
    """
    Against 1.2 it has to fail on the three rules 1.3 relaxed and on nothing else, which
    is also what a JSON Schema validator reports. 1.0 and 1.1 refuse its 1.2 shapes too.
    """
    madmpy.set_version(version)
    with pytest.raises(ValidationError) as caught:
        madmpy.load().DMP(**json.loads(MADMPY_1_3.read_text())["dmp"])
    if version == "1.2":
        assert {fields_of(error["loc"])[-1] for error in caught.value.errors()} == {
            "data_access", "pid_system", "url"}


# Schema 1.2 and every version after it. Rules 1.2 introduced and 1.3 left alone are run
# against both, so a v1_3 copied from v1_2 cannot drift from it unnoticed.
SINCE_1_2 = ["1.2", "1.3"]


def dataset_1_2(**extra):
    """A minimal dataset, for the fields 1.2 introduced."""
    return madmpy.load().Dataset(
        dataset_id={"identifier": "11353/10.923628", "type": "handle"},
        personal_data="no",
        sensitive_data="no",
        title="Dataset",
        **extra,
    )


@pytest.mark.parametrize("version", SINCE_1_2)
@pytest.mark.parametrize("given,expected", [
    (True, True),
    (False, False),
    ("yes", True),   # pydantic's lax mode, kept on purpose
    ("no", False),
])
def test_is_reused_is_a_boolean(version, given, expected):
    """
    `is_reused` is the one field 1.2 typed as a boolean while its five neighbours kept
    yes/no/unknown. The coercion is deliberate: a plan written out of that habit still
    exports as the true/false the schema asks for, instead of being rejected.
    """
    madmpy.set_version(version)
    assert dataset_1_2(is_reused=given).is_reused is expected


@pytest.mark.parametrize("version", SINCE_1_2)
def test_is_reused_has_no_third_state(version):
    """1.2 dropped `unknown` for this field, and nothing can be coerced from it."""
    madmpy.set_version(version)
    with pytest.raises(Exception):
        dataset_1_2(is_reused="unknown")


@pytest.mark.parametrize("version", SINCE_1_2)
def test_is_reused_may_be_omitted(version):
    """It is not required, and absent must stay absent rather than become False."""
    madmpy.set_version(version)
    assert dataset_1_2().is_reused is None
    assert "is_reused" not in dataset_1_2().model_dump(exclude_none=True)


@pytest.mark.parametrize("version", SINCE_1_2)
def test_is_reused_false_survives_the_export(version):
    """
    `export_DMP_json` drops unset fields, and False is a value, not an absence: losing it
    would turn "produced here" into "nobody said". `exclude_none` keeps it; filtering the
    dump on truthiness would not, and that is the refactor this guards against.
    """
    madmpy.set_version(version)
    assert dataset_1_2(is_reused=False).model_dump(mode="json",
                                                   exclude_none=True)["is_reused"] is False


# The 1.2 plan is valid under 1.3 too: 1.3 only loosens, so no plan valid against 1.2 may
# stop validating. It still says `shared`, the value 1.3 deprecates without removing.
@pytest.mark.parametrize("version,fixture", [("1.2", MADMPY_1_2), ("1.3", MADMPY_1_2),
                                             ("1.3", MADMPY_1_3)],
                         ids=["1.2-plan-as-1.2", "1.2-plan-as-1.3", "1.3-plan-as-1.3"])
def test_the_fixtures_validate_and_re_validate_once_exported(version, fixture):
    madmpy.set_version(version)
    module = madmpy.load()
    assert madmpy.validate_DMP(fixture) is True
    plan = module.DMP(**json.loads(fixture.read_text())["dmp"])
    module.DMP(**madmpy.export_DMP_json(plan)["dmp"])


# What 1.3 changed. Each of its three rule changes loosens one of 1.2's — a value added to
# a closed set, a required field made optional, a closed set opened — so every test below
# checks both sides: 1.3 accepts, and the versions before it still refuse.
ONLY_1_3 = [("1.0", False), ("1.1", False), ("1.2", False), ("1.3", True)]


@pytest.mark.parametrize("version,accepted", ONLY_1_3)
def test_restricted_is_an_access_mode_from_1_3_on(version, accepted):
    """RDA PR #150 found `shared` the wrong word for it."""
    madmpy.set_version(version)
    distribution = lambda: madmpy.load().Distribution(title="Collection of recordings",
                                                      data_access="restricted")
    if accepted:
        assert distribution().data_access == "restricted"
    else:
        with pytest.raises(ValidationError):
            distribution()


@pytest.mark.parametrize("version", VERSIONS)
def test_shared_stays_valid_and_draws_no_warning(version):
    """
    Schema 1.3 deprecates `shared` but still lists it, so a plan using it is valid. No
    warning either, on purpose: pointing the author to `restricted` is advice, not
    validation, and belongs to a future `check_recommendations()`, with the identifier
    types nobody suggested. Pinned so that adding one stays a decision.
    """
    madmpy.set_version(version)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        distribution = madmpy.load().Distribution(title="Collection of recordings",
                                                  data_access="shared")
    assert distribution.data_access == "shared"


@pytest.mark.parametrize("version,url_optional", ONLY_1_3)
def test_only_schema_1_3_lets_a_host_go_without_a_url(version, url_optional):
    """RDA issue #152: a host may be an external drive or a NAS, which has no address."""
    madmpy.set_version(version)
    host = lambda: madmpy.load().Host(title="External hard drive")
    if url_optional:
        assert host().url is None
    else:
        with pytest.raises(ValidationError):
            host()


def test_an_optional_host_url_is_still_checked_when_given():
    """Optional is not unchecked: 1.3 keeps `format: url` on the field, as 1.2 had it."""
    madmpy.set_version("1.3")
    with pytest.raises(ValidationError):
        madmpy.load().Host(title="GBIF", url="10.25504/FAIRsharing.zv11j3")  # data/rda_dmps/1.3/ex10


@pytest.mark.parametrize("version,accepted", ONLY_1_3)
def test_only_schema_1_3_takes_a_pid_system_it_does_not_suggest(version, accepted):
    """
    RDA issue #146 turned the list into suggestions, as the identifier types already
    were. Software Heritage identifiers are a PID system the list does not name.
    """
    madmpy.set_version(version)
    host = lambda: madmpy.load().Host(title="Super Repository",
                                      url="https://super-repository.org",
                                      pid_system=["doi", "swhid"])
    if accepted:
        assert host().pid_system == ["doi", "swhid"]
    else:
        with pytest.raises(ValidationError):
            host()


@pytest.mark.parametrize("version,stored_as", [("1.2", "PidSystem"), ("1.3", "str")])
def test_a_suggested_pid_system_comes_back_as_what_the_field_holds(version, stored_as):
    """
    The JSON is the same either way, but in Python a PID system comes back as a PidSystem
    member under 1.2 and as a plain string under 1.3, where the field holds free text. So
    `.value` on it works in one and fails in the other: the one change a caller that does
    not pin a version can see. Pinned so that it does not change again unnoticed.
    """
    madmpy.set_version(version)
    module = madmpy.load()
    host = module.Host(title="Super Repository", url="https://super-repository.org",
                       pid_system=[module.PidSystem.DOI])
    assert type(host.pid_system[0]).__name__ == stored_as
    assert host.pid_system == ["doi"]
    assert host.model_dump(mode="json")["pid_system"] == ["doi"]


# validate_DMP behaves the same whatever the standard version, so its contract is
# checked against one. Pinned rather than left to chance because the selected version
# is module-level state shared with the other test files.
CONTRACT_VERSION = "1.1"


def test_validate_dmp_reports_a_valid_plan():
    madmpy.set_version(CONTRACT_VERSION)
    assert madmpy.validate_DMP(RDA / "1.1" / "ex8-dmp-minimal-content.json") is True


@pytest.mark.parametrize("version", VERSIONS)
@pytest.mark.parametrize("missing", [
    "contact", "created", "dataset", "dmp_id",
    "ethical_issues_exist", "language", "modified", "title",
])
def test_a_plan_missing_a_required_field_is_rejected(version, missing):
    """
    The eight fields the schema lists under `dmp.required`. A default on any of them would
    let a plan leave it out, validate, and export without a field the standard requires.
    """
    madmpy.set_version(version)
    plan = json.loads((RDA / "1.1" / "ex8-dmp-minimal-content.json").read_text())["dmp"]
    del plan[missing]
    with pytest.raises(Exception):
        madmpy.load().DMP(**plan)


@pytest.mark.parametrize("version", VERSIONS)
def test_a_contributor_may_not_repeat_a_role(version):
    """`contributor.role` carries `uniqueItems: true` in every version of the schema."""
    madmpy.set_version(version)
    module = madmpy.load()
    contributor = lambda role: module.Contributor(
        name="John Smith",
        role=role,
        contributor_id={"identifier": "https://example.org/person/john-smith",
                        "type": "other"},
    )
    contributor(["DataManager", "Researcher"])
    with pytest.raises(Exception):
        contributor(["DataManager", "DataManager"])


@pytest.mark.parametrize("version", VERSIONS)
def test_a_distribution_must_declare_its_access_mode(version):
    """`data_access` is required by every version of the schema."""
    madmpy.set_version(version)
    with pytest.raises(Exception):
        madmpy.load().Distribution(title="Collection of recordings")


@pytest.mark.parametrize("version,empty_is_valid",
                         [("1.0", False), ("1.1", True), ("1.2", True), ("1.3", True)])
def test_only_schema_1_0_demands_at_least_one_dataset(version, empty_is_valid):
    """`dmp.dataset` carries minItems 1 in schema 1.0 and nowhere else."""
    madmpy.set_version(version)
    plan = json.loads((RDA / "1.1" / "ex8-dmp-minimal-content.json").read_text())["dmp"]
    plan["dataset"] = []
    if empty_is_valid:
        madmpy.load().DMP(**plan)
    else:
        with pytest.raises(Exception):
            madmpy.load().DMP(**plan)


@pytest.mark.parametrize("version", VERSIONS)
@pytest.mark.parametrize("mbox,valid", [
    ("cc@example.com", True),                       # schema 1.1, contact.mbox examples
    ("john.smith@tuwien.ac.at", True),              # data/rda_dmps/1.1/ex9
    ("name.surname@sub.uni-heidelberg.de", True),   # subdomain
    ("", False),
    ("pepe", False),
    ("not an address at all", False),
    ("@@@", False),
    ("a@b", False),                                 # no dot in the domain
])
def test_contact_mbox_must_look_like_an_address(version, mbox, valid):
    """The schema types mbox as `format: email`."""
    madmpy.set_version(version)
    module = madmpy.load()
    contact = lambda: module.Contact(
        name="Charlie Chaplin",
        contact_id={"identifier": "0000-0002-1825-0097", "type": "orcid"},
        mbox=mbox,
    )
    if valid:
        contact()
    else:
        with pytest.raises(Exception):
            contact()


@pytest.mark.parametrize("version,extra_keys_allowed",
                         [("1.0", True), ("1.1", False), ("1.2", True), ("1.3", True)])
def test_only_schema_1_1_closes_the_top_level(version, extra_keys_allowed, tmp_path):
    """
    `additionalProperties: false` appears once across all the schemas, at the top level of
    1.1. Keys inside the plan stay legal everywhere.
    """
    madmpy.set_version(version)
    plan = json.loads((RDA / "1.1" / "ex8-dmp-minimal-content.json").read_text())
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan | {"junk": 1}))

    assert madmpy.validate_DMP(path) is extra_keys_allowed

    # The same file without the extra key validates whatever the version.
    path.write_text(json.dumps(plan))
    assert madmpy.validate_DMP(path) is True


@pytest.mark.parametrize("corpus", ["1.2", "1.3"])
@pytest.mark.parametrize("version,accepted",
                         [("1.0", True), ("1.1", False), ("1.2", True), ("1.3", True)])
def test_a_1_2_era_file_is_refused_by_1_1_for_its_schema_key(corpus, version, accepted):
    """
    The rule above on real files: all ten of `data/rda_dmps/1.2/` and of `1.3/` carry a
    top-level `"$schema"`, so the same file is valid read as 1.2 or 1.3 and invalid read
    as 1.1. Pinned because that failure looks like a madmpy quirk and a JSON Schema
    validator does the same.
    """
    madmpy.set_version(version)
    assert madmpy.validate_DMP(RDA / corpus / "ex8-dmp-minimal-content.json") is accepted


@pytest.mark.parametrize("contents,reason", [
    (None, "the file does not exist"),
    ("{ not json", "malformed JSON"),
    ('{"foo": 1}', "no top-level dmp key"),
    ('{"dmp": []}', "dmp is not an object"),
    ('{"dmp": {"title": "incomplete"}}', "the plan breaks the schema"),
])
def test_validate_dmp_returns_false_instead_of_raising(tmp_path, contents, reason):
    """`validate_DMP` never raises: every one of these failures returns False."""
    madmpy.set_version(CONTRACT_VERSION)
    path = tmp_path / "plan.json"
    if contents is not None:
        path.write_text(contents)
    assert madmpy.validate_DMP(path) is False, reason

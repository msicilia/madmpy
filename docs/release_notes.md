
## Release Notes

### 0.3.0

* **Support for version 1.3 of the RDA-DMP Common Standard, now the default.** `1.2`,
  `1.1` and `1.0` remain available through `set_version()`.
* Schema 1.3 only relaxes rules of 1.2, so every plan valid against 1.2 is valid
  against 1.3. Its three rule changes:
    * `distribution.data_access` admits `restricted`. `shared` is still accepted, without
      a warning: the standard deprecates it in favour of `restricted` and will remove it
      in its next major version.
    * `host.url` is optional, for hosts that are not online, such as an external hard
      drive. A `url` that is given must still be a URL.
    * `host.pid_system` takes any string. `PidSystem` keeps the former list as suggested
      values and its members are still accepted, but under 1.3 they are stored as plain
      strings, so `.value` on an item of `pid_system` no longer works. The exported JSON
      is the same.
* New suggested values, as in the standard: `ror`, now its recommended funder
  identifier, in `funding_id_type`, and a `host_id_type` enum with `re3data`, `doi` and
  `url`. Like the other identifier enums, they suggest rather than restrict.
* The 1.3 API reference carries the descriptions the standard rewrote: `host_id` against
  `url`, `backup_type`, `storage_type`, and linking reused data through
  `related_identifier`.

### 0.2.0

* **Support for version 1.2 of the RDA-DMP Common Standard, now the default.** `1.1` and
  `1.0` remain available through `set_version()`.
* New objects in `v1_2`: affiliations, creators, alternate and related identifiers, and
  identifiers for hosts, projects and technical resources.
* In schema 1.2 every identifier `type` is free text with suggested values, except
  `MetadataIdentifier.type`, which still admits only `url` or `other`. The enums are kept
  as a convenience but no longer restrict what a plan may say.
* `Contact.contact_id`, `Contributor.contributor_id`, `Creator.creator_id` and
  `Metadata.metadata_standard_id` accept either one identifier or a list of them.
* `validate_DMP()` returns `True` or `False` instead of returning nothing, and no longer
  raises on a missing file, unreadable file, malformed JSON or a missing `dmp` key.
* `export_DMP_json()` returns a dictionary and omits unset fields rather than writing
  them as `null`.
* Identifiers are validated in every field that carries one, against patterns pinned to
  their specifications. `mbox` is validated as an email address.
* ROR identifiers are checked in `v1_2`, check digits included.
* `ethical_issues_exist` and `distribution.data_access` are now required. Five date
  fields moved from `datetime` to `date`.
* `contributor.role` no longer accepts the same role twice.
* Under version `1.1`, a file carrying a key next to the top-level `dmp` is refused.
  This makes the RDA's own 1.2-era examples invalid when read as `1.1`, since they
  declare a `$schema` key. Keys *inside* `dmp` stay valid in every version.
* The examples now build `created` and `modified` with a timezone, so the plan they
  produce carries a valid RFC 3339 `date-time`.
* Fields the standard does not define survive a load and export round trip instead of
  being silently dropped.
* The `DMP_VERSION` environment variable no longer changes the selected version.

### 0.1.0

* Initial release
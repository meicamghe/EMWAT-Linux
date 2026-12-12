# EMWAT Linux — offline package and Almas diagnostic re-audit (2026-12-12)

## Scope

This checkpoint records a fresh inspection of the Ubuntu 26.04 offline artifact, the packaged runtime, and the previously supplied Linux open-diagnostic JSON. It is an evidence report only: no production field-write behavior, image insertion behavior, scanner protocol, or security policy is changed here.

## Offline artifact verification

GitHub Actions run: https://github.com/meicamghe/EMWAT-Linux/actions/runs/48984299748

Artifact:
- Name: `emwat-linux-offline-ubuntu-26.04-amd64`
- Artifact ID: `16621091333`
- ZIP size: 145,669,341 bytes
- ZIP SHA-256: `43808effb639f708afd0e2f23303a48ee2ca8ed5e7f4c492946e057a9afa15e9`
- Inner TAR.GZ SHA-256 (independently computed): `9995c33cff98cdbb07bfc4ae7ceb98f84a4a3e93b27ed19320dbb8aadefde5dc`

The ZIP contains one TAR.GZ. The TAR.GZ contains 239 entries. All 236 entries listed in `SHA256SUMS` were independently checked; there were no missing files or checksum mismatches.

Package inspection confirmed:
- 229 Debian package files are present.
- No `libreoffice*.deb` packages are bundled.
- Three `python3-uno` builds are included for the supported Ubuntu 26.04 LibreOffice core versions.
- No TTF/OTF font files are bundled.
- The installer checks the installed LibreOffice core ABI and selects a matching UNO binding; it refuses to replace or downgrade LibreOffice.
- Optional TTF/OTF files are installed from the sibling `fonts/` directory, preserving subdirectories. If the directory or font files are absent, installation continues.
- The package contains the parent-origin allowlist and the `init_origin_not_allowed` rejection path. The security check is retained; no wildcard origin behavior was introduced.
- The listener defaults to loopback `127.0.0.1:1984`; the service is installed for the invoking desktop user, not as a root-owned bridge.

These checks verify the archive contents and selected static package properties. They do not prove a successful install on the user's machine or a live Almas session.

## Re-analysis of the supplied 2026-12-10 JSON

Source: `open-20261210T114934-f10c07954644.json` (88,043 bytes; schema `emwat-linux-open-diagnostic-v1`).

### Registration date and number

- The WordConfig catalog contains `LetterRegistrationNo` at field index 2 and `LetterRegistrationDate` at field index 3.
- Both names also appear in Writer's `DocInfo.Custom` field-name inventory and as `custom_property_text_field` structures.
- The same Writer inventory separately contains `letterId`. It must remain distinct from `LetterRegistrationNo`; it is not a substitute for the registration number.
- The older diagnostic marks WordConfig field indices 2 and 3 as ambiguous in the template-mapping report and does not prove a unique writable Writer target. It also reports that property-order equivalence is not verified.
- The JSON intentionally omits property values and document text. Therefore it cannot establish the expected date/number contents or validate the displayed date order.

Conclusion: the JSON confirms the relevant field and custom-property names exist, but it does not authorize a runtime write. The new `native_result_text_candidates` diagnostic in the current package must be used to determine whether each native `Field.Result.Text` fallback has exactly one Writer text-field candidate. Unknown, missing, or ambiguous targets must remain untouched.

### Signature and image path

- The field catalog contains 24 image fields, including the sender and signer signature pairs, QR-code and barcode fields.
- The document inventory reports a Writer frame named `Frame1` and graphic object `Image1`.
- However, this JSON explicitly reports `asset_inventory_available=false` with `word_asset_inventory_unavailable`.
- The image-mapping report has no candidates and marks all 24 image-field indices unmatched. Consequently, the existence of `Image1` does not prove that it is the requested signature, nor does it establish its source field, anchor, size, or position.
- `SignsStart†SignsEnd` is catalogued as a separate external signature parameter. It must not be conflated with `letterImages` or with the independent `signData` caption-rendering path.

Conclusion: this sample cannot validate signature insertion or image preservation. The current diagnostic build adds value-free signature-pair metadata and separate `letterImages`/external-parameter metadata; a fresh report from that build is needed.

## Runtime and release gates

The current native trace establishes a Word `Field.Result.Text` fallback branch. The Linux adapter still intentionally does not write that branch until the new report identifies one unique Writer target and confirms that the target exposes a writable `Content` property. No guessed field index, global date reversal, or positional mapping is permitted.

The native `signData` caption route and the separate `letterImages` input remain independent paths. The current work has narrowed the native image pipeline to caption layout/rasterization, JPEG output with DPI metadata, and later insertion; exact segment-to-signature-pair and Writer-anchor mapping remain unproven.

Scanner analysis has identified separate native acquisition and Almas result-image/paging paths, including native result formats `.tif`, `.jpg`, and `.bmp`. The Linux scanner adapter must follow the Almas request/response contract, not Windows object layouts or guessed filename rules. No physical scanner or printer has been accepted yet.

## CI state and integration boundary

On PR head `c3388c2d75b0d93e163650998146a859dee47807`, the five core workflows completed successfully:
- Python bridge transport
- LibreOffice UNO integration
- GTK desktop smoke test
- Linux Debian package
- Ubuntu 26.04 offline installer

The CI result and archive verification do not replace:
1. installation and service startup on a clean Ubuntu 26.04 desktop;
2. a fresh open-diagnostic JSON from the current package using the affected Almas template;
3. confirmation of unique, writable date/number Writer targets;
4. confirmation of signature image source, anchor, dimensions, and successful insertion;
5. Almas save-back/reopen persistence;
6. physical printer and scanner acceptance.

PR #12 remains Draft/open and stacked on its parent branch. This checkpoint does not merge or retarget any PR and does not claim final release acceptance.


## Latest diagnostic-hardening checkpoint

The image-inventory diagnostic was previously reduced to the generic status \`word_asset_inventory_unavailable\`. The runtime now exposes only an allowlisted set of fixed \`WriterAssetMappingError\` codes (for example, \`unsupported_image_payload_format\`); unknown exception text still collapses to the generic status. This makes the next image diagnostic actionable without exposing image bytes, field values, or arbitrary exception text.

A regression test covers both the allowlisted error and an untrusted exception message. A second regression test now mirrors the supplied WordConfig metadata shape for \`LetterRegistrationDate\`, \`LetterRegistrationNo\`, and the separate \`letterId\`: no \`mimetype\` or \`encryption\` attributes. It verifies the raw text is treated as text and exact existing custom properties are updated without conflating the registration number and \`letterId\`.

The supervisor cleanup-retry test also had a one-shot server lifecycle defect: after successful cleanup it restarted the same already-stopped fake server, whose stop event remained set. It now creates a fresh server for the subsequent start. This is a test-fixture correction, not a production lifecycle behavior change.

Tested code/test head: \`5101f17c6b4dad1d7392e21cc47e34b188009c46\`.
All five CI workflows passed on that exact head:
- Python bridge transport — 404 tests, 4 skipped.
- LibreOffice UNO integration.
- GTK desktop smoke test.
- Linux application Debian package.
- Ubuntu 26.04 offline installer.

Latest offline artifact:
- Workflow run: https://github.com/meicamghe/EMWAT-Linux/actions/runs/48987495631
- Artifact ID: \`16622865355\`
- Name: \`emwat-linux-offline-ubuntu-26.04-amd64\`
- ZIP size: 145,669,118 bytes
- ZIP SHA-256: \`27122c303f4c231dc110d521c70447e6d13cf2749599591fcd3af1bb5abe1e4e\`
- Inner TAR.GZ SHA-256: \`8963cf81e4c19d6711c1bf6ecffaa70060da82f93c3bee91c759fde9d535d93b\`

The latest artifact was downloaded and independently checked: all 236 entries in \`SHA256SUMS\` passed, with no missing files or mismatches. It contains 229 Debian packages, no LibreOffice packages, no bundled TTF/OTF fonts, the three supported \`python3-uno\` builds, the optional sibling \`fonts/\` installer path, the parent-origin guard, and the sanitized image-inventory error allowlist. The package was built and installed by the CI workflow in a clean container with networking disabled.

The PR branch's latest commit after the tested code head is documentation-only and removes the Almas origin address from the project status document. No automation-site address is included in the user-facing project docs checked in this pass.

## Release integration blocker

PR #12 remains Draft/open and stacked. The root dependency PR #2 is still open, Draft, and not mergeable: its branch is 1,517 commits ahead and 17 commits behind \`main\`, with 262 changed files. PR #6 is based on that branch, and the later offline/package PRs stack above it. A green PR #12 CI and a verified artifact do not make this dependency chain safe to merge. No PR was merged or force-rebased in this checkpoint.

Therefore this is a verified offline test artifact, not a final accepted release. Live Almas validation, a fresh diagnostic JSON from the latest artifact, and a safe PR-stack integration plan remain release gates.

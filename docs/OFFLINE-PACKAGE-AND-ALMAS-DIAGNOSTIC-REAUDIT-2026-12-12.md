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

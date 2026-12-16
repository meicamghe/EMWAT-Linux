# Word image wildcard MIME diagnostic fix — 2026-12-12

## Scope

This note records the investigation of the user-supplied metadata-only Linux open report from 2026-12-10 and the narrow diagnostic fix added to the release branch. It does not claim that the signature image is now inserted into Writer.

## Confirmed finding in the supplied report

- The report lists 24 WordConfig image fields.
- The first field is `SignsStart†SignsEnd`, declared with `mimetype=image/*` and external parameter `signData`.
- Other image fields include sender signature, QR/barcode, and the indexed signer-image family.
- The report says `asset_inventory_available=false` and `asset_inventory_error=word_asset_inventory_unavailable`.
- The Writer inventory contains a graphic object named `Image1`, but no field-to-graphic candidate. Its identity as the signature is not established.
- The report explicitly excludes request payloads, image bytes, document text, and property values. It cannot prove whether `signData` was absent, empty, too short, valid, or successfully staged.

## Root cause

`inspect_word_assets()` rejected every image MIME descriptor not present in its concrete MIME allowlist. The real EMWAT template uses the generic descriptor `image/*`. The resulting `unsupported_image_mimetype` exception was caught by the open-time diagnostic boundary and reduced to the safe status code `word_asset_inventory_unavailable`.

This was a diagnostic inventory failure, not proof that the original document lacked image data.

## Implemented correction

Commit `1f44f198cec14efd23d2383dc925899fbe31ef29` updates `python/src/emwat_linux/word_assets.py`:

- Accept `image/*` as a generic descriptor when an external image parameter has no inline bytes; preserve the wildcard rather than guessing a concrete format.
- For inline image bytes declared as `image/*`, identify PNG/JPEG/GIF/TIFF/BMP only from their file signatures.
- Reject unrecognized inline payload signatures with a fixed error code.
- Keep the existing concrete MIME allowlist and explicit Writer-target requirement.
- Do not decode or attach external `signData` here, do not infer a Writer anchor, and do not assign the first image to `Image1`.

Commit `e67809182b3570e35bc14d21bac4034ec0ceeba0` adds three regression tests for unresolved wildcard external parameters, recognized inline payload signatures, and unknown payload signatures.

## CI evidence on the resulting PR head

PR #12 remains Draft/open/unmerged. The current head is `b745642096ad29b68937b603e06636da5a48f09d`.

All five core workflows passed on that exact head:

- Python bridge transport — run [48978752988](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48978752988)
- GTK desktop smoke — run [48978752952](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48978752952)
- LibreOffice UNO integration — run [48978752983](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48978752983)
- Linux Debian package lifecycle — run [48978752955](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48978752955)
- Ubuntu 26.04 offline bundle build and clean offline install — run [48978752938](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48978752938)

The offline artifact is `emwat-linux-offline-ubuntu-26.04-amd64`, artifact ID `16619360187`, size 145,666,713 bytes. The downloaded ZIP SHA-256 is `6e9b072b5553d39876d11240ac11aa00c26ee957e06378f575a87f66d54313d9`; the inner TAR.GZ SHA-256 is `f4b2072898074cf7d53484381fd4604b3a6657bbfdb2d71d07dbc06c9a6f90ca`. All 236 entries in the inner `SHA256SUMS` manifest passed verification.

The archive contains three exact-version `python3-uno` bindings for supported Ubuntu 26.04 LibreOffice core ABIs, contains no LibreOffice packages, and contains no font binaries. The installer continues to accept an optional sibling `fonts/` folder containing user-supplied TTF/OTF files; an absent or empty folder is non-fatal.

## Remaining acceptance gates

1. Install this build on the actual Ubuntu 26.04 desktop and open the same Almas letter.
2. Generate a fresh local diagnostic. The expected improvement is `asset_inventory_available=true`; the report should now expose only metadata such as image payload presence/length, external `signData` presence/length, decoded segment lengths, the native 1,024-byte threshold result, and `letterImages` presence/length. It must not include payload bytes or document text.
3. Review `word_config_apply_report` and `native_special_field_metadata` for `LetterRegistrationDate`, `LetterRegistrationNo`, and `ProduceDate`. `letterId` remains semantically distinct from `LetterRegistrationNo`; no property-order join is allowed.
4. Continue native image anchor and field-result destination analysis. Do not write decoded image data to `Image1` or any other Writer graphic until its identity and anchor are proven.
5. Verify the configured Almas parent-page init handshake and real document roundtrip on the target desktop. Keep `allowed_parent_origins` separate from the loopback-only POST `allowed_origins`; never weaken either security boundary.

CI success proves package assembly, offline dependency installation in the CI image, and automated tests. It does not prove real Almas/Writer acceptance or physical printer/scanner behavior. Do not mark the product production-ready yet.

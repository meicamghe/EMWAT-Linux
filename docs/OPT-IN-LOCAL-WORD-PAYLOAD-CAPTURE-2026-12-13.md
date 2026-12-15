# Opt-in local Word/signature payload capture — 2026-12-13

## Why this exists

The normal `EMWAT_DIAGNOSTICS=1` mode is intentionally value-free: it records field IDs, structure, sizes and presence only. It cannot prove the actual WordConfig text values or inspect signature image bytes. This separate tool captures the exact local EditWordDocument request and the final Word document returned to Almas for a controlled diagnostic session.

## Privacy and default behavior

- Disabled by default: `EMWAT_CAPTURE_PAYLOADS=0`.
- Enable only for a controlled test; the capture contains complete letter content, recipient/number/date values and potentially signature images.
- Files are stored as plaintext locally, not encrypted. The capture root and session folders are mode 0700; files are mode 0600.
- Nothing is uploaded. The capture receives only parsed EditWordDocument parameters; it does not receive HTTP request headers, cookies or the HTTP Origin header.
- Keep the capture directory private and delete it when the investigation is complete.
- The store retains the newest 10 capture sessions by default.

## Enable for one test session

Edit `~/.config/emwat-linux/bridge.env` and set:

```ini
EMWAT_CAPTURE_PAYLOADS=1
```

Then restart the per-user bridge:

```sh
systemctl --user restart emwat-linux-bridge.service
```

Open the two test letters through Almas and close them normally. The default capture directory is:

```text
~/.local/share/emwat-linux/captures/
```

Each capture folder contains:
- `wordConfig.b64` — exact encoded WordConfig including field values and attributes.
- `wordBody.bin` — exact input Word document bytes.
- `signData.txt` — exact opaque signData parameter.
- `extraParameters.json` — exact auxiliary parameters such as `letterImages`.
- `signData-field-*-segment-*.bin` — decoded segments using the verified signData separator/encryption rules, with manifest metadata for size and the native 1,024-byte threshold.
- `finalWordBody.bin` — the final saved Word document returned to Almas, when the session completes successfully.
- `manifest.json` — hashes, sizes, field IDs/attributes and capture/return metadata; it does not duplicate field values.

The separate `letterImages` parameter is preserved exactly but remains opaque; its native file-list/TIFF grammar is not inferred from signData rules.

## Produce a shareable metadata-only comparison

After the two capture folders are complete, use the new `emwat-capture-report` command to summarize them without printing any Word field text, document bytes, signature bytes, or raw `letterImages`/`signData` values:

```sh
(umask 077; emwat-capture-report \
  ~/.local/share/emwat-linux/captures/<first-capture-id> \
  ~/.local/share/emwat-linux/captures/<second-capture-id> \
  > "$HOME/emwat-capture-summary.json")
chmod 600 "$HOME/emwat-capture-summary.json"
```

The report shows, per letter:
- whether `letterId`, `LetterRegistrationNo`, `LetterRegistrationDate`, and `ProduceDate` are present (and their value lengths, never values);
- image field IDs, MIME types, inline/external presence, and signer-slot family presence;
- `signData` binding metadata and decoded segment count/length/native-threshold status;
- whether `letterImages` is present, its length and a hash only;
- whether a final Word document was returned.

Only share `emwat-capture-summary.json` for initial analysis. Do not send the capture folders, `wordBody.bin`, `wordConfig.b64`, `signData.txt`, segment binaries, `extraParameters.json`, or `finalWordBody.bin` unless a separately agreed secure transfer is necessary. The report is structural evidence, not proof that the image-to-Writer anchor mapping is correct.


If the initial capture cannot be written, the opt-in request fails before opening Writer rather than silently proceeding without the requested capture. If attaching the final returned document fails after a valid Word save, the Almas response is not suppressed; a fixed warning code is logged.

## Disable after the test

Set `EMWAT_CAPTURE_PAYLOADS=0` and restart the service. Remove the capture folders after securely reviewing or transferring the needed samples.

## Acceptance

Tests cover exact payload persistence, owner-only permissions, retention, signData segment decoding, capture-before-open ordering and final Word response attachment. Target acceptance still needs the two real Almas letters and confirmation that the captured files show the expected difference in `letterId`, `LetterRegistrationNo`, date fields and non-empty signature segments.

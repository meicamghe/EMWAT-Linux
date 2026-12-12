# Local Open-Time Diagnostics

## Purpose

The offline installer enables a local, metadata-only diagnostic report whenever an Almas EditWordDocument request opens in LibreOffice Writer. This captures the structural WordConfig/Writer inventory needed for the next field-mapping investigation. It is a diagnostic aid, not a substitute for a paired real Almas document and exact WordConfig capture.

## Default activation

The offline installer writes:

```ini
EMWAT_DIAGNOSTICS=1
```

to the per-user service environment file at:

```
~/.config/emwat-linux/bridge.env
```

For an existing installation, the installer adds this setting only when the file does not already define `EMWAT_DIAGNOSTICS`. An explicit existing value of `0` is preserved. After installation, the service is restarted by the installer when the desktop user's systemd session is available.

## Output

Reports are written automatically on document open under:

```
~/.local/share/emwat-linux/diagnostics/
```

Each report is a timestamped JSON file. The directory is created with mode 0700 and report files with mode 0600. Writes use a temporary file followed by atomic replacement. At most 20 newest reports are retained.

No manual export or external save is required. After opening a document through Almas, close it normally; the report is already stored locally.

## Data boundary

The report includes the existing metadata-only WordConfig/Writer evidence, structural mapping candidates, image mapping metadata, field catalog, and fixed diagnostic status codes. It deliberately excludes document text, custom-property values, raw WordConfig field contents, external parameter payloads (including signData), image bytes, and exception text. The asset inventory is represented only by an availability boolean so binary payload material cannot enter the report.

Collection is local and best-effort. If report generation or disk writing fails, the document open flow continues. It does not modify the DOC/DOCX, change save behavior, alter field values, or enable any guessed field mapping.

Review the JSON before sharing it. Structural field identifiers and template names may themselves be confidential.

## Disable

To stop future reports, change the setting to `0` and restart the per-user service:

```bash
sed -i 's/^EMWAT_DIAGNOSTICS=1$/EMWAT_DIAGNOSTICS=0/' ~/.config/emwat-linux/bridge.env
systemctl --user restart emwat-linux-bridge.service
```

Existing reports are not automatically deleted.

## Current limitations

The collector observes the LibreOffice-imported Writer structure plus the exact WordConfig structure already present in the incoming request. It does not capture Word COM's live Fields collection or native Word runtime dispatch. Therefore it cannot independently prove Word COM enumeration order, the native SetFieldValue dispatch, or semantic mapping for unknown fields. Those still require the real paired fixture or a Windows-side trace.

## Guardrails retained

- `letterId` remains distinct from `LetterRegistrationNo`.
- No global date slash/dash reversal is introduced.
- No automatic positional pairing of WordConfig and UNO custom properties.
- No changes to Almas save semantics or origin security controls.

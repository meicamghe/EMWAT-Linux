# Local Open-Time Diagnostics (2026-12-09)

## Purpose

When Almas is unavailable, the Linux bridge can save a local, metadata-only snapshot of the WordConfig/Writer structural inventory each time an EditWordDocument request opens in LibreOffice. This is a diagnostic aid, not a substitute for a paired real Almas DOCX and exact WordConfig capture.

## Enable

Set this environment variable for the bridge service:

```ini
EMWAT_DIAGNOSTICS=1
```

Restart the bridge service after changing its environment. With the variable absent or set to any value other than `1`, no diagnostic file is written. A caller-supplied OfficeAdapter is not modified implicitly; construct it with `diagnostics_enabled=True` if explicit opt-in is intended.

## Output

Reports are written under:

```
~/.local/share/emwat-linux/diagnostics/
```

Each report is a timestamped JSON file. The directory is created with mode 0700 and report files with mode 0600. Writes use a temporary file followed by atomic replacement. At most 20 newest reports are retained.

## Data boundary

The report includes the existing metadata-only WordConfig/Writer evidence, structural mapping candidates, image mapping metadata, field catalog, and fixed diagnostic status codes. It deliberately excludes document text, custom-property values, raw WordConfig field contents, external parameter payloads (including signData), image bytes, and exception text. The asset inventory is represented only by an availability boolean so binary payload material cannot enter the report.

Collection is strictly opt-in and best-effort. If report generation or disk writing fails, the document open flow continues. It does not modify the DOCX, change save behavior, alter field values, or enable any guessed field mapping.

## User workflow

1. Enable the flag before the next Almas/Word document open.
2. Open the document normally through the bridge.
3. Close the document normally; no external save is required for the diagnostic JSON.
4. Share the JSON report for analysis. Review it before sharing if field identifiers or template structure are confidential.
5. Disable the flag by removing the environment variable and restarting the bridge.

## Current limitations

The collector observes the LibreOffice-imported Writer structure plus the exact WordConfig structure already present in the incoming request. It does not capture Word COM's live Fields collection or native Word runtime dispatch. Therefore it cannot independently prove Word COM enumeration order, the native SetFieldValue dispatch, or semantic mapping for unknown fields. Those still require the real paired fixture or a Windows-side trace.

## Guardrails retained

- `letterId` remains distinct from `LetterRegistrationNo`.
- No global date slash/dash reversal is introduced.
- No automatic positional pairing of WordConfig and UNO custom properties.
- No changes to Almas save semantics or origin security controls.

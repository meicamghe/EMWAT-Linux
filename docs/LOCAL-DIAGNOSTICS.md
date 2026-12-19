# Local Word/Writer diagnostics

## Automatic collection

The packaged LibreOffice bridge enables metadata-only open diagnostics by default. When an EditWordDocument request successfully opens in Writer, EMWAT writes one JSON report. Collection is best-effort and must never prevent the letter from opening.

Reports are stored at:

    ~/.local/share/emwat-linux/diagnostics/

Files use the name open-<UTC timestamp>-<random id>.json. The collector keeps the newest 20 reports by default.

## Privacy and file permissions

- The diagnostics directory is created with mode 0700; report files use 0600.
- Reports include structural metadata and status codes only.
- Document text, field values, request envelopes, image bytes, decoded image bytes, graphic URLs, and signature contents are not serialized.
- For signData and letterImages, reports include presence, lengths, format/encoding attributes, delimiter counts, and decoded segment lengths/status only.
- Unknown exception text is suppressed; only fixed allowlisted error codes are reported.
- Do not upload raw request captures, documents, or signature files to the public repository.

## Find the latest report

Run as the normal desktop user (not with sudo):

    find ~/.local/share/emwat-linux/diagnostics -maxdepth 1 -type f -name 'open-*.json' -printf '%T@ %p\\n' 2>/dev/null | sort -nr | head -10

Open the directory in the file manager:

    xdg-open ~/.local/share/emwat-linux/diagnostics

To copy the newest report to the Desktop:

    latest=$(find ~/.local/share/emwat-linux/diagnostics -maxdepth 1 -type f -name 'open-*.json' -printf '%T@ %p\\n' 2>/dev/null | sort -nr | head -1 | cut -d' ' -f2-)
    [ -n "$latest" ] && cp -- "$latest" ~/Desktop/

## Enable/disable

Automatic collection is enabled when EMWAT_DIAGNOSTICS is unset or set to 1. To explicitly disable it, set EMWAT_DIAGNOSTICS=0 in:

    ~/.config/emwat-linux/bridge.env

Then reload and restart the per-user service:

    systemctl --user daemon-reload
    systemctl --user restart emwat-linux-bridge.service

Existing reports are not deleted when collection is disabled.

## Interpretation boundary

An open report records the WordConfig/Writer inventory available during document opening. It does not prove that the native Windows signature renderer has been reproduced or that an image was inserted. The report helps distinguish missing external parameters, unsupported/invalid image payload metadata, incomplete signature field pairs, and missing/ambiguous Writer targets. Exact signature path, target frame/anchor, and save/reopen persistence still require fixture-backed implementation and acceptance.

If no report appears after opening a letter, check that the updated package is installed, that the bridge service is using the expected Python package, and that the request reached the bridge. General systemd journal logs are separate from these JSON reports.
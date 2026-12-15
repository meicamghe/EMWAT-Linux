# EditWordDocument → LibreOffice application boundary audit — 2026-12-09

## Scope

Read-only audit of the active branch `release/offline-test-baseline-20261205`. This note records the actual production call path and the exact missing integration seam. It does not change application behavior.

## Confirmed request path

1. `application.create_libreoffice_bridge_server` creates `EditWordDocumentService` and registers its handler.
2. `dispatcher.XMLMethodDispatcher` parses the method envelope and dispatches only explicitly registered class names.
3. `editword_handler.create_editword_handler` calls `service.process(call)`.
4. `editword_service.EditWordDocumentService.process` calls `parse_editword_request`, creates a local session ID and passes the normalized request to `DocumentCoordinator.run`.
5. `editword_request.parse_editword_request` decodes `wordConfig` and `wordBody`, preserves `signData` and extra parameters, and builds exact `paramId` references through `resolve_external_parameter_bindings`. External payloads remain opaque.
6. `DocumentCoordinator.run` calls `OfficeAdapter.open_document(request, ...)`, then waits for close and exports the latest confirmed saved state.

## Confirmed LibreOffice open behavior

`LibreOfficeAdapter.open_document` opens the incoming Word document in an isolated visible LibreOffice process and creates the initial confirmed saved-state snapshot before returning control to the user.

It then calls `_capture_word_writer_evidence(handle, request.config)`. This routine:
- builds the structural WordConfig field catalog;
- inventories Word image assets;
- inventories Writer bookmarks, named ranges, sections, tables, frames, graphics, text fields and custom properties;
- builds metadata-only Word/Writer evidence and template-mapping candidates;
- records fixed diagnostic status codes rather than document values.

The `open_document` docstring explicitly states that parsed request config is retained but not applied because field IDs, twin-field rules, image anchors and print-time substitutions still require verified native mappings.

## Existing application primitives

The adapter already exposes explicit, separately guarded methods:

- `apply_custom_property_updates`: updates exact existing Writer custom-property names and refreshes imported text fields once.
- `apply_word_config_text_fields`: builds decoded text updates from an externally supplied field-index → property-name map.
- `apply_word_config_text_ranges`: builds decoded text updates from an externally supplied field-index → UNO `XTextRange` map and uses rollback-compensated range updates.
- `apply_word_image_fields`: applies images only through an externally supplied field-index → existing graphic-object name map.

These APIs do not infer targets. The caller must supply evidence-backed maps. The presence of these methods does not mean they are part of the automatic EditWordDocument open path.

## Fixture availability check\n\nThe current tests exercise parsers and adapters with inline synthetic XML, generated minimal DOCX ZIP packages, fake UNO objects, and explicit target maps. They prove those isolated primitives, but the inspected test tree does not contain a sanitized real Almas DOCX + exact matching captured `wordConfig` fixture pair. A minimal generated DOCX used to test OOXML parsing is not a substitute for the original template/field-code/custom-property relationship.\n\n## Exact integration gap

There is currently no fixture-backed mapping provider injected into `LibreOfficeAdapter.open_document`, and no automatic call from `open_document` to any of the explicit application APIs.

The missing contract is therefore:

```
EditWordDocumentRequest
  ├─ WordDocumentConfig + exact source field indexes
  ├─ decoded values / opaque external parameter bindings
  └─ incoming DOC/DOCX
       ↓
open in Writer
       ↓
metadata-only evidence inventory
       ↓
[ MISSING: verified fixture mapping provider ]
       ↓
explicit custom-property / text-range / image update APIs
       ↓
save/refresh and user editing lifecycle
```

This seam must not be filled by matching array positions, assuming Word COM and UNO enumeration orders agree, guessing from field labels, or treating a custom-property index as a Writer index.

## Required next implementation stage

1. Obtain one sanitized DOCX/DOC template and its exact matching `wordConfig` capture; current inline/generated unit fixtures do not satisfy this requirement.
2. Extract OOXML `DOCPROPERTY` instructions, custom-property names, bookmarks, content-control tags/aliases and image relationships.
3. Compare them with the runtime Writer catalog from the same opened fixture.
4. Verify each candidate by controlled one-field-at-a-time value changes and save/export/reopen.
5. Produce a versioned mapping manifest keyed by exact source field identity and fixture/template fingerprint. Each entry must state destination kind (`custom_property`, `text_range`, or `graphic_object`), target name, evidence, and confidence/verification status.
6. Inject only the verified manifest into the open path. Unknown, ambiguous, duplicate-target, non-text MIME, external-parameter, and unresolved twin-field entries must be skipped or routed to their separately proven handler.
7. Add integration tests proving the mapping is applied exactly once, failures do not leave partial text mutations, and unrecognized fields remain unchanged.

## Guardrails retained

- Do not change the bridge's `allowed_parent_origins` validation or POST `allowed_origins` validation.
- Do not modify the Almas-side separate-save behavior.
- Do not globally reverse date separators or components.
- Keep `letterId` separate from `LetterRegistrationNo`.
- Do not bundle LibreOffice; it is an installed system dependency on the target Ubuntu image.
- Keep optional local fonts as user-supplied files; do not download fonts.
- No production code change is made by this audit.

## CI snapshot

For commit `e30fab895aa7728f9e4d1824399de8a01251bb0b`, the following GitHub Actions jobs were observed completed successfully:
- Python bridge transport
- LibreOffice UNO integration / roundtrip
- GTK desktop smoke test
- Linux application Debian package

The Ubuntu 26.04 offline installer job was still in progress at the time of this audit. No success claim is made for that job here.

## Exit condition

The automatic field-application phase is not complete until a sanitized fixture yields a verified mapping manifest and a passing end-to-end EditWordDocument test through open → populate → edit → save/close → export → reopen. Until then, retaining the explicit no-auto-apply behavior is intentional and safer than guessing.

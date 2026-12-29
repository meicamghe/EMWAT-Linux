"""Verified Writer graphic insertion primitives for signature fields.

These helpers insert an image at a named custom DocProperty field result end.
They do not infer a field name or signer identity; callers must supply the
exact, evidence-backed custom-property name.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from emwat_linux.writer_inspector import inspect_writer_document


class WriterGraphicInsertionError(RuntimeError):
    """Raised when an exact Writer graphic insertion cannot be verified."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class WriterGraphicInsertionResult:
    field_name: str
    expected_anchor_offset: int
    inserted_anchor_offset: int
    graphic_name: str


def insert_inline_graphic_at_docproperty_result_end(
    document: object,
    uno_module: object,
    field_name: str,
    image_path: str | Path,
    *,
    width: int,
    height: int,
) -> WriterGraphicInsertionResult:
    """Insert one AS_CHARACTER graphic at one exact custom DocProperty result end.

    The method fails closed for missing/duplicate fields, unresolved offsets,
    pre-existing graphics at the target, and any post-insertion anchor mismatch.
    If post-insertion verification fails, it removes the just-created graphic.
    """
    if not isinstance(field_name, str) or not field_name.strip():
        raise WriterGraphicInsertionError("writer_docproperty_field_name_invalid")
    if type(width) is not int or width <= 0 or type(height) is not int or height <= 0:
        raise WriterGraphicInsertionError("writer_graphic_dimensions_invalid")
    path = Path(image_path)
    if not path.is_file():
        raise WriterGraphicInsertionError("writer_graphic_file_missing")
    if uno_module is None or not hasattr(uno_module, "Enum"):
        raise WriterGraphicInsertionError("writer_uno_runtime_unavailable")

    try:
        fields = document.getTextFields().createEnumeration()
        matches = []
        while fields.hasMoreElements():
            candidate = fields.nextElement()
            services = tuple(candidate.getSupportedServiceNames())
            if (
                "com.sun.star.text.TextField.DocInfo.Custom" in services
                and candidate.getPropertyValue("Name") == field_name
            ):
                matches.append(candidate)
        if len(matches) != 1:
            raise WriterGraphicInsertionError(
                "writer_docproperty_field_not_unique"
            )
        target = matches[0]
        anchor = target.getAnchor()
        if anchor is None:
            raise WriterGraphicInsertionError(
                "writer_docproperty_field_anchor_missing"
            )

        before = inspect_writer_document(document)
        field_details = [
            item for item in before.text_fields
            if item.custom_property_name == field_name
        ]
        if len(field_details) != 1:
            raise WriterGraphicInsertionError(
                "writer_docproperty_field_catalog_not_unique"
            )
        field_before = field_details[0]
        if (
            field_before.anchor_start_offset is None
            or field_before.anchor_text_length_chars is None
        ):
            raise WriterGraphicInsertionError(
                "writer_docproperty_field_offset_unresolved"
            )
        expected_offset = (
            field_before.anchor_start_offset
            + field_before.anchor_text_length_chars
        )
        if any(
            item.anchor_start_offset == expected_offset
            for item in before.graphic_object_details
        ):
            raise WriterGraphicInsertionError(
                "writer_graphic_already_at_target"
            )

        graphic = document.createInstance(
            "com.sun.star.text.TextGraphicObject"
        )
        graphic.setPropertyValue("GraphicURL", path.resolve().as_uri())
        graphic.setPropertyValue(
            "AnchorType",
            uno_module.Enum(
                "com.sun.star.text.TextContentAnchorType", "AS_CHARACTER"
            ),
        )
        graphic.setPropertyValue("Width", width)
        graphic.setPropertyValue("Height", height)

        text = document.getText()
        cursor = text.createTextCursorByRange(anchor)
        cursor.collapseToEnd()
        text.insertTextContent(cursor, graphic, False)

        after = inspect_writer_document(document)
        field_after = [
            item for item in after.text_fields
            if item.custom_property_name == field_name
        ]
        if (
            len(field_after) != 1
            or not field_after[0].anchor_present
            or field_after[0].anchor_start_offset
            != field_before.anchor_start_offset
            or field_after[0].anchor_text_length_chars
            != field_before.anchor_text_length_chars
        ):
            try:
                text.removeTextContent(graphic)
            except Exception:
                pass
            raise WriterGraphicInsertionError(
                "writer_docproperty_field_changed_after_insert"
            )
        inserted = [
            item for item in after.graphic_object_details
            if item.anchor_start_offset == expected_offset
            and item.anchor_type == "AS_CHARACTER"
            and item.visible is True
            and item.graphic_data_available is True
        ]
        if len(inserted) != 1:
            try:
                text.removeTextContent(graphic)
            except Exception:
                pass
            raise WriterGraphicInsertionError(
                "writer_graphic_insert_anchor_mismatch"
            )
        return WriterGraphicInsertionResult(
            field_name=field_name,
            expected_anchor_offset=expected_offset,
            inserted_anchor_offset=inserted[0].anchor_start_offset,
            graphic_name=inserted[0].name,
        )
    except WriterGraphicInsertionError:
        raise
    except Exception as exc:
        raise WriterGraphicInsertionError(
            "writer_graphic_insert_failed"
        ) from exc

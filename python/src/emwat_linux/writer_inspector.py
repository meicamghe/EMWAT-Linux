"""Metadata-only inventory of LibreOffice Writer document structures.

The inspector intentionally excludes document text, field values, images, and
custom-property values. It is designed to map EMWAT field IDs to Writer
bookmarks, named ranges, text fields, custom-property names, sections, tables, and graphic objects.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WriterTextFieldInfo:
    implementation_name: str
    property_names: tuple[str, ...]
    supported_services: tuple[str, ...] = ()
    custom_property_name: str | None = None
    enumeration_index: int = 0
    anchor_present: bool = False
    anchor_text_length_chars: int | None = None
    anchor_marker_kind: str | None = None
    anchor_start_offset: int | None = None
    paragraph_adjustment: str | None = None
    paragraph_writing_mode: str | None = None
    paragraph_last_line_adjustment: str | None = None
    paragraph_expand_single_word: bool | None = None


@dataclass(frozen=True)
class WriterGraphicObjectInfo:
    name: str
    property_names: tuple[str, ...]
    anchor_type: str | None = None
    width: int | None = None
    height: int | None = None
    visible: bool | None = None
    graphic_url_kind: str | None = None
    graphic_data_available: bool | None = None
    anchor_present: bool = False
    anchor_text_length_chars: int | None = None
    anchor_marker_kind: str | None = None
    anchor_start_offset: int | None = None


@dataclass(frozen=True)
class WriterTextFrameFieldInfo:
    implementation_name: str
    supported_services: tuple[str, ...] = ()
    custom_property_name: str | None = None
    relative_start_offset: int | None = None


@dataclass(frozen=True)
class WriterTextFrameGraphicInfo:
    name: str | None
    property_names: tuple[str, ...]
    anchor_type: str | None = None
    width: int | None = None
    height: int | None = None
    visible: bool | None = None
    graphic_url_kind: str | None = None
    graphic_data_available: bool | None = None
    relative_start_offset: int | None = None
    coincident_field_names: tuple[str, ...] = ()


@dataclass(frozen=True)
class WriterTextFrameInfo:
    name: str
    property_names: tuple[str, ...]
    anchor_type: str | None = None
    width: int | None = None
    height: int | None = None
    visible: bool | None = None
    anchor_present: bool = False
    anchor_text_length_chars: int | None = None
    text_length_chars: int | None = None
    anchor_marker_kind: str | None = None
    anchor_start_offset: int | None = None
    contained_text_fields: tuple[WriterTextFrameFieldInfo, ...] = ()
    contained_graphic_objects: tuple[WriterTextFrameGraphicInfo, ...] = ()


@dataclass(frozen=True)
class WriterDocumentCatalog:
    bookmarks: tuple[str, ...]
    named_ranges: tuple[str, ...]
    text_sections: tuple[str, ...]
    text_tables: tuple[str, ...]
    text_frames: tuple[str, ...]
    graphic_objects: tuple[str, ...]
    document_indexes: tuple[str, ...]
    text_fields: tuple[WriterTextFieldInfo, ...]
    custom_document_properties: tuple[str, ...]
    custom_document_properties_in_info_order: tuple[str, ...]
    inspection_warnings: tuple[str, ...] = ()
    graphic_object_details: tuple[WriterGraphicObjectInfo, ...] = ()
    text_frame_details: tuple[WriterTextFrameInfo, ...] = ()


@dataclass(frozen=True)
class WriterProtectionReport:
    """Value-free summary of imported Word/Writer edit protection."""

    inspection_available: bool
    is_protected: bool
    mode: str | None = None
    enforced: bool | None = None
    sources: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


def _property_sequence_map(value: object) -> dict[str, object]:
    """Read property names/values from a UNO PropertyValue sequence only."""
    result: dict[str, object] = {}
    if isinstance(value, dict):
        return {str(key): item for key, item in value.items() if isinstance(key, str)}
    try:
        iterator = iter(value)
    except TypeError:
        return result
    for item in iterator:
        name = getattr(item, "Name", None)
        if isinstance(name, str) and name:
            result[name] = getattr(item, "Value", None)
    return result


def _protection_truth(value: object) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        lowered = value.strip().casefold()
        if lowered in {"1", "true", "yes", "on"}:
            return True
        if lowered in {"0", "false", "no", "off", ""}:
            return False
    return None


def protection_allows_automatic_writes(report: WriterProtectionReport) -> bool:
    """Only a positively inspected, unprotected document may be auto-mutated."""
    return (
        isinstance(report, WriterProtectionReport)
        and report.inspection_available
        and not report.is_protected
    )


def inspect_writer_protection(document: object) -> WriterProtectionReport:
    """Detect imported Word document protection without reading password data.

    Writer exposes legacy Word form protection through the document Settings
    service (ProtectForm) and the InteropGrabBag (FormPasswordHash). OOXML
    restrictions are preserved in InteropGrabBag.DocumentProtection. Only
    the presence of the hash is observed; hash/salt/password values are never
    returned, logged, or included in repr.
    """
    warnings: list[str] = []
    sources: set[str] = set()
    protect_form_known = False
    interop_known = False
    sections_known = False
    protected = False
    mode: str | None = None
    enforced: bool | None = None
    protect_form: bool | None = None
    form_hash_present = False

    create_instance = getattr(document, "createInstance", None)
    if callable(create_instance):
        try:
            settings = create_instance("com.sun.star.document.Settings")
            value = settings.getPropertyValue("ProtectForm")
            if isinstance(value, bool):
                protect_form = value
                protect_form_known = True
                if value:
                    protected = True
                    mode = "forms"
                    sources.add("writer_protect_form")
        except Exception:
            warnings.append("writer_protect_form_unavailable")
    else:
        warnings.append("writer_settings_service_unavailable")

    get_property = getattr(document, "getPropertyValue", None)
    if callable(get_property):
        try:
            grab_bag = _property_sequence_map(get_property("InteropGrabBag"))
            interop_known = True
            form_hash_present = "FormPasswordHash" in grab_bag
            document_protection = _property_sequence_map(
                grab_bag.get("DocumentProtection", ())
            )
            if document_protection:
                candidate_mode = document_protection.get("edit")
                mode = candidate_mode if isinstance(candidate_mode, str) else mode
                enforced = _protection_truth(document_protection.get("enforcement"))
                if enforced is True and mode:
                    protected = True
                    sources.add("word_document_protection")
            if protect_form is True and form_hash_present:
                protected = True
                sources.add("legacy_doc_form_password_hash")
        except Exception:
            warnings.append("writer_interop_grab_bag_unavailable")
    else:
        warnings.append("writer_interop_grab_bag_unavailable")

    get_sections = getattr(document, "getTextSections", None)
    if callable(get_sections):
        try:
            sections = get_sections()
            names = tuple(sections.getElementNames())
            sections_known = True
            for name in names:
                section = sections.getByName(name)
                try:
                    section_protected = section.getPropertyValue("IsProtected")
                except Exception:
                    continue
                if section_protected is True:
                    protected = True
                    mode = mode or "protected_sections"
                    sources.add("writer_protected_section")
                    break
        except Exception:
            warnings.append("writer_protected_sections_unavailable")

    # A clean result is trustworthy only when every independent protection
    # surface was inspected. A positive detection remains protected even if
    # another probe failed; otherwise any missing probe makes state unknown.
    known = protect_form_known and interop_known and sections_known
    return WriterProtectionReport(
        inspection_available=known,
        is_protected=protected,
        mode=mode,
        enforced=enforced,
        sources=tuple(sorted(sources)),
        warnings=tuple(dict.fromkeys(warnings)),
    )


def _element_names(container: object, warning_code: str, warnings: list[str]) -> tuple[str, ...]:
    getter = getattr(container, "getElementNames", None)
    if not callable(getter):
        warnings.append(warning_code)
        return ()
    try:
        return tuple(sorted(str(name) for name in getter()))
    except Exception:
        warnings.append(warning_code)
        return ()


def _container_names(document: object, method_name: str, warnings: list[str]) -> tuple[str, ...]:
    try:
        getter = getattr(document, method_name)
        return _element_names(getter(), f"{method_name}_unavailable", warnings)
    except Exception:
        warnings.append(f"{method_name}_unavailable")
        return ()


def _safe_enum_name(value: object) -> str | None:
    if isinstance(value, (str, int, bool)):
        return str(value)
    name = getattr(value, "name", None)
    if isinstance(name, str):
        return name
    enum_value = getattr(value, "value", None)
    if isinstance(enum_value, str):
        # pyuno represents IDL enums as uno.Enum objects whose value is
        # already the canonical enum member name (for example AS_CHARACTER).
        # Keep the public inventory stable and omit the Python wrapper class.
        if type(value).__name__ == "Enum":
            return enum_value
        return f"{type(value).__name__}:{enum_value}"
    if isinstance(enum_value, int):
        return f"{type(value).__name__}:{enum_value}"
    return type(value).__name__ if value is not None else None


def _known_anchor_marker_kind(text: str) -> str | None:
    """Classify a single known EMWAT field marker without returning anchor text."""
    import re

    compact = "".join(text.casefold().split())
    markers: set[str] = set()
    for token, marker_kind in (
        ("signofsignerstart", "signer_start"),
        ("signofsignerend", "signer_end"),
    ):
        for match in re.finditer(token + r"([0-9]{1,2})?", compact):
            suffix = match.group(1)
            markers.add(
                f"{marker_kind}_{int(suffix)}" if suffix is not None else marker_kind
            )
    for token, marker_kind in (
        ("signofsenderstart", "sender_start"),
        ("signofsenderend", "sender_end"),
        ("signsstart", "signs_start"),
        ("signsend", "signs_end"),
        ("letterregistrationdate", "letter_registration_date"),
        ("letterregistrationno", "letter_registration_no"),
        ("producedate", "produce_date"),
        ("letterid", "letter_id"),
        ("rtldate", "rtl_date"),
        ("ccreceiverdeps", "cc_receiver_deps"),
        ("ccreceivers", "cc_receivers"),
        ("receiverdeps", "receiver_deps"),
        ("receivers", "receivers"),
    ):
        if token in compact:
            markers.add(marker_kind)
    if len(markers) == 1:
        return next(iter(markers))
    if len(markers) > 1:
        return "multiple_signature_markers"
    for token, marker_kind in (
        ("signsarea", "signs_area"),
        ("gamsign", "gamsign"),
        ("signtext", "sign_text"),
    ):
        if token in compact:
            return marker_kind
    return None


def _anchor_document_offset(
    document: object, anchor: object, warning_prefix: str, warnings: list[str]
) -> int | None:
    """Return a text-only offset for an anchor; never retain the selected text."""
    try:
        text = document.getText()
        cursor = text.createTextCursor()
        start = anchor.getStart()
        cursor.gotoRange(start, True)
        selected_text = cursor.getString()
    except Exception:
        warnings.append(f"{warning_prefix}_anchor_position_unavailable")
        return None
    return len(selected_text) if isinstance(selected_text, str) else None


def _anchor_metadata(
    document: object, content: object, warning_prefix: str, warnings: list[str]
) -> tuple[bool, int | None, str | None, int | None]:
    getter = getattr(content, "getAnchor", None)
    if not callable(getter):
        warnings.append(f"{warning_prefix}_anchor_unavailable")
        return False, None, None, None
    try:
        anchor = getter()
    except Exception:
        warnings.append(f"{warning_prefix}_anchor_unavailable")
        return False, None, None, None
    if anchor is None:
        return False, None, None, None
    get_string = getattr(anchor, "getString", None)
    if not callable(get_string):
        return True, None, None, _anchor_document_offset(
            document, anchor, warning_prefix, warnings
        )
    try:
        anchor_text = get_string()
    except Exception:
        warnings.append(f"{warning_prefix}_anchor_text_length_unavailable")
        return True, None, None, _anchor_document_offset(
            document, anchor, warning_prefix, warnings
        )
    if not isinstance(anchor_text, str):
        return True, None, None, _anchor_document_offset(
            document, anchor, warning_prefix, warnings
        )
    return (
        True,
        len(anchor_text),
        _known_anchor_marker_kind(anchor_text),
        _anchor_document_offset(document, anchor, warning_prefix, warnings),
    )



def _paragraph_layout(
    content: object,
) -> tuple[str | None, str | None, str | None, bool | None]:
    """Read only paragraph layout enums from a text-content anchor."""
    try:
        anchor = content.getAnchor()
        if anchor is None:
            return None, None, None, None
        text = anchor.getText()
        create_cursor = getattr(text, "createTextCursorByRange", None)
        if not callable(create_cursor):
            return None, None, None, None
        cursor = create_cursor(anchor)
        collapse = getattr(cursor, "collapseToStart", None)
        if callable(collapse):
            collapse()
    except Exception:
        return None, None, None, None

    values: dict[str, object | None] = {}
    for name in (
        "ParaAdjust",
        "WritingMode",
        "ParaLastLineAdjust",
        "ParaExpandSingleWord",
    ):
        try:
            values[name] = cursor.getPropertyValue(name)
        except Exception:
            values[name] = None

    expand = values["ParaExpandSingleWord"]
    return (
        _safe_enum_name(values["ParaAdjust"]),
        _safe_enum_name(values["WritingMode"]),
        _safe_enum_name(values["ParaLastLineAdjust"]),
        expand if isinstance(expand, bool) else None,
    )

def _shape_metadata(
    document: object,
    content: object,
    property_names: tuple[str, ...],
    warning_prefix: str,
    warnings: list[str],
) -> tuple[str | None, int | None, int | None, bool | None, str | None, bool | None, bool, int | None, str | None, int | None]:
    def read(name: str) -> object | None:
        if name not in property_names:
            return None
        try:
            return content.getPropertyValue(name)
        except Exception:
            warnings.append(f"{warning_prefix}_{name.lower()}_unavailable")
            return None

    anchor_type_value = read("AnchorType")
    anchor_type = _safe_enum_name(anchor_type_value)
    size = read("Size")
    width = getattr(size, "Width", None) if size is not None else None
    height = getattr(size, "Height", None) if size is not None else None
    width = width if type(width) is int else None
    height = height if type(height) is int else None
    visible_value = read("Visible")
    visible = visible_value if isinstance(visible_value, bool) else None
    graphic_value = read("Graphic")
    graphic_data_available = (
        graphic_value is not None if "Graphic" in property_names else None
    )
    graphic_url = read("GraphicURL")
    graphic_url_kind = None
    if isinstance(graphic_url, str):
        lowered = graphic_url.casefold()
        if not graphic_url:
            graphic_url_kind = "empty"
        elif lowered.startswith("vnd.sun.star.graphicobject:"):
            graphic_url_kind = "embedded"
        elif lowered.startswith("file:"):
            graphic_url_kind = "file"
        elif lowered.startswith("data:"):
            graphic_url_kind = "data"
        elif lowered.startswith("private:"):
            graphic_url_kind = "private"
        else:
            graphic_url_kind = "other"
    anchor_present, anchor_text_length, anchor_marker_kind, anchor_start_offset = _anchor_metadata(
        document, content, warning_prefix, warnings
    )
    return (
        anchor_type, width, height, visible, graphic_url_kind,
        graphic_data_available, anchor_present, anchor_text_length, anchor_marker_kind,
        anchor_start_offset,
    )


def _text_fields(document: object, warnings: list[str]) -> tuple[WriterTextFieldInfo, ...]:
    try:
        fields = document.getTextFields()
        enumeration = fields.createEnumeration()
    except Exception:
        warnings.append("text_fields_unavailable")
        return ()

    result: list[WriterTextFieldInfo] = []
    enumeration_index = 0
    while True:
        try:
            if not enumeration.hasMoreElements():
                break
            field = enumeration.nextElement()
        except Exception:
            warnings.append("text_field_enumeration_incomplete")
            break

        try:
            implementation = str(field.getImplementationName())
        except Exception:
            implementation = type(field).__name__
            warnings.append("text_field_implementation_name_unavailable")
        try:
            properties = tuple(
                sorted(str(item.Name) for item in field.getPropertySetInfo().getProperties())
            )
        except Exception:
            properties = ()
            warnings.append("text_field_properties_unavailable")
        try:
            services = tuple(sorted(str(item) for item in field.getSupportedServiceNames()))
        except Exception:
            services = ()
            warnings.append("text_field_services_unavailable")
        custom_property_name = None
        if "com.sun.star.text.TextField.DocInfo.Custom" in services:
            try:
                custom_property_name = str(field.getPropertyValue("Name"))
            except Exception:
                custom_property_name = None
                warnings.append("custom_text_field_name_unavailable")
        anchor_present, anchor_text_length, anchor_marker_kind, anchor_start_offset = _anchor_metadata(
            document, field, "text_field", warnings
        )
        (
            paragraph_adjustment,
            paragraph_writing_mode,
            paragraph_last_line_adjustment,
            paragraph_expand_single_word,
        ) = _paragraph_layout(field)
        result.append(
            WriterTextFieldInfo(
                implementation_name=implementation,
                property_names=properties,
                supported_services=services,
                custom_property_name=custom_property_name,
                enumeration_index=enumeration_index,
                anchor_present=anchor_present,
                anchor_text_length_chars=anchor_text_length,
                anchor_marker_kind=anchor_marker_kind,
                anchor_start_offset=anchor_start_offset,
                paragraph_adjustment=paragraph_adjustment,
                paragraph_writing_mode=paragraph_writing_mode,
                paragraph_last_line_adjustment=paragraph_last_line_adjustment,
                paragraph_expand_single_word=paragraph_expand_single_word,
            )
        )
        enumeration_index += 1
    return tuple(result)


def _graphic_object_details(
    document: object, warnings: list[str]
) -> tuple[WriterGraphicObjectInfo, ...]:
    """Record graphic geometry/anchor metadata without serializing URLs or bytes."""
    try:
        container = document.getGraphicObjects()
        names = tuple(sorted(str(name) for name in container.getElementNames()))
    except Exception:
        warnings.append("graphic_object_details_unavailable")
        return ()

    details: list[WriterGraphicObjectInfo] = []
    for name in names:
        try:
            graphic = container.getByName(name)
            properties = tuple(sorted(
                str(item.Name)
                for item in graphic.getPropertySetInfo().getProperties()
            ))
            (
                anchor_type, width, height, visible, graphic_url_kind,
                graphic_data_available, anchor_present, anchor_text_length, anchor_marker_kind,
                anchor_start_offset,
            ) = _shape_metadata(document, graphic, properties, "graphic_object", warnings)
            details.append(WriterGraphicObjectInfo(
                name=name,
                property_names=properties,
                anchor_type=anchor_type,
                width=width,
                height=height,
                visible=visible,
                graphic_url_kind=graphic_url_kind,
                graphic_data_available=graphic_data_available,
                anchor_present=anchor_present,
                anchor_text_length_chars=anchor_text_length,
                anchor_marker_kind=anchor_marker_kind,
                anchor_start_offset=anchor_start_offset,
            ))
        except Exception:
            warnings.append("graphic_object_properties_unavailable")
    return tuple(details)


def _anchor_offset_in_text(
    text_object: object, content: object, warning_prefix: str, warnings: list[str]
) -> int | None:
    """Return a frame-relative anchor offset without retaining text or field values."""
    getter = getattr(content, "getAnchor", None)
    if not callable(getter):
        warnings.append(f"{warning_prefix}_anchor_unavailable")
        return None
    try:
        anchor = getter()
        if anchor is None:
            return None
        cursor = text_object.createTextCursor()
        cursor.gotoRange(anchor.getStart(), True)
        selected = cursor.getString()
    except Exception:
        warnings.append(f"{warning_prefix}_anchor_position_unavailable")
        return None
    return len(selected) if isinstance(selected, str) else None


def _enumeration_items(
    access: object, warning: str, warnings: list[str], *, optional: bool = False
) -> tuple[object, ...]:
    create = getattr(access, "createEnumeration", None)
    if not callable(create):
        if not optional:
            warnings.append(warning)
        return ()
    try:
        enumeration = create()
    except Exception:
        warnings.append(warning)
        return ()
    items: list[object] = []
    while True:
        try:
            if not enumeration.hasMoreElements():
                break
            items.append(enumeration.nextElement())
        except Exception:
            warnings.append(warning.replace("_unavailable", "_incomplete"))
            break
    return tuple(items)


def _same_uno_text_identity(left: object, right: object) -> bool:
    """Compare XText story identity without relying on pyuno proxy equality.

    LibreOffice versions may return distinct Python proxies for the same XText,
    while uno.areSame is not exposed by every bundled pyuno module. Writer's
    XTextRangeCompare distinguishes ranges in the same text story from ranges
    in another TextFrame, even when both frames contain identical text.
    """
    if left is right:
        return True
    compare_starts = getattr(right, "compareRegionStarts", None)
    compare_ends = getattr(right, "compareRegionEnds", None)
    if callable(compare_starts) and callable(compare_ends):
        try:
            same_start = compare_starts(left.getStart(), right.getStart()) == 0
            same_end = compare_ends(left.getEnd(), right.getEnd()) == 0
            return same_start and same_end
        except Exception:
            pass
    try:
        import uno

        are_same = getattr(uno, "areSame", None)
        if callable(are_same):
            return bool(are_same(left, right))
    except Exception:
        pass
    try:
        return bool(left == right)
    except Exception:
        return False


def _frame_graphics_from_document(
    document: object, frame_text: object, warnings: list[str]
) -> tuple[WriterTextFrameGraphicInfo, ...]:
    """Find document graphics whose actual anchor XText is this frame's XText."""
    try:
        container = document.getGraphicObjects()
        names = tuple(sorted(str(name) for name in container.getElementNames()))
    except Exception:
        warnings.append("text_frame_graphic_container_unavailable")
        return ()

    graphics: list[WriterTextFrameGraphicInfo] = []
    for name in names:
        prefix = "text_frame_graphic"
        try:
            graphic = container.getByName(name)
            anchor = graphic.getAnchor()
            anchor_text = anchor.getText()
            if not _same_uno_text_identity(anchor_text, frame_text):
                continue
            property_names = tuple(sorted(
                str(item.Name)
                for item in graphic.getPropertySetInfo().getProperties()
            ))
        except Exception:
            warnings.append("text_frame_graphic_anchor_unavailable")
            continue

        def read(name: str) -> object | None:
            if name not in property_names:
                return None
            try:
                return graphic.getPropertyValue(name)
            except Exception:
                warnings.append(f"{prefix}_{name.lower()}_unavailable")
                return None

        size = read("Size")
        width = getattr(size, "Width", None) if size is not None else None
        height = getattr(size, "Height", None) if size is not None else None
        width = width if type(width) is int else None
        height = height if type(height) is int else None
        graphic_url = read("GraphicURL")
        graphic_url_kind = None
        if isinstance(graphic_url, str):
            lowered = graphic_url.casefold()
            if not graphic_url:
                graphic_url_kind = "empty"
            elif lowered.startswith("vnd.sun.star.graphicobject:"):
                graphic_url_kind = "embedded"
            elif lowered.startswith("file:"):
                graphic_url_kind = "file"
            elif lowered.startswith("data:"):
                graphic_url_kind = "data"
            elif lowered.startswith("private:"):
                graphic_url_kind = "private"
            else:
                graphic_url_kind = "other"
        graphic_data = read("Graphic")
        visible_value = read("Visible")
        anchor_type_value = read("AnchorType")
        graphics.append(WriterTextFrameGraphicInfo(
            name=name,
            property_names=property_names,
            anchor_type=_safe_enum_name(anchor_type_value),
            width=width,
            height=height,
            visible=visible_value if isinstance(visible_value, bool) else None,
            graphic_url_kind=graphic_url_kind,
            graphic_data_available=(
                graphic_data is not None if "Graphic" in property_names else None
            ),
            relative_start_offset=_anchor_offset_in_text(
                frame_text, graphic, prefix, warnings
            ),
        ))
    return tuple(graphics)


def _same_uno_object(left: object, right: object) -> bool:
    if left is right:
        return True
    try:
        import uno
        are_same = getattr(uno, "areSame", None)
        if callable(are_same):
            return bool(are_same(left, right))
    except Exception:
        pass
    try:
        return bool(left == right)
    except Exception:
        return False


def _text_frame_graphic_info(
    frame_text: object,
    graphic: object,
    container_name: str,
    warning_prefix: str,
    warnings: list[str],
    coincident_field_names: tuple[str, ...] = (),
) -> WriterTextFrameGraphicInfo:
    try:
        property_names = tuple(sorted(
            str(item.Name)
            for item in graphic.getPropertySetInfo().getProperties()
        ))
    except Exception:
        property_names = ()
        warnings.append(f"{warning_prefix}_graphic_properties_unavailable")

    def read(name: str) -> object | None:
        if name not in property_names:
            return None
        try:
            return graphic.getPropertyValue(name)
        except Exception:
            warnings.append(f"{warning_prefix}_{name.lower()}_unavailable")
            return None

    size = read("Size")
    width = getattr(size, "Width", None) if size is not None else None
    height = getattr(size, "Height", None) if size is not None else None
    width = width if type(width) is int else None
    height = height if type(height) is int else None
    graphic_url = read("GraphicURL")
    graphic_url_kind = None
    if isinstance(graphic_url, str):
        lowered = graphic_url.casefold()
        if not graphic_url:
            graphic_url_kind = "empty"
        elif lowered.startswith("vnd.sun.star.graphicobject:"):
            graphic_url_kind = "embedded"
        elif lowered.startswith("file:"):
            graphic_url_kind = "file"
        elif lowered.startswith("data:"):
            graphic_url_kind = "data"
        elif lowered.startswith("private:"):
            graphic_url_kind = "private"
        else:
            graphic_url_kind = "other"
    graphic_data = read("Graphic")
    visible_value = read("Visible")
    name_value = read("Name")
    name = name_value if isinstance(name_value, str) and name_value else container_name
    return WriterTextFrameGraphicInfo(
        name=name,
        property_names=property_names,
        anchor_type=_safe_enum_name(read("AnchorType")),
        width=width,
        height=height,
        visible=visible_value if isinstance(visible_value, bool) else None,
        graphic_url_kind=graphic_url_kind,
        graphic_data_available=(
            graphic_data is not None if "Graphic" in property_names else None
        ),
        relative_start_offset=_anchor_offset_in_text(
            frame_text, graphic, warning_prefix, warnings
        ),
        coincident_field_names=coincident_field_names,
    )


def _text_frame_content_details(
    document: object, frame_text: object, warnings: list[str]
) -> tuple[tuple[WriterTextFrameFieldInfo, ...], tuple[WriterTextFrameGraphicInfo, ...]]:
    """Inventory frame fields and graphics by their actual XText anchor, never by order."""
    fields: list[WriterTextFrameFieldInfo] = []
    field_ranges: list[tuple[str, object]] = []
    paragraphs = _enumeration_items(
        frame_text, "text_frame_content_enumeration_unavailable", warnings
    )
    for paragraph_index, paragraph in enumerate(paragraphs):
        portions = _enumeration_items(
            paragraph,
            "text_frame_portion_enumeration_unavailable",
            warnings,
            optional=True,
        )
        for portion_index, portion in enumerate(portions):
            get_property = getattr(portion, "getPropertyValue", None)
            if not callable(get_property):
                continue
            try:
                portion_type = str(get_property("TextPortionType"))
            except Exception:
                continue
            if portion_type != "TextField":
                continue
            prefix = f"text_frame_{paragraph_index}_{portion_index}"
            try:
                field = get_property("TextField")
            except Exception:
                warnings.append(f"{prefix}_field_unavailable")
                continue
            if field is None:
                continue
            try:
                implementation = str(field.getImplementationName())
            except Exception:
                implementation = type(field).__name__
                warnings.append(f"{prefix}_field_implementation_name_unavailable")
            try:
                services = tuple(
                    sorted(str(item) for item in field.getSupportedServiceNames())
                )
            except Exception:
                services = ()
                warnings.append(f"{prefix}_field_services_unavailable")
            custom_name = None
            if "com.sun.star.text.TextField.DocInfo.Custom" in services:
                try:
                    custom_name = str(field.getPropertyValue("Name"))
                except Exception:
                    warnings.append(f"{prefix}_custom_field_name_unavailable")
            fields.append(WriterTextFrameFieldInfo(
                implementation_name=implementation,
                supported_services=services,
                custom_property_name=custom_name,
                relative_start_offset=_anchor_offset_in_text(
                    frame_text, field, prefix, warnings
                ),
            ))
            if custom_name:
                field_ranges.append((custom_name, portion))

    graphics: list[WriterTextFrameGraphicInfo] = []
    try:
        graphic_container = document.getGraphicObjects()
        graphic_names = tuple(sorted(
            str(name) for name in graphic_container.getElementNames()
        ))
    except Exception:
        warnings.append("text_frame_graphic_container_unavailable")
        graphic_container = None
        graphic_names = ()
    for graphic_name in graphic_names:
        try:
            graphic = graphic_container.getByName(graphic_name)
            anchor = graphic.getAnchor()
            anchor_text = anchor.getText()
        except Exception:
            warnings.append("text_frame_graphic_anchor_unavailable")
            continue
        if not _same_uno_text_identity(anchor_text, frame_text):
            continue
        coincident_fields: list[str] = []
        compare_starts = getattr(frame_text, "compareRegionStarts", None)
        if callable(compare_starts):
            try:
                graphic_start = anchor.getStart()
                for field_name, field_range in field_ranges:
                    if compare_starts(graphic_start, field_range.getEnd()) == 0:
                        coincident_fields.append(field_name)
            except Exception:
                warnings.append("text_frame_graphic_field_end_compare_unavailable")
        graphics.append(_text_frame_graphic_info(
            frame_text,
            graphic,
            graphic_name,
            f"text_frame_graphic_{len(graphics)}",
            warnings,
            tuple(coincident_fields),
        ))
    return tuple(fields), tuple(graphics)


def _text_frame_details(
    document: object, warnings: list[str]
) -> tuple[WriterTextFrameInfo, ...]:
    try:
        container = document.getTextFrames()
        names = tuple(sorted(str(name) for name in container.getElementNames()))
    except Exception:
        warnings.append("text_frame_details_unavailable")
        return ()

    details: list[WriterTextFrameInfo] = []
    for name in names:
        try:
            frame = container.getByName(name)
            properties = tuple(sorted(
                str(item.Name)
                for item in frame.getPropertySetInfo().getProperties()
            ))
            (
                anchor_type, width, height, visible, _url_kind,
                _graphic_data_available, anchor_present, anchor_length, anchor_marker_kind,
                anchor_start_offset,
            ) = _shape_metadata(document, frame, properties, "text_frame", warnings)
            text_length = None
            frame_text = None
            get_text = getattr(frame, "getText", None)
            if callable(get_text):
                try:
                    frame_text = get_text()
                    text_value = frame_text.getString()
                    text_length = len(text_value) if isinstance(text_value, str) else None
                except Exception:
                    warnings.append("text_frame_text_length_unavailable")
            contained_fields: tuple[WriterTextFrameFieldInfo, ...] = ()
            contained_graphics: tuple[WriterTextFrameGraphicInfo, ...] = ()
            if frame_text is not None:
                contained_fields, contained_graphics = _text_frame_content_details(
                    document, frame_text, warnings
                )
            details.append(WriterTextFrameInfo(
                name=name,
                property_names=properties,
                anchor_type=anchor_type,
                width=width,
                height=height,
                visible=visible,
                anchor_present=anchor_present,
                anchor_text_length_chars=anchor_length,
                text_length_chars=text_length,
                anchor_marker_kind=anchor_marker_kind,
                anchor_start_offset=anchor_start_offset,
                contained_text_fields=contained_fields,
                contained_graphic_objects=contained_graphics,
            ))
        except Exception:
            warnings.append("text_frame_properties_unavailable")
    return tuple(details)


def _custom_document_property_names_in_info_order(document: object, warnings: list[str]) -> tuple[str, ...]:
    """Return custom-property names in UNO PropertySetInfo order, without sorting."""
    try:
        properties = document.getDocumentProperties().getUserDefinedProperties()
        info = properties.getPropertySetInfo()
        return tuple(str(item.Name) for item in info.getProperties())
    except Exception:
        warnings.append("custom_document_properties_unavailable")
        return ()


def inspect_writer_document(document: object) -> WriterDocumentCatalog:
    """Return structural names and text-field metadata without document values."""
    warnings: list[str] = []
    custom_names_in_info_order = _custom_document_property_names_in_info_order(
        document, warnings
    )
    graphic_details = _graphic_object_details(document, warnings)
    text_fields = _text_fields(document, warnings)
    frame_details = _text_frame_details(document, warnings)
    return WriterDocumentCatalog(
        bookmarks=_container_names(document, "getBookmarks", warnings),
        named_ranges=_container_names(document, "getNamedRanges", warnings),
        text_sections=_container_names(document, "getTextSections", warnings),
        text_tables=_container_names(document, "getTextTables", warnings),
        text_frames=_container_names(document, "getTextFrames", warnings),
        graphic_objects=_container_names(document, "getGraphicObjects", warnings),
        document_indexes=_container_names(document, "getDocumentIndexes", warnings),
        text_fields=text_fields,
        custom_document_properties=tuple(sorted(custom_names_in_info_order)),
        custom_document_properties_in_info_order=custom_names_in_info_order,
        inspection_warnings=tuple(dict.fromkeys(warnings)),
        graphic_object_details=graphic_details,
        text_frame_details=frame_details,
    )


__all__ = [
    "WriterDocumentCatalog",
    "WriterGraphicObjectInfo",
    "WriterTextFieldInfo",
    "WriterTextFrameFieldInfo",
    "WriterTextFrameGraphicInfo",
    "WriterTextFrameInfo",
    "WriterProtectionReport",
    "inspect_writer_document",
    "inspect_writer_protection",
]

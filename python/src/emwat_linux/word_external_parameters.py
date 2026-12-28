"""Resolve, decode and safely stage WordConfig external image parameters.

Native GetCaptionItemFont selects paramId=signData, splits by the caption-item
separator, decodes each segment according to encryption, and writes qualifying
image-payload bytes to a temporary .jpg-suffixed file. ImageGear then opens the
generated path. This module keeps decoding bounded and stages files only in an
explicit caller-provided private office-session directory. It does not insert
or map Writer graphics.
"""
from __future__ import annotations

import base64
import binascii
import os
from pathlib import Path
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import unquote_to_bytes

from emwat_linux.word_config import WordDocumentConfig


class ExternalParameterResolutionError(ValueError):
    """Raised when external parameter references cannot be safely inventoried."""


@dataclass(frozen=True)
class ExternalParameterBinding:
    # Zero-based position in WordDocumentConfig.fields, not a Word Fields
    # collection ordinal and not a Writer UNO index.
    field_index: int
    field_id: str
    parameter_id: str
    present: bool
    raw_value: str = field(repr=False)
    mimetype: str | None = None
    encryption: str | None = None
    separator: str | None = None
    concater: str | None = None
    concator: str | None = None

    @property
    def value_length(self) -> int:
        return len(self.raw_value)


@dataclass(frozen=True)
class DecodedExternalParameterSegment:
    """One decoded SignData image-payload segment before native file staging.

    field_index is the zero-based XML config-field position; segment_index is
    the raw split ordinal before the native minimum-size filter. The native
    caller passes qualifying decoded data to a helper that creates a temporary
    .jpg-suffixed file with TFileStream and writes the buffer. ImageGear
    subsequently loads that generated file path.
    """

    field_index: int
    field_id: str
    parameter_id: str
    segment_index: int
    payload: bytes = field(repr=False)

    @property
    def payload_length_bytes(self) -> int:
        """Length of this decoder's byte representation, not image dimensions."""
        return len(self.payload)

    @property
    def meets_native_minimum_size(self) -> bool:
        """Byte-length proxy for the native 0x400 gate; not path-encoding proof."""
        return len(self.payload) >= 1024


def decode_external_parameter_segments(
    binding: ExternalParameterBinding,
    *,
    max_segments: int = 128,
    max_total_decoded_bytes: int = 64 * 1024 * 1024,
) -> tuple[DecodedExternalParameterSegment, ...]:
    """Decode one external SignData parameter into opaque string-segment bytes.

    Static analysis confirms the native path splits by the caption-item
    separator, then applies URL decoding (including plus-to-space) or Base64
    decoding according to encryption. The native 0x400 gate is applied to
    the decoded segment length.

    Qualifying decoded segments are image payload data, not path strings.
    Native code writes each accepted buffer to a newly created temporary file
    with a .jpg suffix; the generated path is then passed to ImageGear.
    This function only decodes and bounds the data. Use
    stage_external_parameter_segments to create request-scoped files.

    concater and concator are intentionally not used here; they remain
    distinct metadata because the verified SignData split uses its caption
    item's delimiter (represented by separator in the paired capture).
    """
    if not isinstance(binding, ExternalParameterBinding):
        raise TypeError("invalid_external_parameter_binding")
    if type(max_segments) is not int or max_segments <= 0:
        raise ValueError("max_segments_must_be_positive")
    if type(max_total_decoded_bytes) is not int or max_total_decoded_bytes <= 0:
        raise ValueError("max_total_decoded_bytes_must_be_positive")
    if not binding.present or not binding.raw_value:
        return ()
    if binding.parameter_id.casefold() != "signdata":
        raise ExternalParameterResolutionError("unsupported_external_parameter_kind")
    if len(binding.raw_value) > 64 * 1024 * 1024:
        raise ExternalParameterResolutionError("external_parameter_size_exceeded")

    encryption = (binding.encryption or "").casefold()
    if encryption not in {"base64", "urlencoded"}:
        raise ExternalParameterResolutionError(
            "unsupported_external_parameter_encryption"
        )
    separator = binding.separator or ""
    raw_segments = binding.raw_value.split(separator) if separator else [binding.raw_value]
    if len(raw_segments) > max_segments:
        raise ExternalParameterResolutionError("external_parameter_segment_count_exceeded")

    decoded: list[DecodedExternalParameterSegment] = []
    total_bytes = 0
    for segment_index, raw_segment in enumerate(raw_segments):
        try:
            if encryption == "base64":
                payload = base64.b64decode(raw_segment, validate=True)
            else:
                # Native URL decode converts '+' to a space and decodes %XX.
                payload = unquote_to_bytes(raw_segment.replace("+", " "))
        except (ValueError, binascii.Error) as exc:
            raise ExternalParameterResolutionError(
                "external_parameter_decode_failed"
            ) from exc
        total_bytes += len(payload)
        if total_bytes > max_total_decoded_bytes:
            raise ExternalParameterResolutionError(
                "total_external_parameter_decoded_size_exceeded"
            )
        decoded.append(DecodedExternalParameterSegment(
            field_index=binding.field_index,
            field_id=binding.field_id,
            parameter_id=binding.parameter_id,
            segment_index=segment_index,
            payload=payload,
        ))
    return tuple(decoded)


@dataclass(frozen=True)
class StagedExternalParameterSegment:
    """A native-compatible temporary image file owned by one office session.

    field_index is the zero-based XML config-field position. segment_index is
    the accepted-path ordinal within that field after short segments are
    skipped; source_segment_index retains the original split ordinal. Neither
    index is inherently a Word Fields ordinal or Writer twin occurrence.

    path contains the original decoded signData bytes written by the native
    staging step. Those bytes are input to ImageGear/ProcessWords, not the
    final picture inserted into Word. rasterized_path is populated only after
    a separate Linux rasterization step has produced the final JPEG/bitmap.
    """

    field_index: int
    field_id: str
    parameter_id: str
    segment_index: int
    path: Path
    payload_length_bytes: int
    source_segment_index: int | None = None
    rasterized_path: Path | None = None


def stage_external_parameter_segments(
    segments: tuple[DecodedExternalParameterSegment, ...],
    directory: str | Path,
) -> tuple[StagedExternalParameterSegment, ...]:
    """Write native-qualified image payloads to private .jpg temp files.

    Native GetCaptionItemFont calls its file writer only after the decoded
    segment reaches 0x400 bytes. The writer creates a new file and writes the
    decoded buffer; it does not interpret the buffer as a filesystem path.
    Files created here are placed in the office session's private work
    directory and are removed with that session.
    """
    if not isinstance(segments, tuple) or any(
        not isinstance(item, DecodedExternalParameterSegment) for item in segments
    ):
        raise TypeError("invalid_external_parameter_segments")
    if any(item.parameter_id.casefold() != "signdata" for item in segments):
        raise ExternalParameterResolutionError("unsupported_external_parameter_kind")
    root = Path(directory)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if root.is_symlink() or not root.is_dir():
        raise ExternalParameterResolutionError("external_parameter_stage_directory_invalid")
    if root.stat().st_mode & 0o077:
        raise ExternalParameterResolutionError("external_parameter_stage_directory_not_private")

    staged: list[StagedExternalParameterSegment] = []
    accepted_indices_by_field: dict[int, int] = {}
    try:
        for item in segments:
            if not item.meets_native_minimum_size:
                continue
            descriptor, filename = tempfile.mkstemp(
                prefix="emwat-signature-", suffix=".jpg", dir=root
            )
            path = Path(filename)
            try:
                with os.fdopen(descriptor, "wb") as stream:
                    stream.write(item.payload)
                    stream.flush()
                accepted_index = accepted_indices_by_field.get(item.field_index, 0)
                accepted_indices_by_field[item.field_index] = accepted_index + 1
                staged.append(StagedExternalParameterSegment(
                    field_index=item.field_index,
                    field_id=item.field_id,
                    parameter_id=item.parameter_id,
                    segment_index=accepted_index,
                    path=path,
                    payload_length_bytes=item.payload_length_bytes,
                    source_segment_index=item.segment_index,
                ))
            except Exception:
                path.unlink(missing_ok=True)
                raise
    except Exception as exc:
        for item in staged:
            item.path.unlink(missing_ok=True)
        if isinstance(exc, (TypeError, ValueError)):
            raise
        raise ExternalParameterResolutionError(
            "external_parameter_stage_failed"
        ) from exc
    return tuple(staged)


def resolve_external_parameter_bindings(
    config: WordDocumentConfig,
    parameters: Mapping[str, str],
    *,
    max_parameter_chars: int = 64 * 1024 * 1024,
    max_total_parameter_chars: int = 96 * 1024 * 1024,
) -> tuple[ExternalParameterBinding, ...]:
    """Bind every paramId field to its exact outer parameter value.

    Missing values are represented as present=False and empty raw text; a
    present-but-empty parameter remains distinguishable. Repeated references
    are preserved in WordConfig order, while size accounting counts each
    distinct outer parameter only once.

    Fields are read structurally without decoding unrelated field payloads.
    The separator, concater, and concator attributes remain independent. This
    resolver only captures bindings; callers explicitly invoke
    decode_external_parameter_segments for the verified signData decoding path.
    No concatenation is performed by this resolver.
    """
    if not isinstance(config, WordDocumentConfig):
        raise TypeError("invalid_word_document_config")
    if not isinstance(parameters, Mapping):
        raise TypeError("outer_parameters_must_be_mapping")
    if type(max_parameter_chars) is not int or max_parameter_chars <= 0:
        raise ValueError("max_parameter_chars_must_be_positive")
    if type(max_total_parameter_chars) is not int or max_total_parameter_chars <= 0:
        raise ValueError("max_total_parameter_chars_must_be_positive")
    if any(not isinstance(key, str) or not isinstance(value, str)
           for key, value in parameters.items()):
        raise ExternalParameterResolutionError("outer_parameters_must_be_text")

    bindings: list[ExternalParameterBinding] = []
    accounted_parameters: set[str] = set()
    total_chars = 0
    for index, field_node in enumerate(config.fields):
        attrs = field_node.attributes
        parameter_id = attrs.get("paramId")
        if not parameter_id:
            continue
        present = parameter_id in parameters
        raw_value = parameters[parameter_id] if present else ""
        if len(raw_value) > max_parameter_chars:
            raise ExternalParameterResolutionError("external_parameter_size_exceeded")
        if present and parameter_id not in accounted_parameters:
            total_chars += len(raw_value)
            accounted_parameters.add(parameter_id)
            if total_chars > max_total_parameter_chars:
                raise ExternalParameterResolutionError("total_external_parameter_size_exceeded")
        bindings.append(ExternalParameterBinding(
            field_index=index,
            field_id=field_node.field_id,
            parameter_id=parameter_id,
            present=present,
            raw_value=raw_value,
            mimetype=attrs.get("mimetype"),
            encryption=attrs.get("encryption"),
            separator=attrs.get("separator"),
            concater=attrs.get("concater"),
            concator=attrs.get("concator"),
        ))
    return tuple(bindings)


__all__ = [
    "DecodedExternalParameterSegment",
    "StagedExternalParameterSegment",
    "ExternalParameterBinding",
    "ExternalParameterResolutionError",
    "decode_external_parameter_segments",
    "stage_external_parameter_segments",
    "resolve_external_parameter_bindings",
]

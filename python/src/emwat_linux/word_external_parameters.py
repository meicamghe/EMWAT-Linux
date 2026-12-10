"""Resolve and decode WordConfig external parameters using verified native rules.

Binding is metadata-only by default. The explicit image-segment decoder mirrors
the native signData path: split by separator, URL-decode or Base64-decode each
segment, and expose the native 1024-byte acceptance threshold.
"""
from __future__ import annotations

import base64
import binascii
from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import unquote_to_bytes

from emwat_linux.word_config import WordDocumentConfig


class ExternalParameterResolutionError(ValueError):
    """Raised when external parameter references cannot be safely inventoried."""


@dataclass(frozen=True)
class ExternalParameterBinding:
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
    field_index: int
    field_id: str
    parameter_id: str
    segment_index: int
    payload: bytes = field(repr=False)

    @property
    def payload_length_bytes(self) -> int:
        return len(self.payload)

    @property
    def meets_native_minimum_size(self) -> bool:
        return len(self.payload) >= 1024


def decode_external_parameter_segments(
    binding: ExternalParameterBinding,
    *,
    max_segments: int = 128,
    max_total_decoded_bytes: int = 64 * 1024 * 1024,
) -> tuple[DecodedExternalParameterSegment, ...]:
    """Decode one external image parameter into native-style image segments.

    Static analysis of GetCaptionItemFont and SetFieldValue confirms that the
    native path splits by the field separator, then applies either
    urlencoded decoding (including plus-to-space) or base64 decoding to each
    segment. The native image path rejects decoded segments shorter than 1024
    bytes before writing JPG files. This helper returns short segments with
    meets_native_minimum_size=False so callers can skip them without losing
    diagnostic evidence.

    concater and concator are intentionally not used here; they remain
    distinct metadata because this verified signData path uses separator.
    """
    if not isinstance(binding, ExternalParameterBinding):
        raise TypeError("invalid_external_parameter_binding")
    if type(max_segments) is not int or max_segments <= 0:
        raise ValueError("max_segments_must_be_positive")
    if type(max_total_decoded_bytes) is not int or max_total_decoded_bytes <= 0:
        raise ValueError("max_total_decoded_bytes_must_be_positive")
    if not binding.present or not binding.raw_value:
        return ()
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
                payload = base64.b64decode(raw_segment.strip(), validate=True)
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
    The separator, concater, and concator attributes remain independent. No
    Base64/URL decoding or concatenation is performed because native signData
    composition has not yet been proven.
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
    "ExternalParameterBinding",
    "ExternalParameterResolutionError",
    "decode_external_parameter_segments",
    "resolve_external_parameter_bindings",
]

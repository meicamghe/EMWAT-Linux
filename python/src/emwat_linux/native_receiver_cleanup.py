"""Ordered, evidence-backed normalization of native receiver collections.

This mirrors only the recovered ShowRecAndCcOptionForm sequence: synthesize
 tokenizedReceivers from adjacent Receivers pairs when absent; trim blank
entries from the four configured receiver/dependency collections; and remove
the first remaining item from each CC collection. tokenizedReceivers is not
trimmed by that cleanup loop. This pure helper is not wired into production.
"""
from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Iterable

from emwat_linux.native_receiver_collections import (
    build_tokenized_receivers_fallback,
    drop_native_cc_collection_first_item,
)


def _text_items(values: Iterable[str], *, name: str) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)):
        raise TypeError(f"{name}_must_be_iterable_of_text")
    try:
        items = tuple(values)
    except TypeError as exc:
        raise TypeError(f"{name}_must_be_iterable_of_text") from exc
    if any(not isinstance(item, str) for item in items):
        raise TypeError(f"{name}_items_must_be_text")
    return items


_ASCII_CONTROL_AND_SPACE = "".join(chr(value) for value in range(0x21))


@dataclass(frozen=True)
class NativeReceiverCollections:
    receivers: tuple[str, ...]
    tokenized_receivers: tuple[str, ...]
    receiver_deps: tuple[str, ...]
    cc_receivers: tuple[str, ...]
    cc_receiver_deps: tuple[str, ...]


def _trim_native_blank_items(values: Iterable[str], *, name: str) -> tuple[str, ...]:
    items = _text_items(values, name=name)
    return tuple(item for item in items if item.strip(_ASCII_CONTROL_AND_SPACE))


def normalize_native_receiver_collections(
    *,
    receivers: Iterable[str],
    tokenized_receivers: Iterable[str],
    receiver_deps: Iterable[str],
    cc_receivers: Iterable[str],
    cc_receiver_deps: Iterable[str],
) -> NativeReceiverCollections:
    """Apply the recovered native collection sequence without merging groups."""
    source_receivers = _text_items(receivers, name="receivers")
    supplied_tokenized = _materialize_text_items(
        tokenized_receivers, name="tokenized_receivers"
    )
    tokenized = build_tokenized_receivers_fallback(
        source_receivers, supplied_tokenized
    )
    clean_receivers = _trim_native_blank_items(
        source_receivers, name="receivers"
    )
    clean_receiver_deps = _trim_native_blank_items(
        receiver_deps, name="receiver_deps"
    )
    clean_cc_receivers = drop_native_cc_collection_first_item(
        _trim_native_blank_items(cc_receivers, name="cc_receivers")
    )
    clean_cc_receiver_deps = drop_native_cc_collection_first_item(
        _trim_native_blank_items(cc_receiver_deps, name="cc_receiver_deps")
    )
    return NativeReceiverCollections(
        receivers=clean_receivers,
        tokenized_receivers=tokenized,
        receiver_deps=clean_receiver_deps,
        cc_receivers=clean_cc_receivers,
        cc_receiver_deps=clean_cc_receiver_deps,
    )


__all__ = ["NativeReceiverCollections", "normalize_native_receiver_collections"]

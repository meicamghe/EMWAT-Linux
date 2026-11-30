"""Pure helpers for the recovered native receiver tokenization fallback.

These helpers operate on already-decoded strings and are not wired into the
production request path. They intentionally preserve whitespace and values.
"""
from __future__ import annotations

from collections.abc import Iterable


def _materialize_text_items(values: Iterable[str], *, name: str) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)):
        raise TypeError(f"{name}_must_be_iterable_of_text")
    try:
        items = tuple(values)
    except TypeError as exc:
        raise TypeError(f"{name}_must_be_iterable_of_text") from exc
    if any(not isinstance(item, str) for item in items):
        raise TypeError(f"{name}_items_must_be_text")
    return items


def build_tokenized_receivers_fallback(
    receivers: Iterable[str],
    tokenized_receivers: Iterable[str],
) -> tuple[str, ...]:
    """Mirror ShowRecAndCcOptionForm's empty-token-list fallback.

    If tokenized_receivers already contains entries, they are returned
    unchanged. Otherwise, receivers are grouped in adjacent pairs and each
    pair is joined with U+2020 DAGGER. An odd final item is retained alone.
    The native code performs blank-item trimming on the source collections
    later; this helper deliberately does not trim, normalize, or decode text.
    """
    source = _materialize_text_items(receivers, name="receivers")
    tokenized = _materialize_text_items(
        tokenized_receivers,
        name="tokenized_receivers",
    )
    if tokenized:
        return tokenized

    result: list[str] = []
    for index in range(0, len(source), 2):
        if index + 1 < len(source):
            result.append(source[index] + "\u2020" + source[index + 1])
        else:
            result.append(source[index])
    return tuple(result)


def drop_native_cc_collection_first_item(trimmed_items: Iterable[str]) -> tuple[str, ...]:
    """Mirror the native post-trim first-item removal for both CC collections.

    The caller must pass the collection after the separate native blank-item
    cleanup step. The native code removes index zero whenever the collection
    is nonempty. This helper does not infer why that first item is removed.
    """
    items = _materialize_text_items(trimmed_items, name="trimmed_cc_items")
    return items[1:] if items else ()


__all__ = [
    "build_tokenized_receivers_fallback",
    "drop_native_cc_collection_first_item",
]

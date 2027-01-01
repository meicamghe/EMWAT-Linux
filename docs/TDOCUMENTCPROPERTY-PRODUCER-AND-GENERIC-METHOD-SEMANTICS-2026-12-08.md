# TDocumentCProperty producer and generic dictionary method semantics — 2026-12-08

## Result

The producer for `TWordViwer +0x64` is no longer unresolved.

Two application-level procedures populate the map:

1. `TWordViwer.FillPrintOptionForm` at `0x004D1808`: one confirmed call to `0x004D3B78` at `0x004D1948`.
2. `TWordViwer.FillPrintDocFields` at `0x004CB638`: four confirmed calls to `0x004D3B78` at `0x004CBA22`, `0x004CBE54`, `0x004CC25D`, and `0x004CC6BA`.

The call sites pass:
- `EAX = TWordViwer+0x64` dictionary;
- `EDX = key string` prepared by the caller;
- `ECX = newly constructed TDocumentCProperty object`.

The `FillPrintDocFields` construction branches allocate the class referenced by `0x004B0550`, assign the object `Index` member at `+0x04`, assign its `Prop` member at `+0x08`, and then pass the object and key to `0x004D3B78`. The three visible constructor sites are at `0x004CB8EA`, `0x004CBD1C`, and `0x004CC582`; the fourth insertion call is in a separate branch later in the same procedure.

## Corrected generic method semantics

The TD32 decorated method names for this generic dictionary instantiation are misleading at several addresses. The decoded method bodies and call argument flow support these actual roles:

| VA | TD32 label | Body-confirmed role | Evidence |
|---|---|---|---|
| `0x004D348C` | `GetItem` | Hash-to-initial-bucket calculation using the configured comparer | Calls comparer interface slot `+0x10`, masks to bucket capacity |
| `0x004D33DC` | `Hash` | Bucket lookup / key equality probe; returns found index or complemented free-slot index | Iterates buckets, compares stored hash and invokes comparer equality slot `+0x0C` |
| `0x004D3DF8` | `ContainsValue(TDocumentCProperty)` | `ContainsKey(UnicodeString)` | Caller passes the key string; body uses bucket lookup and returns true when index is nonnegative |
| `0x004D34B0` | `SetItem(UnicodeString,TDocumentCProperty)` | `GetItem(UnicodeString)` | Body resolves the key and returns the bucket's value pointer at offset `+0x08` |
| `0x004D3B78` | `Remove(UnicodeString)` | `Add(UnicodeString,TDocumentCProperty)` | Receives key plus object in ECX; requires the key to be absent, raises on an existing key, and calls `DoSetValue` for the free bucket |
| `0x004D35B4` | `DoSetValue` | Writes hash, key and value into the selected bucket and increments dictionary count | Full 78/78-byte body decoded; invokes key/value notifications |

### Why 0x004D3B78 is Add, not Remove

The complete body at `0x004D3B78–0x004D3BE1`:
1. Saves the third register argument (the `TDocumentCProperty` object).
2. Computes the initial bucket from the key.
3. Runs the bucket/key lookup.
4. Raises the duplicate-key exception path when the key is already present.
5. For a missing key, complements the negative free-slot result and calls `0x004D35B4` with the hash, key and object value.

The `DoSetValue` body at `0x004D35B4–0x004D3601` writes:
- hash code at bucket offset `+0x00`;
- key string at bucket offset `+0x04`;
- `TDocumentCProperty` value pointer at bucket offset `+0x08`;
- then increments the dictionary item count and invokes key/value notification callbacks.

That is the insertion path. The old TD32 `Remove` label must not be used to classify this call.

### Why 0x004D3DF8 is ContainsKey and 0x004D34B0 is GetItem

`0x004D3DF8` accepts a UnicodeString key, invokes the bucket lookup helper, and returns whether the resulting index is nonnegative. It does not scan values or compare a `TDocumentCProperty` object.

`0x004D34B0` accepts a UnicodeString key, resolves its bucket, and returns the stored value pointer from bucket offset `+0x08`. It does not assign a new value.

This changes the interpretation of the existing `FillImageField` and `FillPrintDocFields` call sites: they test whether a key exists and retrieve the associated `TDocumentCProperty` object.

## Updated +0x64 lifecycle

The current evidence-backed lifecycle is:

1. `TWordViwer` constructor initializes `+0x64` as a dictionary of `UnicodeString -> TDocumentCProperty`.
2. `GetDocFieldName` invokes `FillPrintOptionForm`, which inserts option-form entries into `+0x64`.
3. `GetDocFieldName` then invokes `FillPrintDocFields`, which resolves Word fields and inserts additional `TDocumentCProperty` entries into the same map.
4. `GetDocFieldName` enumerates the remaining keys after both population/filter passes and sets `+0xF0` when a remaining key compares equal to `RtlDate`.
5. `FillImageField` and other consumers query `+0x64` by key and retrieve the associated object/index.
6. `FillPrintOptionForm` and `FillPrintDocFields` also contain removal/reconciliation paths; do not infer that every key is permanently retained.

The `+0x64`, `+0x68`, and `+0x6C` dictionaries remain distinct. This finding does not merge their key/index domains.

## Evidence artifacts

- First full runtime-map artifact: workflow run [48018949856](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48018949856), artifact `16149810237`.
- Extended dictionary-helper artifact: workflow run [48019989084](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48019989084), artifact `16149367266`.
- The extended artifact includes complete bodies for `0x004D35B4`, `0x004D3604`, `0x004D33DC`, and `0x004D348C`, plus callers and the full `FillPrintDocFields` procedure.

## What this does not prove

- The exact WordXP type-library names behind every COM vtable slot in `FillPrintDocFields`.
- The complete semantic meaning and source of every key string and `Prop` member across all branches.
- A general-purpose Word Field.Result text setter in `FillImageField`.
- A universal WordConfig-to-Writer mapping or UNO property target.
- Real Almas, Word, LibreOffice, printer or scanner runtime acceptance.

Do not infer a production Writer target from the newly resolved map producer alone. Keep `letterId` separate from `LetterRegistrationNo`, and keep the date/number transform behind the existing post-filter `RtlDate` gate.



## Constructor source refinement — 2026-12-08

The four `FillPrintDocFields` insertion branches now have a narrower source boundary:
- `TDocumentCProperty.Index` at object offset `+0x04` is assigned from a local string through helper `0x00403498`, which returns an integer.
- `TDocumentCProperty.Prop` at object offset `+0x08` is assigned from a local string through helper `0x00403528`.
- The local strings are built through formatting/variant helpers around `0x00403488`, `0x004034E0`, `0x00403558`, and `0x00403550`; the format constants at `0x004CCB38`, `0x004CCB44`, `0x004CCB60`, and `0x004CCB6C` are queued for decoding in the next trace.

This establishes that the constructor stores a string-like `Prop` value and derives the integer `Index` from a converted local string. It does not yet establish the business meaning of the Prop string or whether Index is a Word custom-property ordinal, a Word field ordinal, or a request/XML field index in every branch.


## 2026-12-26 correction — AddCustomDocPropertiesToDic and FillImageField consumer

The 2026-12-26 trace artifact `emwat-signature-xml-trace` (run `51903254673`, artifact `17894514423`) adds a second producer path and narrows the consumer semantics:

- The `TDocumentCProperty` VMT field table identifies `Index` at `+0x04` and `Prop` at `+0x08`. The similarly named `TXmlWordConfigField` has a distinct `Index` / `Field` layout.
- `AddCustomDocPropertiesToDic` (`0x004D1454`) iterates XML child nodes. For the equals-delimited branch it constructs `TDocumentCProperty`, stores the child-node ordinal in `Index`, stores the parsed property string in `Prop`, and inserts the object into `TWordViwer+0x64` (`docCustomDocumentProperties`). The non-equals branch constructs `TXmlWordConfigField` and populates `+0x68`.
- This proves the Index domain for this producer only: it is the XML child-node ordinal. `FillPrintDocFields` is another producer, so no universal Index interpretation is claimed.
- `FillImageField` queries `+0x64` by key. If present, it reads Index, emits a type-`0x11` structured record through the shared global interface, and exits. The same global interface is used by other log calls; this is not evidence of a picture-insertion event.
- If the key is absent, the fallback path gets the supplied `TStringList.Text`, sets the Word field-result Range text, locks the field, and restores document protection.

Accordingly, do not interpret `TDocumentCProperty.Index` as a Word Fields ordinal, signData segment ordinal, or Writer graphic index. The earlier conclusion that this value selected the image-list item was too broad and is superseded. The separate `FieldsList` / `ImgFieldsList` descriptor mapping and the `signText` field-ID selection remain the relevant image-list crosswalk.

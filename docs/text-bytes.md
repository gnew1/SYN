# SYN text and bytes 0.15

Text is an exact sequence of Unicode scalar values, strict UTF-8 at most 16384 bytes. No implicit normalization. Bytes are immutable, at most 16384 octets, externally encoded as even lowercase hexadecimal JSON strings. ListText: max 256 elements and 262144 UTF-8 bytes total. Text literal syntax is a JSON quoted string; Bytes construction uses hex_decode or utf8_encode. Graph 0.1 unchanged. Text lists support list/map/filter/fold. Schema fields, contracts and compiler support these types.

| Operation | Signature | Meaning |
|---|---|---|
| len_text | (Text) → Int | Number of Unicode scalars. |
| utf8_len | (Text) → Int | UTF-8 byte length. |
| eq_text | (Text, Text) → Bool | Exact equality without normalization. |
| lt_text | (Text, Text) → Bool | Unicode scalar lexicographic order. |
| concat_text | (Text, Text) → Text | Bounded concatenation. |
| slice_text | (Text, Int, Int) → Text | Checked half-open scalar indices. |
| contains_text | (Text, Text) → Bool | Exact substring membership. |
| starts_text | (Text, Text) → Bool | Exact prefix. |
| ends_text | (Text, Text) → Bool | Exact suffix. |
| ascii_id | (Text) → Bool | Restricted portable ASCII identifier, not full GNEW identity validation. |
| hex64 | (Text) → Bool | 64 lowercase hex characters. |
| utf8_encode | (Text) → Bytes | Strict UTF-8 encoding. |
| utf8_decode | (Bytes) → Text | Strict UTF-8 decoding. |
| hex_encode | (Bytes) → Text | Lowercase hex within Text limit. |
| hex_decode | (Text) → Bytes | Even lowercase hex, no whitespace. |
| len_bytes | (Bytes) → Int | Octet count. |
| eq_bytes | (Bytes, Bytes) → Bool | Exact equality, not constant time. |
| concat_bytes | (Bytes, Bytes) → Bytes | Bounded byte concatenation. |
| slice_bytes | (Bytes, Int, Int) → Bytes | Checked half-open byte indices. |
| sha256_bytes | (Bytes) → Bytes | SHA-256 of exact bytes; no authentication. |
| len_list_text | (ListText) → Int | Number of elements. |
| get_text | (ListText, Int) → Text | Checked zero-based access. |
| push_text | (ListText, Text) → ListText | Append within bounds. |
| unique_text | (ListText) → ListText | Distinct values in first occurrence order. |
| sort_text | (ListText) → ListText | Unicode scalar lexicographic order. |
| contains_list_text | (ListText, Text) → Bool | Exact membership. |

SHA-256 is standard hashlib digest of exact bytes, not signatures, encryption or GNEW canonical domain-separated hashing. ASCII identifier predicate is a restricted subset, not imported GNEW validation. Equality does not promise constant time. Abstract fuel is not physical energy. Input decode and host memory are not fully metered.

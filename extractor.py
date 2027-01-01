import pymupdf as fitz

from demo_data import DOCS, FIELDS


def extract(kind, content, metadata=None):
    metadata = metadata if metadata is not None else {}
    metadata.update(
        method="PDF inspection",
        model=None,
        evidence_checked=False,
        fields_extracted=0
    )

    if not content:
        return {}, "Missing document"

    if len(content) > 10_000_000:
        return {}, "Document exceeds demo limits"

    try:
        with fitz.open(stream=content, filetype="pdf") as doc:

            if len(doc) > 20:
                return {}, "Document exceeds demo limits"

            text = "\n".join(
                page.get_text() for page in doc
            )

    except Exception:
        return {}, "Unreadable PDF"

    # Image-only PDFs may still be interpreted by Gemini.
    # Preserve the original PDF for multimodal extraction.

    # Method 1: Deterministic extraction
    if DOCS[kind] in text.upper():

        values = {}

        for line in text.splitlines():

            key, sep, val = line.partition(":")

            if sep and key.strip().lower() in FIELDS[kind]:

                key = key.strip().lower()
                val = val.strip()

                if key in values and values[key] != val:
                    return {}, "Conflicting extracted values"

                values[key] = val

        if all(values.get(k) for k in FIELDS[kind]):
            metadata.update(
                method="Deterministic parser",
                fields_extracted=len(values)
            )
            return values, None

    # Reject known incorrect document types.
    for other_kind, heading in DOCS.items():

        if other_kind != kind and heading in text.upper():
            return {}, "Incorrect document type uploaded"

    # Method 2: AI-assisted extraction for unfamiliar layouts
    try:
        from ai_extractor import extract_with_gemini

        return extract_with_gemini(
            kind,
            text,
            metadata,
            pdf_bytes=content
        )

    except Exception:
        return {}, "Document format unsupported; manual review required"
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "independent_tests_v2"

def independent_scenario(n):
    n = int(n)
    if not 1 <= n <= 10:
        raise ValueError("Scenario must be between 1 and 10")

    text = (ROOT / "README.md").read_text(encoding="utf-8")
    sections = re.split(r"(?m)^### TC(\d{2})\s*$", text)
    cases = {
        int(sections[i]): sections[i + 1]
        for i in range(1, len(sections), 2)
    }

    submission = dict(re.findall(
        r"- `(\w+)` = `([^`]*)`", cases[n]
    ))

    if len(submission) != 14:
        raise ValueError(f"TC{n:02d}: incomplete submission data")

    folder = ROOT / "documents" / f"TC{n:02d}"

    filenames = {
        "gst_certificate": "gst_registration_sheet.pdf",
        "pan_document": "delivery_note_wrong_type.pdf"
                        if n == 6 else "pan_information_sheet.pdf",
        "bank_proof": "bank_confirmation_letter.pdf",
    }

    documents = {
        k: (folder / name).read_bytes()
        if (folder / name).is_file() else None
        for k, name in filenames.items()
    }

    return {
        "submission": submission,
        "documents": documents,
        "filenames": filenames,
        "previous_application_id":
            "SEED-INDEPENDENT-PRIOR" if n == 5 else None,
    }

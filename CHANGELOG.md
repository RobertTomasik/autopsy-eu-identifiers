# Changelog

## 1.8 — first public release candidate

- Reuse Keyword Search's indexed text, including its OCR results; remove independent OCR.
- Provide an optional direct-file mode without OCR.
- Add non-blocking history and incomplete-text warnings, optional file tags, context and configurable per-type count limits.
- Read text in portions instead of truncating at the former 20 MiB reading limit.
- Filter by country and by person, business or bank account identifier group.
- Remove confidence-level labels.
- Add a dedicated Identyfikatory data artifact type for standard Autopsy reports.
- Retain exact duplicate protection on identical reruns and provide an ingest summary.
- Add bilingual documentation, test files, source licensing and third-party notices for public distribution.

Implementation independently exercised in Windows Autopsy 4.23.1 on small test cases. The release packaging adds documentation and licensing without functional code changes.

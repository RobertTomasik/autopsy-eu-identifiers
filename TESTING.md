# Verification — version 1.8

## Autopsy acceptance tests performed on Windows, Autopsy 4.23.1

| Check | Result |
|---|---|
| Python module appears in ingest list; new configuration controls work | Passed |
| Keyword Search + OCR + Embedded File Extractor, then module on a PNG and an image-only PDF | Passed: 8 artifacts (4 per image: PESEL, NIP, REGON, NRB) |
| Files tagged by detected identifier type | Passed |
| Result types available in Autopsy Report wizard | Passed |
| Ingest summary: three eligible files, two searchable images, one parent PDF with a searched image; no errors or truncation | Passed |
| Built-in Excel Report | Passed: worksheet Identyfikatory contains 8 rows; 26-digit NRB preserved as text; Tagged Files contains 8 tags |
| Direct reading mode without Keyword Search, on TXT/PNG/image-only PDF | Passed: 4 expected Polish identifiers in TXT; both scans tagged as not searched due to missing text |
| Optional context and source-of-text field | Passed |
| Identical repeat ingest | Passed: no duplicate artifacts |
 
Results refer to the small sample data, not a forensic accuracy certification. The acceptance tests were performed on the functionally identical 1.8 implementation prior to publication documentation and license-notice additions.

## Reproduce

Use a **new disposable test case**. Example files are `IdentyfikatoryUE/test_ue.txt` and the PNG/PDF under `IdentyfikatoryUE/material_testowy/`. Both images contain the same four sample values. The PDF has no text layer.

1. For the index workflow, add the PNG and PDF as Logical Files. Run File Type Identification, Embedded File Extractor and Keyword Search. In Keyword Search, turn on OCR and Add text to Solr Index and disable restrictions that would exclude the small example PDF or image.
2. Wait for that ingest to finish. Run Identyfikatory UE separately, choose the index mode, select only Poland (PL) and all three identifier categories. Expect eight hits if OCR reads every digit correctly: four in the PNG and four in the extracted image of the PDF.
3. Generate an Excel report including all Identyfikatory results. Verify the eight rows and that the bank account values are strings containing all 26 digits.
4. Create another new case, add TXT, PNG and PDF, and run File Type Identification plus Identyfikatory UE only, this time in direct-file mode. Select PL, all three categories, missing-text tags and optional context. Expect four hits in TXT and two missing-text file tags for the scans. Check the context and source fields.
5. Rerun with exactly the same configuration. Expect no duplicate artifacts and zero newly stored results reported in the summary.

## Automated tests

Under `IdentyfikatoryUE/testy/`:

- `test_detector.py`: run with CPython 3 or Jython 2.7 (e.g. `python IdentyfikatoryUE/testy/test_detector.py`). Regression tests cover PL and selected non-PL examples, category/country filtering, validation, chunk boundaries, data beyond 20 MiB, context, deduplication and per-type result limits.
- `test_integration_jython.py`: run with Jython 2.7.3; exercises Swing controls and a simulated Autopsy API. This is not a replacement for the real Autopsy acceptance tests.

## Not yet independently verified in real Autopsy

- HTML report output.
- Complete list of foreign identifier schemes.
- Large real-world datasets and production-scale performance.
- Warning when Keyword Search has never run and truncation messages at a configured limit.
- Autopsy versions other than 4.23.1 and systems other than Windows.

Never use real evidence for public bug reproduction or publish case data. The example numbers are standalone test values and not associated with identified persons.

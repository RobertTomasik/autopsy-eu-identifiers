# Autopsy EU Identifiers (Identyfikatory UE)

[Polska wersja dokumentacji](README.pl.md)

**Version 1.8 — independently developed Autopsy ingest module**

Autopsy EU Identifiers searches documents for candidate personal, business and bank-account identifiers. It checks number formats and available check-digit algorithms using the bundled `python-stdnum` library. It can reuse text already extracted by Autopsy's Keyword Search module, including OCR text, or read files directly without OCR.

**Project author and maintainer:** Robert Tomasik. Created as a private initiative, with implementation assistance from Claude and ChatGPT. This independent project is not an official Autopsy, police or Europol product.

## Requirements

- Tested in Autopsy **4.23.1 on Windows**, using its bundled Jython 2.7 environment.
- Other Autopsy versions and platforms have not yet been tested.
- The module interface is in Polish. This documentation is bilingual.
- No separate Python or OCR installation is required for the module itself. Autopsy's OCR must be configured separately if scanned documents are to be indexed.

## Install

1. Download the installable ZIP from this repository's **Releases** section (version 1.8), and extract it.
2. Open **Tools → Python Plugins** in Autopsy to locate the Python modules directory. On Windows this is typically `%APPDATA%\autopsy\dev\python_modules`.
3. Close Autopsy. If an earlier version of this module is present, back up the old folder outside the Python modules directory and remove that old folder, including its generated class files.
4. Copy the entire `IdentyfikatoryUE` folder into the Python modules directory. The folder must contain `IdentyfikatoryUE.py`, `wykrywanie_ue.py` and the bundled `stdnum` directory. Do not copy the repository root or the ZIP itself into the plugins directory.
5. Restart Autopsy. Select **Identyfikatory UE** in the ingest module list.

The installable archive also includes example files and regression tests; these are not evidence and should not be added to a real case unless you deliberately want to test the module.

## Use

### Recommended workflow: reuse Keyword Search's indexed text

First run **File Type Identification**, **Embedded File Extractor** and **Keyword Search**. For scans, enable OCR and text indexing into Solr, and check Keyword Search's PDF/image size restrictions. Wait for the ingest job to finish.

Then run **Identyfikatory UE** on the same data source. Choose:

| Polish setting | Meaning |
|---|---|
| Tekst z Keyword Search (domyślnie) | Use the indexed text. Does not read original files or run OCR again. |
| Otwieraj pliki (bez OCR) | Read text from files themselves, without OCR. |
| Taguj pliki bez tekstu / z niepełnym odczytem | Tag files with missing or incomplete text. |
| Zapisuj kontekst | Save up to 40 characters on each side of the first matching occurrence, with normalized whitespace. Off by default. |
| Limit różnych numerów na rodzaj i plik | Maximum distinct identifiers stored per identifier type and file. Default: 5,000. |
| Identyfikatory osób | Personal identifiers. |
| Identyfikatory firm | Business/tax identifiers. |
| Rachunki bankowe | Bank account identifiers. |
| Państwa | Select one or more EU member states. |

The module warns if the case history cannot establish a completed Keyword Search ingest for that data source. Completion does not guarantee complete OCR or indexing. Running the two modules sequentially is recommended.

### Alternative workflow: read files

Select **Otwieraj pliki (bez OCR)**. The module uses Autopsy's text extractors for eligible documents and a fallback for ordinary text files. Images and image-only PDFs are not OCR-processed by the module. Optionally tag files that could not be searched.

## Results and reports

- File tags are created for the detected identifier types, e.g. PESEL, NIP, REGON, RACHUNEK, IBAN, VAT, numer osobisty, numer podatkowy.
- **Data Artifacts → Identyfikatory** contains the identifier value as text, type, country or countries, matching validation rules, file path, text source and optional context.
- An ingest message summarizes the scan, including missing/incomplete text, errors and truncated results.
- In **Generate Report → Excel Report**, choose **All Results → Choose Result Types → Identyfikatory**. Autopsy creates a worksheet named **Identyfikatory**, and file tags are also visible in **Tagged Files**. The report's artifact-level **Tags** column may be empty because the module tags files, not individual artifacts.
- The Excel report has been verified to preserve complete 26-digit Polish bank account numbers as text. HTML reporting uses Autopsy's built-in report mechanism but was not separately acceptance-tested.
- Exact duplicate artifact entries are not added on identical reruns. Previous artifacts are retained; changing countries or context choices can affect subsequent results, and old results are not retroactively rewritten.

## Coverage and limitations

The module supports selection of the 27 EU member states, but **does not implement every identifier scheme in every member state**. For Poland it checks PESEL, NIP, nine-digit REGON and Polish NRB; it also checks EU IBAN, VAT and selected national personal/business number schemes. See `wykrywanie_ue.py` for the precise implemented rules. Some identifier formats can satisfy multiple national algorithms.

A match indicates that the number is consistent with the implemented format and validation rules. It does **not** establish that the number has been issued, is currently valid, belongs to any particular person or organization, or is relevant to the case. False positives and missed identifiers are possible. The module does not perform registry lookups or transmit examined data. It does not run OCR independently. OCR errors, skipped extraction, incomplete indexing, unsupported document types and the configured storage limit may affect results.

For scanned PDFs, a match may be associated with an extracted image rather than the parent PDF; its path identifies the source document. The absence of a missing-text tag on a PDF with an extracted image does not establish that every page was examined.

Identifiers and context may contain personal data. Only process authorized evidence, protect the case database and reports, and independently verify significant findings. Test numbers are standalone examples, not records of known persons or cases; a format-valid number could coincidentally be assigned in reality.

## Testing

See [TESTING.md](TESTING.md) for reproduction steps and the scope of actual verification. Tested on small examples in Autopsy 4.23.1; broader performance, foreign identifier coverage in Autopsy, other versions and the HTML report need further validation.

When reporting a problem, include the Autopsy version, ingest settings, expected and actual behavior, and a reproducible synthetic example. Never attach real case data, logs containing personal information, or forensic reports to a public issue.

## License and dependencies

Project code and documentation are offered under the [Apache License 2.0](LICENSE), except for the separately licensed third-party component below. Bundled `python-stdnum` 1.20 is distributed under LGPL-2.1-or-later; its source and original license notices are included. See [NOTICE](NOTICE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

The module is provided as-is, with no guarantee of forensic completeness or correctness. Verify results against the source material.

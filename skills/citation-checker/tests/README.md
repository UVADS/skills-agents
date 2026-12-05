# Tests

These files are for developing the skill, not for using it.

- `make_fixtures.py OUTDIR` builds the same manuscript in five formats (LaTeX with `\input` and a .bib, Quarto, Word with Zotero fields, Word with superscript numbers, and an author-year PDF made with LibreOffice). `content.py` is the answer key: one fabricated reference, one retracted paper, one wrong DOI, one wrong year, one misattributed claim and one wrong statistic, plus correct citations.
- `make_hard_fixtures.py OUTDIR` builds the two harder manuscripts used by `evals/docx-vancouver-large` (a 46-reference Vancouver review in Word with typed citations) and `evals/quarto-subtle-miscitations` (a Quarto write-up whose problems are mostly in how sources are used, plus books, software, a dataset and a web page). The correct references come from their Crossref or DataCite records; the comments in the script mark each planted error. Needs python-docx.
- `mock_lookup.py WORKDIR` runs `lookup_references.py` against canned Crossref/OpenAlex/arXiv responses, so the matching and flagging logic can be tested with no network.

```bash
python3 tests/make_fixtures.py /tmp/cc_fixtures
python3 scripts/extract_manuscript.py /tmp/cc_fixtures/pdf/manuscript.pdf --out /tmp/cc_run
python3 tests/mock_lookup.py /tmp/cc_run
python3 scripts/build_report.py /tmp/cc_run
```

Expected from the mock run: 1 not found (Henderson & Okafor), 1 retracted (Wakefield), 1 DOI mismatch (Ioannidis), a wrong year for Benjamini & Hochberg, a minor duplicate-DOI warning (the wrong Ioannidis DOI is LeCun's), and, for the PDF, a missing reference (Smith 2020) and an uncited entry (Zhang & Kumar).

The `.bib` that `make_fixtures.py` writes has a missing comma after the `eprint` field of `vaswani2017` and a `%`-commented `@fake` entry. Both are deliberate: they test the BibTeX lint, which reports them as `bib_syntax` problems.

The harder cases need the network, since they exercise the live lookups:

```bash
python3 tests/make_hard_fixtures.py /tmp/cc_hard
python3 scripts/extract_manuscript.py /tmp/cc_hard/docx_vancouver/review.docx --out /tmp/cc_hard_run
python3 scripts/lookup_references.py /tmp/cc_hard_run
```

Expected from the lookup: one not found (reference 23, Love et al. 2016), two retracted (Obokata 2014, Seralini 2012), one DOI mismatch (STAR), a wrong first author (kallisto), wrong years for BLAST and edgeR, the wrong journal for limma, minor volume and year errors for Zhu 2020 and Wilson 2013, a published version for the Salmon preprint, and from extraction a missing reference [47] and an uncited reference 46.

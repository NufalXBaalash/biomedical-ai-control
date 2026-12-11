# Source Verification Log

**Date:** 2026-12-11

## How references were verified

1. Metadata (title, authors, journal, volume, issue, pages, DOI, PMID, PMCID) was retrieved from the **Europe PMC REST API** (`/webservices/rest/search?query=DOI:"..."`), which mirrors PubMed. For AIP Advances and the Springer chapter, the **Crossref API** (`api.crossref.org/works/<doi>`) was used.
2. Abstracts were read from the same records (`resultType=core`).
3. PubMed web pages and some publisher pages could not be fetched automatically (cookie walls, login redirects). Nothing behind a paywall or login was bypassed.

## Wilinska 2010 equations

The PMC HTML page holds Appendix A as MathML. The equations were decoded from the MathML (not from rendered text, which loses operators). That decoding resolved:

- the glucose-flux term is $F_{01}^c / (V_G G)$ (a fraction), not a product;
- $F_{01}^s = F_{01} / 0.85$ (a fraction).

Tables 1 and 2 were read directly from the PMC HTML text.

Two remaining inconsistencies in the printed appendix (insulin-action rate constants; sign of $x_3$ in EGP) are resolved by interpretation in `model_selection.md` §4.

## Items not verified

| Item | Reason |
|---|---|
| Hovorka 2004 Table 1 parameter values | Full text paywalled (IOP) |
| Atlas 2010 volume/issue/pages | Not returned in the API record we read |
| Springer LNEE 2024 chapter (doi:10.1007/978-981-97-0045-5_27) abstract and author names | Login wall; Crossref author given/family fields look swapped |
| Full texts of Marchetti 2008, Steil 2006, Mauseth 2013, Shenbagam 2024 | Paywalled; abstracts only |

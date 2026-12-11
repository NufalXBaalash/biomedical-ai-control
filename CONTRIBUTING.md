# Contributing

## Ground rules

1. **Research simulation only.** Do not add features or wording that present the code as a dosing tool.
2. **No invented sources.** Every reference must be verifiable (DOI / PMID). Record its verification level in `research/literature_review.md`.
3. **No fabricated results.** Numbers in the paper, notebooks and summaries must come from code in this repository.
4. **Traceable parameters.** Every model parameter needs a units entry and a source in `PARAMETER_SOURCES`, or an explicit `[assumption]` label.
5. **Fair comparison.** Any change to one controller's tuning, inputs or safety handling must be applied to the other, or the asymmetry documented, and all experiments re-run.

## Code

- Reusable logic in `src/biomedical_control/`; notebooks import from it.
- Type hints and docstrings (with units) on public functions.
- Randomness only through `numpy.random.Generator` with an explicit seed.

## Before committing

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Re-execute any notebook you changed so its saved outputs match the code:

```powershell
.\.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute --inplace notebooks\<name>.ipynb
```

Update `PROJECT_STATUS.md` at the end of each phase.

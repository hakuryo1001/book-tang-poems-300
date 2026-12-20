# book-tang-poems-300

Compile:

```shell
xelatex -output-directory=out tang-poems-300.tex
```

## Tang 300 anthology (`chapters/1-poems.tex`)

The chapter is **generated** from [raw/raw-tang-poems-300.csv](raw/raw-tang-poems-300.csv). Do not edit `chapters/1-poems.tex` by hand; regenerate after CSV changes:

```shell
python3 scripts/csv_to_1_poems_tex.py
```

Options:

- `--csv PATH` — input CSV (default: `raw/raw-tang-poems-300.csv`)
- `--out PATH` — output TeX (default: `chapters/1-poems.tex`)
- `--no-split-sentences` — keep each poem as one paragraph (default splits on `。` `？` `！` etc.)

Only **identifier, author, name, genre, text** are emitted (no URL or other columns).

### Jyutcitzi / ruby later

Each poem has a comment `% tang-poem id=N` and `\label{tangpoem:N}` for stable tooling. Recommended next step: a second script (or extended CSV) that emits `\ruby{…}{…}` / `\jcz{…}` into a separate file (e.g. `1-poems-ruby.tex`) so plain and ruby versions stay diff-friendly.

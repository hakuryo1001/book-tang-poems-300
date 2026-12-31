# book-tang-poems-300

A5 anthology of 唐詩三百首. Headings keep Honzi with Jyutcitzi ruby. Each poem body is a stack per character, with the English line under that clause:

1. Jyutcitzi
2. Honzi
3. Jyutping, with tone digits
4. English gloss in context
5. English translation of the clause

A proper name keeps separate toned Jyutping under each character. The gloss and the English line use the joined toneless form, as in mouling.

## Build

```shell
python3 scripts/annotate_poems.py
python3 scripts/fill_glosses.py
python3 scripts/merge_translations.py
python3 scripts/merge_translation_lines.py
python3 scripts/annotated_to_1_poems_tex.py
xelatex -output-directory=out tang-poems-300.tex
xelatex -output-directory=out tang-poems-300.tex
```

`scripts/annotate_poems.py` reads [`raw/1-poems-johab.tex`](raw/1-poems-johab.tex), the Johab ruby source. Do not regenerate the chapter from the old CSV scripts: those still point at pre-Johab files.

The editable source of truth for stacks, glosses, and translations is [`raw/poems-annotated.json`](raw/poems-annotated.json). Each poem keeps the prose `translation` and a `translation_lines` list with one English line per clause. After editing that file, rerun `annotated_to_1_poems_tex.py` and compile twice.

This book sets EB Garamond for English and Gentium Book Plus for Jyutping in `tang-poems-300.tex`. The shared preamble is unchanged. Consecutive 3-character clauses are set on one row.

Cover, from the `cover/` directory:

```shell
xelatex -output-directory=out cover.tex
```

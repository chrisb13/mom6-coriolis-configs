"""Convert a '# %%' percent-format .py file into a .ipynb (no jupytext on Gadi analysis3).

Usage: python py2nb.py in.py out.ipynb
Cells start with '# %%' (code), '# %% [markdown]' (markdown; lines start with '# '),
or '# %% tags=["parameters"]' (papermill parameters cell).
"""
import sys
import nbformat

src, dst = sys.argv[1], sys.argv[2]
cells, kind, tags, buf = [], None, [], []


def flush():
    if kind is None:
        return
    text = "\n".join(buf).strip("\n")
    if kind == "markdown":
        text = "\n".join(l[2:] if l.startswith("# ") else l.lstrip("#") for l in text.splitlines())
        cells.append(nbformat.v4.new_markdown_cell(text))
    else:
        c = nbformat.v4.new_code_cell(text)
        if tags:
            c.metadata["tags"] = tags
        cells.append(c)


for line in open(src).read().splitlines():
    if line.startswith("# %%"):
        flush()
        buf = []
        rest = line[4:].strip()
        kind = "markdown" if rest.startswith("[markdown]") else "code"
        tags = ["parameters"] if "parameters" in rest else []
    elif kind is not None:
        buf.append(line)
flush()
nb = nbformat.v4.new_notebook(cells=cells)
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbformat.write(nb, dst)
print(f"wrote {dst} ({len(cells)} cells)")

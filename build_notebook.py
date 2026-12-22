"""Turn notebook_src.py (percent format) into covid_analysis.ipynb and execute it."""
import re
import nbformat
from nbclient import NotebookClient

src = open("notebook_src.py", encoding="utf-8").read()
cells = []
for chunk in re.split(r"^# %%", src, flags=re.M)[1:]:
    head, _, body = chunk.partition("\n")
    body = body.strip("\n")
    if "[markdown]" in head:
        cells.append(nbformat.v4.new_markdown_cell("\n".join(l[2:] if l.startswith("# ") else l.lstrip("#") for l in body.split("\n"))))
    else:
        cells.append(nbformat.v4.new_code_cell(body))
nb = nbformat.v4.new_notebook(cells=cells)
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nb.metadata["authors"] = [{"name": "KyRo7777"}]
NotebookClient(nb, timeout=1200, kernel_name="python3").execute()
nbformat.write(nb, "covid_analysis.ipynb")
print("executed", len(cells), "cells")

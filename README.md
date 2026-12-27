# litepreflight

Find desktop assumptions in Python notebooks before sharing a JupyterLite lesson.
A notebook that reads a CSV from your laptop can fail for every student in a browser.
This tool points to the cell, line and a possible fix. It runs locally with Python 3.9+
and the standard library. It never executes cells or uploads notebook contents.

## Try the included example

```sh
git clone https://github.com/bvk4329-sudo/litepreflight.git
cd litepreflight
python litepreflight.py example.ipynb
```

```text
example.ipynb
  cell 2, line 2 [LP02] Desktop path. Bundle the file and use a relative path in the notebook.
  cell 3, line 1 [LP01] Shell command. Replace it with Python or prepare the files before deployment.
```

For this lesson, ship scores.csv next to the notebook, change the call to
`pd.read_csv("scores.csv")` and replace `!ls` with `import os` followed by
`os.listdir(".")`. Check that pandas is available in your browser kernel.

## Check a course folder

```sh
python litepreflight.py lessons/
python litepreflight.py --json lessons/ > report.json
```

Or install from your checkout with `python -m pip install .` and run
`litepreflight lessons/`. Directory scans skip notebook checkpoints.
Locations count from one, including Markdown cells. JSON contains an array of
file reports with either findings or an error. Review paths before sharing.

| Exit | Meaning |
| --- | --- |
| 0 | No matching patterns |
| 1 | Review findings |
| 2 | Input error or no notebooks found |

## What gets flagged

| Rule | Check |
| --- | --- |
| LP01 | Shell escape at the start of a line or assigned to a name (e.g. files = !ls) |
| LP02 | Literal absolute or home path in common file calls |
| LP03 | Selected process, Windows and desktop GUI imports |
| LP04 | Shell pip or pip3 command |
| LP05 | Cell magic or unrecognized line magic |
| LP06 | Google Colab imports |
| LP07 | Python parsing failed after magic handling |

These are prompts for review. Browser kernels differ. Dynamic paths, package
availability, network access and missing files are outside the checks.
Magic handling is approximate and may flag quoted commands in mixed IPython cells.
Run a clean browser session before distributing a lesson.

## Contributing

Run `python -m unittest -v`. For a false positive, open an issue with a minimal
synthetic cell, expected result, Python version and target kernel. Leave out
student records and credentials. For a new rule, include a failing example,
a similar safe example and an actionable fix.

Useful starter contributions include a relative-file existence check with
an explicit content root, support for shell assignments like `files = !ls`,
and regression tests from real classroom migrations.

Independent community tool. MIT licensed.

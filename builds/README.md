# Builds

Numbered builds go in this directory, one folder each (`001-short-name/`).

| Folder | What it is |
|---|---|
| [001-japanese-castle](001-japanese-castle/) | Procedural Japanese castle, Blender 5.3.1, 10 s film |

The index in the [repository README](../README.md) lists the same build.

Create the next folder from the template, from the repository root:

```bash
scripts/new-build.sh 002-short-name
```

That copies [`_template/`](../_template/), including `PREREQUISITES.md`, and fills in the build number on the title line. Replace every `TODO` before you commit the folder.

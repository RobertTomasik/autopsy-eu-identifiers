# Third-party components

## python-stdnum 1.20

- Upstream project: https://arthurdejong.org/python-stdnum/
- Source release: https://pypi.org/project/python-stdnum/1.20/
- Copyright: Arthur de Jong and other contributors, as specified in the original individual source files.
- License: GNU Lesser General Public License, version 2.1 or (at the recipient's option) any later version (LGPL-2.1-or-later).
- Complete bundled source directory: `IdentyfikatoryUE/stdnum/`.
- Original license: `IdentyfikatoryUE/LICENCJA_stdnum.txt`.

The original source release was compared with the bundled `stdnum` directory. A single functional adaptation differs from upstream:

- `stdnum/numdb.py`, function `_get_resource_stream(name)`. The original resource loader relied on `importlib.resources` or `pkg_resources`. For compatibility with Jython in Autopsy, the bundled version loads its resource from the directory containing the module using `os.path.join` and `open(..., 'rb')`.
- Modification date: 2026-12-27. The modified file bears a notice describing the adaptation.

All original source headers and data files have been preserved. The modified library remains available under its original LGPL-2.1-or-later terms. The Apache 2.0 license of this project does **not** relicense python-stdnum. Recipients can inspect, modify and replace the bundled library source independently, subject to its own license.

Autopsy and Sleuth Kit are separately distributed by their respective maintainers. Their application binaries are not included in this repository.

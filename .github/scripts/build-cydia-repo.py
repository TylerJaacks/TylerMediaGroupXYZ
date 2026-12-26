#!/usr/bin/env python3
"""Rebuilds the Cydia repository index in repo/ from the packages in repo/debs/.

Writes Packages, Packages.gz, Packages.bz2 and Release, and fills the package
list in repo/index.html (between the packages:start and packages:end
comments). Uses only the standard library, and writes the same bytes for the
same packages, so running it again changes nothing.

    python3 .github/scripts/build-cydia-repo.py [repo-folder]
"""
import bz2
import gzip
import hashlib
import html
import io
import re
import sys
import tarfile
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

REPO = Path(sys.argv[1] if len(sys.argv) > 1 else "repo")
START, END = "<!-- packages:start -->", "<!-- packages:end -->"
HASHES = (("MD5Sum", "md5"), ("SHA1", "sha1"), ("SHA256", "sha256"))


def ar_members(data):
    """Yields (name, bytes) for each member of an ar archive (a .deb)."""
    if data[:8] != b"!<arch>\n":
        raise ValueError("not an ar archive")
    pos = 8
    while pos + 60 <= len(data):
        header = data[pos:pos + 60]
        name = header[:16].decode().strip().rstrip("/")
        size = int(header[48:58].decode().strip())
        pos += 60
        yield name, data[pos:pos + size]
        pos += size + (size & 1)


def control_fields(deb):
    """Returns the control file of a .deb as a list of (field, value)."""
    for name, body in ar_members(deb):
        if name.startswith("control.tar"):
            with tarfile.open(fileobj=io.BytesIO(body)) as tar:
                for member in tar:
                    if member.name.lstrip("./") == "control":
                        text = tar.extractfile(member).read().decode("utf-8")
                        break
                else:
                    raise ValueError("no control file")
            break
    else:
        raise ValueError("no control.tar member")
    fields = []
    for line in text.splitlines():
        if not line.strip():
            continue
        if line[0] in " \t" and fields:  # continuation line
            fields[-1] = (fields[-1][0], fields[-1][1] + "\n" + line)
        else:
            key, _, value = line.partition(":")
            fields.append((key.strip(), value.strip()))
    return fields


def version_key(version):
    """Good enough ordering for versions like 1.2.10 or 1.0.0-2."""
    return [(0, int(p)) if p.isdigit() else (1, p) for p in re.findall(r"\d+|[^\d.]+", version)]


def main():
    debs = sorted((REPO / "debs").glob("*.deb"))
    packages = []
    for path in debs:
        data = path.read_bytes()
        fields = [f for f in control_fields(data) if f[0] not in ("Filename", "Size", "MD5sum", "SHA1", "SHA256")]
        fields += [
            ("Filename", f"debs/{path.name}"),
            ("Size", str(len(data))),
            ("MD5sum", hashlib.md5(data).hexdigest()),
            ("SHA1", hashlib.sha1(data).hexdigest()),
            ("SHA256", hashlib.sha256(data).hexdigest()),
        ]
        packages.append(dict(fields) | {"_fields": fields})
    packages.sort(key=lambda p: (p["Package"], version_key(p["Version"])))

    index = "".join(
        "".join(f"{k}: {v}\n" for k, v in p["_fields"]) + "\n" for p in packages
    ).encode("utf-8")
    files = {
        "Packages": index,
        "Packages.gz": gzip.compress(index, 9, mtime=0),
        "Packages.bz2": bz2.compress(index, 9),
    }
    for name, body in files.items():
        (REPO / name).write_bytes(body)

    # Release: keep the hand-written header, replace the checksum sections.
    release = REPO / "Release"
    header = []
    for line in release.read_text().splitlines():
        if line.split(":")[0] in [h[0] for h in HASHES]:
            break
        if line.strip() and not line.startswith("Date:"):
            header.append(line)
    out = header[:]
    for title, algo in HASHES:
        out.append(f"{title}:")
        for name, body in files.items():
            out.append(f" {hashlib.new(algo, body).hexdigest()} {len(body)} {name}")
    # Date changes only when the index does, so an unchanged repo stays unchanged.
    old = release.read_text().splitlines()
    dated = any(line.startswith("Date:") for line in old)
    if not dated or [line for line in old if not line.startswith("Date:")] != out:
        date = format_datetime(datetime.now(timezone.utc)).replace("+0000", "UTC")
        out.insert(len(header), f"Date: {date}")
        release.write_text("\n".join(out) + "\n")

    # The web page lists the newest version of each package.
    newest = {}
    for p in packages:
        newest[p["Package"]] = p
    cards = []
    for p in sorted(newest.values(), key=lambda p: p.get("Name", p["Package"]).lower()):
        e = lambda key, default="": html.escape(p.get(key, default))
        cards.append(f"""\
                        <article class="card package-card">
                            <span class="package-status">Available</span>
                            <h2>{e("Name", p["Package"])}</h2>
                            <p>{e("Description")}</p>
                            <dl>
                                <dt>Package</dt>
                                <dd>{e("Package")}</dd>
                                <dt>Version</dt>
                                <dd>{e("Version")}</dd>
                                <dt>Download</dt>
                                <dd><a href="{e("Filename")}">{html.escape(Path(p["Filename"]).name)}</a></dd>
                            </dl>
                        </article>
""")
    page = REPO / "index.html"
    text = page.read_text()
    if START in text and END in text:
        before, rest = text.split(START, 1)
        after = rest.split(END, 1)[1]
        indent = " " * 24
        page.write_text(before + START + "\n" + "".join(cards) + indent + END + after)
    else:
        print(f"{page}: no {START} / {END} comments, page left as it is", file=sys.stderr)

    print(f"{len(packages)} package file(s) indexed:")
    for p in packages:
        print(f"  {p['Package']} {p['Version']}  {p['Filename']}")


if __name__ == "__main__":
    main()

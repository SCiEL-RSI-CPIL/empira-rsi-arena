"""Parsers of the pages and tables in which the competition organisers publish their results.

Used by human_results_competitions.py and by the tests that replay the published records: the final
reports of Al Zimmermann's Programming Contests (HTML), the M4 evaluation workbook (xlsx, read with the
standard library) and the M4 forecast archives (RAR, printed by the unrar program). Nothing here uses the
network or executes what it reads.
"""
from __future__ import annotations

import html
import io
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
import zipfile


def plain(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def azspcs_report(page, label):
    """Contest-best and post-contest records of an AZsPCs final report.

    Returns (contest, later): contest[n] = {"score", "solutions"} from the table of best
    solutions, later[n] = {"scores", "holders", "dates", "solution"} from the table of
    improvements received after the contest (the solution is that of the last improvement).
    """
    text = page.decode("utf-8", "replace")
    start = text.index("best solutions received for each problem")
    marker = "best improvements received after the contest ended"
    end = text.index(marker) if marker in text else len(text)
    contest, current = {}, None
    for row in re.findall(r"<tr>(.*?)</tr>", text[start:end], re.S):
        cells = [plain(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if not cells:
            continue
        match = re.fullmatch(label, cells[0])
        if match:
            current = int(match.group(1))
            contest[current] = {"score": int(cells[1]), "solutions": []}
            cells = cells[2:]
        for cell in cells:
            solution = cell.replace("Click here to toggle the visibility of this solution", "").replace("visualize", "").strip()
            if solution:
                contest[current]["solutions"].append(solution)
    later = {}
    for block in re.split(r'<td rowspan="\d+"[^>]*>', text[end:])[1:]:
        match = re.fullmatch(label, plain(block.split("</td>")[0]))
        if not match:
            continue
        rows = re.findall(r'<td style="text-align: left; border-right:none">(.*?)</td>\s*<td style="text-align: center; border-right:none">\s*(\d+)\s*</td>\s*'
                          r'<td style="text-align: right">(.*?)</td>', block, re.S)
        solution = re.search(r"</summary>(.*?)</details>", block, re.S)
        later[int(match.group(1))] = {"holders": [plain(r[0]) for r in rows], "scores": [int(r[1]) for r in rows],
                                      "dates": [plain(r[2]) for r in rows], "solution": plain(solution.group(1)) if solution else None}
    return contest, later


def azspcs_holders(page, label):
    """Holders of the contest's best scores: {problem: [(solver, date)]} from the report's table of solvers
    (the report omits problems whose best solution was found in the first 48 hours of the contest)."""
    text = page.decode("utf-8", "replace")
    start = text.index("contestants who submitted the best solution")
    end = text.index("best solutions received for each problem")
    holders, current = {}, None
    for row in re.findall(r"<tr>(.*?)</tr>", text[start:end], re.S):
        cells = [plain(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if not cells:
            continue
        match = re.fullmatch(label, cells[0])
        if match:
            current = int(match.group(1))
            cells = cells[2:]
        if current is not None and len(cells) >= 3:
            holders.setdefault(current, []).append((cells[0], cells[2]))
    return holders


def xlsx_sheet(blob, name):
    """Rows of one worksheet as dicts {column number: text}; standard library only."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
          "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
    book = zipfile.ZipFile(io.BytesIO(blob))
    shared = []
    if "xl/sharedStrings.xml" in book.namelist():
        for item in ET.fromstring(book.read("xl/sharedStrings.xml")).findall("m:si", ns):
            shared.append("".join(t.text or "" for t in item.iter("{%s}t" % ns["m"])))
    targets = {r.get("Id"): r.get("Target") for r in ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))}
    for sheet in ET.fromstring(book.read("xl/workbook.xml")).find("m:sheets", ns):
        if sheet.get("name") != name:
            continue
        target = targets[sheet.get("{%s}id" % ns["r"])]
        root = ET.fromstring(book.read(target[1:] if target.startswith("/") else "xl/" + target))
        rows = []
        for row in root.iter("{%s}row" % ns["m"]):
            cells = {}
            for cell in row.findall("m:c", ns):
                column = 0
                for letter in re.match(r"[A-Z]+", cell.get("r")).group(0):
                    column = column * 26 + ord(letter) - 64
                value = cell.find("m:v", ns)
                if value is not None:
                    cells[column] = shared[int(value.text)] if cell.get("t") == "s" else value.text
            rows.append(cells)
        return rows
    raise KeyError(name)


def rar_rows(path, prefix):
    """Lines of the single CSV inside a RAR archive whose first field starts with ``prefix`` (needs unrar)."""
    program = shutil.which("unrar")
    if not program:
        return None
    result = subprocess.run([program, "p", "-inul", str(path)], capture_output=True, timeout=300, check=True)
    lines = [line for line in result.stdout.decode("utf-8", "replace").splitlines() if line.strip('"').startswith(prefix)]
    return lines

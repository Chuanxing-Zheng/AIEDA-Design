"""核对 BOM 与贴装表的位号、封装、厂商型号及指定料号。"""
import argparse
import json
import re
import sys
from openpyxl import load_workbook


def rows(path):
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        it = iter(book.active.values)
        header = [str(v or "").strip() for v in next(it)]
        for row in it:
            yield dict(zip(header, row))
    finally:
        book.close()


def check(bom, placement, ref, part):
    errors, parts, places = [], {}, {}
    for row in rows(bom):
        for r in re.split(r"[,;\s]+", str(row.get("Designator") or "").strip()):
            if not r:
                continue
            if r in parts:
                errors.append("BOM duplicate " + r)
            parts[r] = (row.get("Supplier Part"), row.get("Manufacturer Part"), row.get("Footprint"))
    for row in rows(placement):
        r = str(row.get("Designator") or "").strip()
        if not r:
            continue
        if r in places:
            errors.append("placement duplicate " + r)
        places[r] = (row.get("Device"), row.get("Footprint"))
    if not parts or not places:
        errors.append("empty input")
    for r in sorted(parts.keys() | places.keys()):
        if r not in parts or r not in places:
            errors.append("missing " + r)
        elif not all(parts[r]) or not all(places[r]):
            errors.append("unknown " + r)
        else:
            supplier, manufacturer, footprint = parts[r]
            device, placed_footprint = places[r]
            if device not in (manufacturer, f"{manufacturer}_{supplier}") or footprint != placed_footprint:
                errors.append("device/footprint mismatch " + r)
    if ref not in parts or parts[ref][0] != part:
        errors.append("expected supplier part mismatch " + ref)
    return errors


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("bom", "placement", "ref", "part"):
        p.add_argument("--" + key, required=True)
    a = p.parse_args()
    errors = check(a.bom, a.placement, a.ref, a.part)
    print(json.dumps({"pass": not errors, "errors": errors}, ensure_ascii=False, indent=2))
    sys.exit(bool(errors))

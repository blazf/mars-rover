"""Turn a plain 3MF into a Bambu Studio project for the P2S with the AMS:
P2S printer, 0.20 mm Standard, PLA in slots 1-3 (black, red, yellow), and every
part already assigned its filament. Needs Bambu Studio installed (uses its CLI).
"""
import json
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

APP = Path("/Applications/BambuStudio.app")
CLI = APP / "Contents/MacOS/BambuStudio"
PROFILES = APP / "Contents/Resources/profiles/BBL"
MACHINE, PROCESS, FILAMENT = "Bambu Lab P2S 0.4 nozzle", "0.20mm Standard @BBL P2S", "Bambu PLA Basic @BBL P2S"
SLOTS = {"black": 1, "red": 2, "yellow": 3}
COLOURS = ["#161616", "#C8191E", "#F5C000"]


def available():
    return CLI.exists()


def flatten(kind, name):
    """A system profile with its 'inherits' chain merged in, as one standalone dict."""
    path = PROFILES / kind / f"{name}.json"
    d = json.loads(path.read_text())
    parent = d.get("inherits")
    base = flatten(kind, parent) if parent else {}
    base.update(d)
    base.pop("inherits", None)
    return base


def convert(src, dst, parts):
    """parts: [(object name, [(part name, colour), ...]), ...] in the order written to src."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        files = {}
        for kind, name in (("machine", MACHINE), ("process", PROCESS), ("filament", FILAMENT)):
            d = flatten(kind, name)
            d["name"] = name
            files[kind] = tmp / f"{kind}.json"
            files[kind].write_text(json.dumps(d))
        f = str(files["filament"])
        r = subprocess.run([str(CLI), "--outputdir", str(tmp),
                            "--load-settings", f'{files["machine"]};{files["process"]}',
                            "--load-filaments", f"{f};{f};{f}",
                            "--export-3mf", "out.3mf", str(src)], capture_output=True, text=True)
        out = tmp / "out.3mf"
        if not out.exists():
            raise RuntimeError(f"Bambu Studio CLI failed: {r.stdout[-500:]} {r.stderr[-500:]}")
        with zipfile.ZipFile(out) as z:
            entries = {n: z.read(n) for n in z.namelist()}

    # names + filament per part, all objects on plate 1
    cfg = entries["Metadata/model_settings.config"].decode()
    objs = re.split(r"(?=  <object id=)", cfg)
    head, objs = objs[0], objs[1:]
    plate_tail = ""
    if objs and "<plate>" in objs[-1]:
        last = objs[-1]
        i = last.index("  <plate>")
        objs[-1], plate_tail = last[:i], last[i:]
    assert len(objs) == len(parts), (len(objs), len(parts))
    by_name = dict(parts)
    new = []
    for text in objs:                         # Bambu may reorder objects: match them by name
        oname = re.search(r'<metadata key="name" value="([^"]*)"/>', text).group(1)
        plist = by_name[oname]
        chunks = re.split(r"(?=    <part id=)", text)
        obj_head, pchunks = chunks[0], chunks[1:]
        obj_head = re.sub(r'(<metadata key="extruder" value=")\d+', rf"\g<1>{SLOTS[plist[0][1]]}", obj_head)
        assert len(pchunks) == len(plist), (oname, len(pchunks), len(plist))
        out_parts = []
        for pc, (pname, colour) in zip(pchunks, plist):
            pc = re.sub(r'<metadata key="name" value="[^"]*"/>',
                        f'<metadata key="name" value="{pname}"/>\n      '
                        f'<metadata key="extruder" value="{SLOTS[colour]}"/>', pc, count=1)
            out_parts.append(pc)
        new.append(obj_head + "".join(out_parts))
    # one plate holding every object
    insts = "".join(re.findall(r"    <model_instance>.*?</model_instance>\n", plate_tail, re.S))
    first_plate = re.search(r"  <plate>.*?</plate>\n", plate_tail, re.S).group(0)
    first_plate = re.sub(r"    <model_instance>.*?</model_instance>\n", "", first_plate, flags=re.S)
    first_plate = first_plate.replace("  </plate>", insts + "  </plate>")
    tail = plate_tail[plate_tail.index("  <assemble>"):] if "  <assemble>" in plate_tail else "</config>\n"
    entries["Metadata/model_settings.config"] = (head + "".join(new) + first_plate + tail).encode()

    ps = json.loads(entries["Metadata/project_settings.config"])
    ps["filament_colour"] = COLOURS
    entries["Metadata/project_settings.config"] = json.dumps(ps, indent=4).encode()
    for n in [n for n in entries if re.match(r"Metadata/(plate|top|pick|plate_no_light)_[2-9]", n)]:
        del entries[n]
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for n, data in entries.items():
            z.writestr(n, data)

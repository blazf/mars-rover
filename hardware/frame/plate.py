"""Print plates for the frame, black: frame.3mf (base and shelf) and guard.3mf (the top guard).
With Bambu Studio installed it is saved as a P2S project (0.20 mm, PLA).

    .venv-cad/bin/python hardware/frame/plate.py [frame|guard]   # default: both
"""
import sys

import frame as f

sys.path.insert(0, str(f.HERE.parent / "truck2"))
import bambu                     # noqa: E402
from plates2 import write_plate  # noqa: E402


PLATES = {"frame": ("base", "shelf"), "guard": ("guard",)}


def main():
    built = f.build_all()
    for plate in sys.argv[1:] or PLATES:
        objects = [(n, [(n, f.PARTS[n][1], f.print_pose(n, built[n]).val())]) for n in PLATES[plate]]
        path = f.HERE / f"{plate}.3mf"
        write_plate(path, objects)
        if bambu.available():
            bambu.convert(path, path, [(n, [(n, c) for n, c, _ in parts]) for n, parts in objects])
        print("wrote", path.name, "(Bambu project)" if bambu.available() else "")


if __name__ == "__main__":
    main()

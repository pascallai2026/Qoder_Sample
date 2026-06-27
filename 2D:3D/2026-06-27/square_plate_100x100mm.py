from build123d import Box, export_step
from OCP.TopoDS import TopoDS_Shape

SIZE_MM = 100.0
THICKNESS_MM = 5.0


def gen_step():
    plate = Box(SIZE_MM, SIZE_MM, THICKNESS_MM)
    plate.label = "square_plate_100x100mm"
    return plate


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "square_plate_100x100mm.step"
    part = gen_step()
    export_step(part, out)
    print(f"wrote {out}")

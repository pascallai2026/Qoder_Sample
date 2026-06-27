"""
Square faceplate v2 — printable nominal frame SIDE x SIDE (default 98 mm),
R8 rounded corners, 5 mm margin, 1 mm holes arranged so that nominal
hole spacing == actual hole spacing exactly (4.000 mm).

Two DXF outputs:
  - square_faceplate.dxf         (annotated, with TEXT entities)
  - square_faceplate.preview.dxf (geometry only, CAD-Viewer safe)

Reference-style annotations follow the leather-pattern sheet convention:
small leader lines + sans-serif labels outside the outline.
"""
import ezdxf
import math

# ---------- parameters (user-tunable) ----------
SIDE_MM = 98.0           # nominal printable outer frame (adjustable)
CORNER_R_MM = 8.0        # outer corner fillet radius
MARGIN_MM = 5.0          # edge to hole-center boundary
HOLE_DIA_MM = 1.0        # hole diameter (v2)
HOLE_SPACING_MM = 4.0    # target (nominal) hole center spacing
PLATE_THICKNESS_MM = 2.0 # 3D extrusion thickness


# ---------- geometry helpers ----------
def rounded_square_polyline(msp, half, r, layer):
    s = half - r
    bulge = math.tan(math.pi / 8)  # ~0.414, CCW 90deg arc
    pts = [
        ( s,  half, bulge), (-s,  half, bulge),
        (-half,  s, bulge), (-half, -s, bulge),
        (-s, -half, bulge), ( s, -half, bulge),
        ( half, -s, bulge), ( half,  s, bulge),
    ]
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})


def collect_unique_holes(half_inner, spacing):
    """
    v6 layout — matches the user's markup:
      - Red circle at the corner hole ⇒ remove all 4 corner holes.
      - Two blue dots near a corner (one on each adjacent edge) must be
        `spacing` apart ⇒ first/last hole on each edge sits exactly
        `spacing` away from its corner along the edge.
      - All 4 corners treated symmetrically.

    With edge_len = 2 * half_inner and nominal spacing s, we want:
        first hole at  -half_inner + s
        last  hole at  +half_inner - s
        N holes total, N-1 internal intervals of s
    So span = (N-1)*s = edge_len - 2s ⇒ N = edge_len/s - 1.
    For half_inner=44 and spacing=4: N = 22 - 1 = 21; span = 80 mm.

    If edge_len is not an exact multiple of spacing, we recompute an
    `actual_spacing` so that (N+1) intervals (including the two corner
    gaps) evenly tile the edge, preserving the "no corner hole, both
    ends equal" rule.
    """
    s = half_inner
    edge_len = 2 * s
    # N holes per edge, excluding both endpoints (corners)
    n = max(1, int(round(edge_len / spacing)) - 1)
    # (n+1) intervals of actual_spacing fill the edge exactly
    actual_spacing = edge_len / (n + 1)
    centers = [-s + (i + 1) * actual_spacing for i in range(n)]

    holes = []
    seen = set()

    def add(x, y):
        key = (round(x, 4), round(y, 4))
        if key not in seen:
            seen.add(key)
            holes.append((x, y))

    # Top edge y=+s
    for t in centers: add(t, s)
    # Right edge x=+s
    for t in centers: add(s, -t)
    # Bottom edge y=-s
    for t in centers: add(-t, -s)
    # Left edge x=-s
    for t in centers: add(-s, t)

    return holes, n, actual_spacing


# ---------- annotations ----------
def add_text_pdf(pdf_ax, text, pt, size=8, halign="left", valign="bottom"):
    """Draw text on the matplotlib axes (PDF companion only)."""
    pdf_ax.text(pt[0], pt[1], text, fontsize=size, ha=halign, va=valign,
                family="sans-serif")


def arrow(p1, p2, msp, layer="DIM", arr=1.5):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    if abs(dx) > abs(dy):
        s = 1 if dx > 0 else -1
        msp.add_line(p1, (p1[0] + s * arr, p1[1] + arr * 0.4), dxfattribs={"layer": layer})
        msp.add_line(p1, (p1[0] + s * arr, p1[1] - arr * 0.4), dxfattribs={"layer": layer})
    else:
        s = 1 if dy > 0 else -1
        msp.add_line(p1, (p1[0] + arr * 0.4, p1[1] + s * arr), dxfattribs={"layer": layer})
        msp.add_line(p1, (p1[0] - arr * 0.4, p1[1] + s * arr), dxfattribs={"layer": layer})


def linear_dim_geometry(msp, p1, p2, base_pt, horizontal=True, layer="DIM"):
    """Extension lines + dim line + arrows. Returns text anchor (for PDF)."""
    if horizontal:
        y = base_pt[1]
        msp.add_line((p1[0], p1[1]), (p1[0], y + 3), dxfattribs={"layer": layer})
        msp.add_line((p2[0], p2[1]), (p2[0], y + 3), dxfattribs={"layer": layer})
        msp.add_line((p1[0], y), (p2[0], y), dxfattribs={"layer": layer})
        arrow((p1[0], y), (p2[0], y), msp, layer=layer)
        arrow((p2[0], y), (p1[0], y), msp, layer=layer)
        return ((p1[0] + p2[0]) / 2, y + 1.0)
    x = base_pt[0]
    msp.add_line((p1[0], p1[1]), (x + 3, p1[1]), dxfattribs={"layer": layer})
    msp.add_line((p2[0], p2[1]), (x + 3, p2[1]), dxfattribs={"layer": layer})
    msp.add_line((x, p1[1]), (x, p2[1]), dxfattribs={"layer": layer})
    arrow((x, p1[1]), (x, p2[1]), msp, layer=layer)
    arrow((x, p2[1]), (x, p1[1]), msp, layer=layer)
    return (x + 1.0, (p1[1] + p2[1]) / 2)


def leader_geometry(msp, target, shelf_pt, layer="DIM"):
    """Diagonal leader + horizontal shelf. Returns text anchor (for PDF)."""
    msp.add_line(target, shelf_pt, dxfattribs={"layer": layer})
    shelf_end = (shelf_pt[0] + 14.0, shelf_pt[1])
    msp.add_line(shelf_pt, shelf_end, dxfattribs={"layer": layer})
    return (shelf_end[0] + 0.8, shelf_end[1] - 0.5)


# ---------- main ----------
def gen_dxf():
    """Return (doc, info, pdf_labels) where pdf_labels is a list of
    (text, anchor_pt, halign) tuples to be rendered by the PDF companion."""
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4
    doc.header["$MEASUREMENT"] = 1

    doc.layers.add("OUTLINE", color=7)   # white — closed cut contour
    doc.layers.add("HOLES",   color=1)   # red   — LINE crosses
    doc.layers.add("DIM",     color=3)   # green — annotation leaders / dim lines
    doc.layers.add("REF",     color=5)   # blue  — reference geometry

    msp = doc.modelspace()
    half = SIDE_MM / 2.0
    inner_half = half - MARGIN_MM

    rounded_square_polyline(msp, half, CORNER_R_MM, "OUTLINE")

    holes, n_per_edge, actual_spacing = collect_unique_holes(inner_half, HOLE_SPACING_MM)
    cross_arm = min(0.35, HOLE_SPACING_MM * 0.35)
    for (x, y) in holes:
        msp.add_line((x - cross_arm, y), (x + cross_arm, y), dxfattribs={"layer": "HOLES"})
        msp.add_line((x, y - cross_arm), (x, y + cross_arm), dxfattribs={"layer": "HOLES"})

    pdf_labels = []

    # Top: overall width
    anchor = linear_dim_geometry(msp, (-half, half), (half, half),
                                 (0, half + 10), horizontal=True)
    pdf_labels.append((f"{SIDE_MM:g} mm", anchor, "center"))

    # Right: overall height
    anchor = linear_dim_geometry(msp, (half, -half), (half, half),
                                 (half + 10, 0), horizontal=False)
    pdf_labels.append((f"{SIDE_MM:g} mm", anchor, "left"))

    # Corner R callout (top-right fillet)
    cr = CORNER_R_MM
    cx, cy = half - cr, half - cr
    ax = cx + cr * math.cos(math.pi / 4)
    ay = cy + cr * math.sin(math.pi / 4)
    anchor = leader_geometry(msp, (ax, ay), (ax + 5, ay + 8))
    pdf_labels.append((f"R{cr:g} (round, not chamfer)", anchor, "left"))

    # Margin leader (top edge midpoint)
    mx = 0.0
    msp.add_line((mx, half), (mx, half - MARGIN_MM), dxfattribs={"layer": "DIM"})
    msp.add_line((mx - 0.8, half), (mx + 0.8, half), dxfattribs={"layer": "DIM"})
    msp.add_line((mx - 0.8, half - MARGIN_MM),
                 (mx + 0.8, half - MARGIN_MM), dxfattribs={"layer": "DIM"})
    anchor = leader_geometry(msp, (mx, half - MARGIN_MM / 2),
                             (mx + 6, half - MARGIN_MM / 2 + 6))
    pdf_labels.append((f"margin {MARGIN_MM:g} mm", anchor, "left"))

    # Hole-spacing sample leader
    hx, hy = holes[0]
    anchor = leader_geometry(msp, (hx, hy), (hx - 8, hy - 8))
    pdf_labels.append((f"spacing {actual_spacing:.3f} mm (c/c)", anchor, "left"))

    # Hole-diameter reference: single CIRCLE outside the outline, on REF layer.
    hole_ref_center = (half + 18.0, -half - 6.0)
    msp.add_circle(hole_ref_center, HOLE_DIA_MM / 2.0, dxfattribs={"layer": "REF"})
    anchor = leader_geometry(msp, hole_ref_center,
                             (hole_ref_center[0] + 2.0, hole_ref_center[1] - 5.0))
    pdf_labels.append((f"dia {HOLE_DIA_MM:g} mm", anchor, "left"))

    # Bottom material / general note (line + tick as visual cue; text in PDF)
    msp.add_line((-half, -half - 10), (half, -half - 10), dxfattribs={"layer": "DIM"})
    msp.add_line((-half, -half - 9), (-half, -half - 11), dxfattribs={"layer": "DIM"})
    msp.add_line(( half, -half - 9), ( half, -half - 11), dxfattribs={"layer": "DIM"})
    pdf_labels.append((
        f"nominal frame {SIDE_MM:g} x {SIDE_MM:g} mm  |  "
        f"{len(holes)} holes  |  corner R{CORNER_R_MM:g}  |  "
        f"margin {MARGIN_MM:g}",
        (-half, -half - 13), "left"))

    return doc, {
        "side_mm": SIDE_MM,
        "corner_r_mm": CORNER_R_MM,
        "margin_mm": MARGIN_MM,
        "hole_dia_mm": HOLE_DIA_MM,
        "nominal_spacing_mm": HOLE_SPACING_MM,
        "actual_spacing_mm": round(actual_spacing, 4),
        "holes_per_edge": n_per_edge,
        "total_unique_holes": len(holes),
    }, pdf_labels


def render_pdf(pdf_labels, out_path):
    """Render an annotated PDF using matplotlib. Same geometry + real text."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Arc

    doc = ezdxf.readfile(out_path.replace(".pdf", ".dxf"))
    msp = doc.modelspace()

    fig, ax = plt.subplots(figsize=(11.69, 11.69))  # ~297 mm square (A4 width)
    ax.set_aspect("equal")

    # Outline: draw the rounded square directly using SIDE_MM + CORNER_R_MM.
    half = SIDE_MM / 2.0
    r = CORNER_R_MM
    s = half - r
    # 4 straight segments
    ax.plot([-s, s], [half, half], "k-", linewidth=1.2)        # top
    ax.plot([-s, s], [-half, -half], "k-", linewidth=1.2)      # bottom
    ax.plot([half, half], [-s, s], "k-", linewidth=1.2)        # right
    ax.plot([-half, -half], [-s, s], "k-", linewidth=1.2)      # left
    # 4 fillet arcs (center, angle sweep)
    for cx, cy, a0, a1 in [
        ( s,  s,   0,  90),   # top-right
        (-s,  s,  90, 180),   # top-left
        (-s, -s, 180, 270),   # bottom-left
        ( s, -s, 270, 360),   # bottom-right
    ]:
        ax.add_patch(Arc((cx, cy), 2 * r, 2 * r,
                         angle=0, theta1=a0, theta2=a1,
                         color="black", linewidth=1.2))

    # LINE / CIRCLE / ARC entities
    for e in msp:
        if e.dxftype() == "LINE":
            color = {"HOLES": "#C00", "DIM": "#060", "REF": "#06C"}.get(
                e.dxf.layer, "#888")
            lw = 0.6 if e.dxf.layer == "HOLES" else 0.4
            ax.plot([e.dxf.start.x, e.dxf.end.x],
                    [e.dxf.start.y, e.dxf.end.y],
                    color=color, linewidth=lw)
        elif e.dxftype() == "CIRCLE":
            theta = [i * 2 * math.pi / 64 for i in range(65)]
            cx, cy, rad = e.dxf.center.x, e.dxf.center.y, e.dxf.radius
            ax.plot([cx + rad * math.cos(t) for t in theta],
                    [cy + rad * math.sin(t) for t in theta],
                    color="#06C", linewidth=0.4)
        elif e.dxftype() == "ARC":
            sa = math.radians(e.dxf.start_angle)
            ea = math.radians(e.dxf.end_angle)
            if ea < sa:
                ea += 2 * math.pi
            theta = [sa + (ea - sa) * i / 32 for i in range(33)]
            cx, cy, rad = e.dxf.center.x, e.dxf.center.y, e.dxf.radius
            ax.plot([cx + rad * math.cos(t) for t in theta],
                    [cy + rad * math.sin(t) for t in theta],
                    color="#06C", linewidth=0.4)

    # Text labels
    for text, pt, halign in pdf_labels:
        ax.text(pt[0], pt[1], text, fontsize=9, ha=halign, va="bottom",
                family="sans-serif", color="black")

    # Bbox + grid
    ax.set_xlim(-80, 120)
    ax.set_ylim(-80, 80)
    ax.grid(False)
    ax.set_axis_off()
    ax.set_title(f"square_faceplate  —  {SIDE_MM:g} x {SIDE_MM:g} mm  —  "
                 f"{len([e for e in msp if e.dxftype() == 'LINE' and e.dxf.layer == 'HOLES']) // 2} holes",
                 fontsize=10)
    fig.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def gen_outline_only_dxf():
    """Minimal DXF with ONLY the OUTLINE closed contour — used as the CAD
    Viewer 3D preview input so the extrusion engine sees a single clean
    closed cut path with no interfering geometry on other layers."""
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4
    doc.header["$MEASUREMENT"] = 1
    doc.layers.add("OUTLINE", color=7)
    msp = doc.modelspace()
    rounded_square_polyline(msp, SIDE_MM / 2.0, CORNER_R_MM, "OUTLINE")
    return doc


def render_extruded_step(out_path):
    """Real 3D STEP via build123d: rounded-square plate with 88 through-holes.
    Embeds a geometry-parameter summary into the STEP FILE_DESCRIPTION header
    so the CAD Viewer's right-side metadata panel exposes the design values."""
    try:
        import build123d as b
    except ImportError:
        print("build123d not installed; skipping STEP export")
        return False, {}

    # Plate
    base = b.Rectangle(SIDE_MM, SIDE_MM)
    rounded = b.fillet(base.vertices(), radius=CORNER_R_MM)
    plate = b.extrude(rounded, amount=PLATE_THICKNESS_MM)

    # Hole centers (same algorithm as the 2D DXF)
    holes, n_per_edge, actual_spacing = collect_unique_holes(
        SIDE_MM / 2.0 - MARGIN_MM, HOLE_SPACING_MM)

    # Loop-subtract cylinders at each hole center (through-holes).
    current = plate
    for (hx, hy) in holes:
        cyl = b.Cylinder(radius=HOLE_DIA_MM / 2.0,
                         height=PLATE_THICKNESS_MM * 3)
        cyl_moved = cyl.locate(b.Pos(hx, hy, PLATE_THICKNESS_MM / 2.0))
        current = current - cyl_moved

    b.export_step(current, out_path)

    info = {
        "side_mm": SIDE_MM,
        "corner_r_mm": CORNER_R_MM,
        "margin_mm": MARGIN_MM,
        "hole_dia_mm": HOLE_DIA_MM,
        "nominal_spacing_mm": HOLE_SPACING_MM,
        "actual_spacing_mm": round(actual_spacing, 4),
        "holes_per_edge": n_per_edge,
        "total_unique_holes": len(holes),
        "plate_thickness_mm": PLATE_THICKNESS_MM,
    }

    # Inject metadata into the STEP FILE_DESCRIPTION header (pure text patch).
    try:
        with open(out_path, "r") as f:
            text = f.read()
        summary = (
            f"square_faceplate | "
            f"frame {SIDE_MM:g}x{SIDE_MM:g}mm | "
            f"corner R{CORNER_R_MM:g} | "
            f"margin {MARGIN_MM:g} | "
            f"dia {HOLE_DIA_MM:g} | "
            f"spacing {actual_spacing:.4f} (nominal={HOLE_SPACING_MM:g}) | "
            f"{len(holes)} holes ({n_per_edge}/edge, corners shared) | "
            f"thickness {PLATE_THICKNESS_MM:g}"
        )
        new_desc = (
            f"FILE_DESCRIPTION(('{summary}',\n"
            f"'generated by square_faceplate.py'),\n"
            f"'2;1')"
        )
        import re
        text = re.sub(
            r"FILE_DESCRIPTION\s*\(\s*\(\s*'[^']*'\s*\)\s*,\s*'[^']*'\s*\)",
            new_desc, text, count=1)
        # Also set FILE_NAME.name/description for visibility
        text = re.sub(
            r"(FILE_NAME\s*\(\s*'[^']*'\s*,)\s*'[^']*',",
            f"\\1 '{summary}',",
            text, count=1)
        with open(out_path, "w") as f:
            f.write(text)
    except Exception as e:
        print(f"STEP header patch skipped: {e}")

    return True, info


if __name__ == "__main__":
    import json, sys
    from collections import Counter
    base = sys.argv[1] if len(sys.argv) > 1 else "square_faceplate"

    doc, info, pdf_labels = gen_dxf()
    dxf_path = f"{base}.dxf"
    doc.saveas(dxf_path)
    print(f"wrote {dxf_path}")
    print(json.dumps(info, indent=2))

    # Whitelist validation
    check = ezdxf.readfile(dxf_path)
    counts = Counter(e.dxftype() for e in check.modelspace())
    allowed = {"LINE", "LWPOLYLINE", "CIRCLE", "ARC"}
    offending = {k: v for k, v in counts.items() if k not in allowed}
    print("entities:", dict(counts))
    if offending:
        print(f"FAIL: blacklisted entities: {offending}")
        sys.exit(2)
    print("OK: DXF passes CAD-Viewer whitelist (LINE/LWPOLYLINE/CIRCLE/ARC)")

    # PDF companion with real text
    try:
        pdf_path = f"{base}.pdf"
        render_pdf(pdf_labels, pdf_path)
        print(f"wrote {pdf_path}")
    except Exception as e:
        print(f"PDF render skipped: {e}")

    # Outline-only DXF for CAD Viewer 3D extrusion preview.
    outline_doc = gen_outline_only_dxf()
    outline_path = f"{base}.3d.dxf"
    outline_doc.saveas(outline_path)
    print(f"wrote {outline_path} (1 LWPOLYLINE, no other geometry)")

    # STEP (real 3D extruded plate with 88 through-holes; primary 3D output)
    step_path = f"{base}.step"
    ok, step_info = render_extruded_step(step_path)
    if ok:
        print(f"wrote {step_path}")
        print("STEP metadata (embedded in FILE_DESCRIPTION):")
        print(json.dumps(step_info, indent=2))
    else:
        print("STEP export skipped / failed")

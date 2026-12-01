"""Generate verified, watertight, 220x220-ready STL and Bambu 3MF files from user_config.json."""

from pathlib import Path
import json
import math
import zipfile
import numpy as np
from PIL import Image, ImageDraw
import manifold3d as m3d
import trimesh

REPO_DIR = Path(__file__).resolve().parent.parent
CFG_PATH = REPO_DIR / "user_config.json"
STL_DIR = REPO_DIR / "stl"
THREEMF_DIR = REPO_DIR / "3mf"
SCRATCH_PREVIEW = Path(
    r"C:\Users\User\.gemini\antigravity\brain\daeb4059-0cb1-4540-81d2-e89dbfa9cf6e\scratch\stl_preview.png"
)

LAPTOP_H = 21.8
SSD_W = 97.0
SSD_D = 60.0
SSD_H = 17.0

WALL_T = 3.2
PLATE_T = 4.0
CIRC_SEG = 64

FAN_SPECS = {
    40: (19.0, 32.0, 1.7),
    60: (28.0, 50.0, 2.2),
    80: (38.0, 71.5, 2.2),
}


def get_fan_dims(size_mm: int | float) -> tuple[float, float, float]:
    """Return (bore_radius, screw_pitch, screw_hole_radius) for 40/60/80mm fans."""
    s = int(round(size_mm))
    return FAN_SPECS.get(s, FAN_SPECS[80])


def manifold_to_trimesh(m: m3d.Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    return trimesh.Trimesh(vertices=verts, faces=tris, process=True)


def make_dovetail_mask_2d(
    seam_x: float,
    box_y0: float,
    box_y1: float,
    wall_t: float,
    dovetail_ys: list[float],
    depth: float,
    neck: float,
    head: float,
    rear_wall_key: bool,
    front_wall_key: bool,
    expand: float = 0.0,
) -> m3d.CrossSection:
    sq_left = m3d.CrossSection.square((500.0, 1000.0)).translate((seam_x - 500.0, -500.0))
    parts = [sq_left]
    for yc in dovetail_ys:
        pts = [
            (seam_x - 0.5, yc - neck * 0.5),
            (seam_x + depth, yc - head * 0.5),
            (seam_x + depth, yc + head * 0.5),
            (seam_x - 0.5, yc + neck * 0.5),
        ]
        parts.append(m3d.CrossSection([pts]))
    if front_wall_key:
        parts.append(
            m3d.CrossSection.square((6.5, wall_t + 4.0)).translate((seam_x - 0.5, box_y0 + 1.4))
        )
    if rear_wall_key:
        parts.append(
            m3d.CrossSection.square((6.5, wall_t + 4.0)).translate(
                (seam_x - 0.5, box_y1 - 1.4 - (wall_t + 4.0))
            )
        )
    mask = parts[0]
    for p in parts[1:]:
        mask = mask + p
    if expand > 0.0:
        mask = mask.offset(expand, m3d.JoinType.Miter)
    return mask


def snap_to_print_bed(m: m3d.Manifold, tilt_x_deg: float, tilt_y_deg: float) -> m3d.Manifold:
    """Rotate roof-down onto Z = 0 and center XY footprint."""
    rotated = (
        m.rotate((0.0, -tilt_y_deg, 0.0))
        .rotate((-tilt_x_deg, 0.0, 0.0))
        .rotate((180.0, 0.0, 0.0))
    )
    b = rotated.bounding_box()
    cx = 0.5 * (b[0] + b[3])
    cy = 0.5 * (b[1] + b[4])
    min_z = b[2]
    return rotated.translate((-cx, -cy, -min_z))


def build_standoffs_grid() -> m3d.Manifold:
    """Build 4x beveled 24x24x8 mm corner standoffs arranged in a compact 2x2 grid."""
    pad_2d = (
        m3d.CrossSection.square((24.0, 24.0), center=True)
        .offset(-1.5, m3d.JoinType.Miter)
        .offset(1.5, m3d.JoinType.Round, circular_segments=16)
    )
    single_pad = pad_2d.extrude(8.0)
    offsets = [(-18.0, -18.0), (18.0, -18.0), (-18.0, 18.0), (18.0, 18.0)]
    return m3d.Manifold.compose([single_pad.translate((ox, oy, 0.0)) for ox, oy in offsets])


def render_shaded_quadrant(
    mesh: trimesh.Trimesh,
    img_w: int,
    img_h: int,
    rot_deg_xyz: tuple[float, float, float],
    base_rgb: tuple[int, int, int],
    title: str,
    subtitle: str,
    secondary_mesh: trimesh.Trimesh | None = None,
    secondary_rgb: tuple[int, int, int] = (100, 116, 139),
) -> Image.Image:
    """Render an orthographic z-sorted flat-shaded view via NumPy + PIL."""
    rx, ry, rz = [math.radians(a) for a in rot_deg_xyz]
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    R = Rx @ Ry @ Rz

    tris_list = []
    cols_list = []

    def gather_tris(tm: trimesh.Trimesh, col: tuple[int, int, int]):
        v_rot = tm.vertices @ R.T
        f_verts = v_rot[tm.faces]  # (N, 3, 3)
        e1 = f_verts[:, 1] - f_verts[:, 0]
        e2 = f_verts[:, 2] - f_verts[:, 0]
        normals = np.cross(e1, e2)
        norms = np.linalg.norm(normals, axis=1, keepdims=True)
        norms[norms < 1e-9] = 1.0
        normals = normals / norms
        light = np.array([0.35, -0.45, 0.82])
        light /= np.linalg.norm(light)
        # two-sided diffuse for solid clarity
        intensity = 0.36 + 0.58 * np.abs(normals @ light)
        intensity = np.clip(intensity, 0.25, 1.0)
        rgb = np.outer(intensity, np.array(col, dtype=np.float64)).astype(np.uint8)
        tris_list.append(f_verts)
        cols_list.append(rgb)

    gather_tris(mesh, base_rgb)
    if secondary_mesh is not None:
        gather_tris(secondary_mesh, secondary_rgb)

    all_tris = np.concatenate(tris_list, axis=0)
    all_cols = np.concatenate(cols_list, axis=0)
    depths = all_tris[:, :, 2].mean(axis=1)
    order = np.argsort(depths)  # back-to-front

    xs = all_tris[:, :, 0]
    ys = all_tris[:, :, 1]
    min_x, max_x = float(xs.min()), float(xs.max())
    min_y, max_y = float(ys.min()), float(ys.max())
    span_x = max(1.0, max_x - min_x)
    span_y = max(1.0, max_y - min_y)

    pad_top = 56
    pad_side = 28
    pad_bot = 24
    scale = min((img_w - 2 * pad_side) / span_x, (img_h - pad_top - pad_bot) / span_y)
    ox = img_w * 0.5 - 0.5 * (min_x + max_x) * scale
    oy = pad_top + (img_h - pad_top - pad_bot) * 0.5 + 0.5 * (min_y + max_y) * scale

    img = Image.new("RGB", (img_w, img_h), (15, 23, 42))
    draw = ImageDraw.Draw(img)

    px = all_tris[order, :, 0] * scale + ox
    py = -all_tris[order, :, 1] * scale + oy
    sorted_cols = all_cols[order]

    for i in range(len(order)):
        poly = [(float(px[i, 0]), float(py[i, 0])), (float(px[i, 1]), float(py[i, 1])), (float(px[i, 2]), float(py[i, 2]))]
        c = (int(sorted_cols[i, 0]), int(sorted_cols[i, 1]), int(sorted_cols[i, 2]))
        draw.polygon(poly, fill=c)

    draw.rectangle([(0, 0), (img_w - 1, img_h - 1)], outline=(51, 65, 85), width=2)
    draw.text((16, 12), title, fill=(248, 250, 252))
    draw.text((16, 32), subtitle, fill=(148, 163, 184))
    return img


def main() -> None:
    cfg = json.loads(CFG_PATH.read_text(encoding="utf-8"))
    STL_DIR.mkdir(parents=True, exist_ok=True)
    THREEMF_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_PREVIEW.parent.mkdir(parents=True, exist_ok=True)

    box_cfg = cfg["box"]
    box_x0 = float(box_cfg["x0"])
    box_x1 = float(box_cfg["x1"])
    # Right-handed mapping (det = +1): X = +x, Y = -viewer_z (front = -Y, rear = +Y), Z = +y_up
    box_y0 = -float(box_cfg["z1"])
    box_y1 = -float(box_cfg["z0"])
    box_w = box_x1 - box_x0
    box_d = box_y1 - box_y0
    box_x_mid = 0.5 * (box_x0 + box_x1)
    box_y_mid = 0.5 * (box_y0 + box_y1)

    h_rear = float(box_cfg["hRear"])
    h_front = float(box_cfg["hFront"])
    h_left = float(box_cfg["hLeft"])
    h_right = float(box_cfg["hRight"])
    mid_h = round(0.5 * (h_rear + h_front), 2)
    slope_x = (h_right - h_left) / box_w
    slope_y = (h_rear - h_front) / box_d
    roof_n_len = math.sqrt(1.0 + slope_x * slope_x + slope_y * slope_y)
    tilt_x_deg = math.degrees(math.atan2(slope_y, math.sqrt(1.0 + slope_x * slope_x)))
    tilt_y_deg = -math.degrees(math.atan(slope_x))

    joint_cfg = cfg["joint"]
    seam_x = float(joint_cfg.get("seamX", 0.0))
    joint_tol = float(joint_cfg["toleranceMm"])
    dt_depth = float(joint_cfg["depthMm"])
    dt_neck = float(joint_cfg["neckMm"])
    dt_head = float(joint_cfg["headMm"])
    dt_rib_h = float(joint_cfg["ribThicknessMm"])
    dt_ys = sorted([-float(y) for y in joint_cfg["ys"]])
    rear_wall_key = bool(joint_cfg.get("rearWallKey", True))
    front_wall_key = bool(joint_cfg.get("frontWallKey", False))

    def roof_z(x: float, y: float) -> float:
        return mid_h + (x - box_x_mid) * slope_x + (y - box_y_mid) * slope_y

    def roof_halfspace_below(z_at_mid: float) -> m3d.Manifold:
        return (
            m3d.Manifold.cube((box_w * 2.0 + 120.0, box_d * 2.0 + 120.0, 400.0))
            .translate((-box_w - 60.0, -box_d - 60.0, -400.0))
            .rotate((tilt_x_deg, tilt_y_deg, 0.0))
            .translate((box_x_mid, box_y_mid, z_at_mid))
        )

    # 1. Outer sloped shell + base retention clip flanges with 45-deg print gussets
    outer_box = m3d.Manifold.cube((box_w, box_d, mid_h + 220.0)).translate((box_x0, box_y0, 0.0))
    outer_prism = outer_box ^ roof_halfspace_below(mid_h + PLATE_T * roof_n_len)

    clips = []
    for sx in (-1.0, 1.0):
        wall_x = box_x0 if sx < 0 else box_x1
        for cy in (-45.0, 55.0):
            flange_x = (wall_x - 8.0) if sx < 0 else wall_x
            clips.append(m3d.Manifold.cube((8.0, 16.0, 4.0)).translate((flange_x, cy - 8.0, 0.0)))
            pts = [(-8.0, 4.0), (0.0, 4.0), (0.0, 12.0)] if sx < 0 else [(0.0, 4.0), (8.0, 4.0), (0.0, 12.0)]
            gusset = (
                m3d.CrossSection([pts])
                .extrude(16.0)
                .translate((0.0, 0.0, -8.0))
                .rotate((90.0, 0.0, 0.0))
                .translate((wall_x, cy, 0.0))
            )
            clips.append(gusset)

    # 2. Inner hollow plenum
    inner_box = m3d.Manifold.cube((box_w - WALL_T * 2.0, box_d - WALL_T * 2.0, mid_h + 220.0)).translate(
        (box_x0 + WALL_T, box_y0 + WALL_T, -2.0)
    )
    inner_cavity = inner_box ^ roof_halfspace_below(mid_h)

    shell_body = outer_prism
    for c in clips:
        shell_body = shell_body + c
    shell_body = shell_body - inner_cavity

    # 3. Localized dovetail under-roof spine pads + front (box_y0) & rear (box_y1) seam alignment bosses
    roof_rib_slab = roof_halfspace_below(mid_h + 0.5 * roof_n_len) - roof_halfspace_below(
        mid_h - dt_rib_h * roof_n_len
    )
    pads_union = None
    for yc in dt_ys:
        p = m3d.Manifold.cube((dt_depth + 10.0, dt_head + 10.0, mid_h + 220.0)).translate(
            (seam_x - 4.0, yc - (dt_head * 0.5 + 5.0), 1.0)
        )
        pads_union = p if pads_union is None else (pads_union + p)
    pad_clip = m3d.Manifold.cube((box_w - 1.0, box_d - WALL_T * 2.0 + 1.0, mid_h + 220.0)).translate(
        (box_x0 + 0.5, box_y0 + WALL_T - 0.5, 1.0)
    )
    dovetail_pads = (roof_rib_slab ^ pads_union ^ pad_clip) if pads_union is not None else m3d.Manifold()

    full_body = shell_body + dovetail_pads
    if front_wall_key:
        front_boss_raw = m3d.Manifold.cube((12.0, 8.5, mid_h + 220.0)).translate(
            (seam_x - 2.0, box_y0 + WALL_T - 0.5, 0.0)
        )
        full_body = full_body + (front_boss_raw ^ roof_halfspace_below(mid_h + 0.5 * roof_n_len))
    if rear_wall_key:
        rear_boss_raw = m3d.Manifold.cube((12.0, 8.5, mid_h + 220.0)).translate(
            (seam_x - 2.0, box_y1 - WALL_T - 8.0, 0.0)
        )
        full_body = full_body + (rear_boss_raw ^ roof_halfspace_below(mid_h + 0.5 * roof_n_len))

    # 4. Subtract dynamic fan bores + M4 screw holes (Y = -viewer_cz)
    fan_cutters = None
    for f in cfg["fans"]:
        bore_r, pitch, hole_r = get_fan_dims(f.get("size", 80))
        fc_local = m3d.Manifold.cylinder(44.0, bore_r, circular_segments=CIRC_SEG, center=True)
        m4_cyl = m3d.Manifold.cylinder(44.0, hole_r, circular_segments=CIRC_SEG, center=True)
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                fc_local = fc_local + m4_cyl.translate((sx * pitch * 0.5, sy * pitch * 0.5, 0.0))
        fx = float(f["cx"])
        fy = -float(f["cz"])
        fc = fc_local.rotate((tilt_x_deg, tilt_y_deg, 0.0)).translate((fx, fy, roof_z(fx, fy)))
        fan_cutters = fc if fan_cutters is None else (fan_cutters + fc)

    # 5. Subtract custom wall cutouts (front = box_y0, rear = box_y1, left/right pos -> -pos)
    wall_cutters = []
    cutout_open_boxes = []
    for c in cfg["cutouts"]:
        w = c["wall"]
        raw_pos = float(c["pos"])
        pos = -raw_pos if w in ("left", "right") else raw_pos
        cw = float(c["width"])
        ch = float(c["height"])
        elev = float(c["elev"])
        if w == "front":
            top_lim = min(roof_z(pos - cw * 0.5, box_y0), roof_z(pos + cw * 0.5, box_y0)) - 3.0
        elif w == "rear":
            top_lim = min(roof_z(pos - cw * 0.5, box_y1), roof_z(pos + cw * 0.5, box_y1)) - 3.0
        elif w == "left":
            top_lim = min(roof_z(box_x0, pos - cw * 0.5), roof_z(box_x0, pos + cw * 0.5)) - 3.0
        else:
            top_lim = min(roof_z(box_x1, pos - cw * 0.5), roof_z(box_x1, pos + cw * 0.5)) - 3.0
        eff_top = min(elev + ch, top_lim)
        if eff_top <= elev + 0.5:
            continue
        cut_z0 = -2.0 if elev == 0.0 else elev
        cut_h = (eff_top + 2.0) if elev == 0.0 else (eff_top - elev)
        if w == "front":
            wc = m3d.Manifold.cube((cw, WALL_T + 12.0, cut_h)).translate((pos - cw * 0.5, box_y0 - 2.0, cut_z0))
            probe = m3d.Manifold.cube((max(4.0, cw - 4.0), WALL_T + 12.0, max(3.0, eff_top - elev - 2.0))).translate(
                (pos - max(2.0, cw * 0.5 - 2.0), box_y0 - 2.0, elev + 1.0)
            )
        elif w == "rear":
            wc = m3d.Manifold.cube((cw, WALL_T + 12.0, cut_h)).translate((pos - cw * 0.5, box_y1 - WALL_T - 10.0, cut_z0))
            probe = m3d.Manifold.cube((max(4.0, cw - 4.0), WALL_T + 12.0, max(3.0, eff_top - elev - 2.0))).translate(
                (pos - max(2.0, cw * 0.5 - 2.0), box_y1 - WALL_T - 10.0, elev + 1.0)
            )
        elif w == "left":
            wc = m3d.Manifold.cube((WALL_T + 12.0, cw, cut_h)).translate((box_x0 - 2.0, pos - cw * 0.5, cut_z0))
            probe = m3d.Manifold.cube((WALL_T + 12.0, max(4.0, cw - 4.0), max(3.0, eff_top - elev - 2.0))).translate(
                (box_x0 - 2.0, pos - max(2.0, cw * 0.5 - 2.0), elev + 1.0)
            )
        else:
            wc = m3d.Manifold.cube((WALL_T + 12.0, cw, cut_h)).translate((box_x1 - WALL_T - 10.0, pos - cw * 0.5, cut_z0))
            probe = m3d.Manifold.cube((WALL_T + 12.0, max(4.0, cw - 4.0), max(3.0, eff_top - elev - 2.0))).translate(
                (box_x1 - WALL_T - 10.0, pos - max(2.0, cw * 0.5 - 2.0), elev + 1.0)
            )
        wall_cutters.append(wc)
        cutout_open_boxes.append((c["id"], probe))

    assembled = full_body - fan_cutters if fan_cutters is not None else full_body
    for wc in wall_cutters:
        assembled = assembled - wc

    # 6. Split into interlocking left & right halves with exact 0.25 mm miter offset
    left_cutter = (
        make_dovetail_mask_2d(
            seam_x, box_y0, box_y1, WALL_T, dt_ys, dt_depth, dt_neck, dt_head,
            rear_wall_key, front_wall_key, expand=0.0,
        )
        .extrude(500.0)
        .translate((0.0, 0.0, -250.0))
    )
    right_cutter = (
        make_dovetail_mask_2d(
            seam_x, box_y0, box_y1, WALL_T, dt_ys, dt_depth, dt_neck, dt_head,
            rear_wall_key, front_wall_key, expand=joint_tol,
        )
        .extrude(500.0)
        .translate((0.0, 0.0, -250.0))
    )

    left_half = assembled ^ left_cutter
    right_half = assembled - right_cutter

    # 7. Automated geometric verification assertions (Manifold CSG + non-mirrored handedness checks)
    overlap_vol = (left_half ^ right_half).volume()
    assert overlap_vol == 0.0, f"Expected 0.0 overlap between halves, got {overlap_vol}"
    if h_rear > h_front:
        assert roof_z(box_x_mid, box_y1) > roof_z(box_x_mid, box_y0), "Expected rear (+Y) taller than front (-Y)!"

    ssd_cx = float(cfg["ssd"]["x"])
    ssd_cy = -float(cfg["ssd"]["z"])
    ssd_w = SSD_D if cfg["ssd"].get("rotated") else SSD_W
    ssd_d = SSD_W if cfg["ssd"].get("rotated") else SSD_D
    ssd_probe = m3d.Manifold.cube((ssd_w, ssd_d, SSD_H)).translate(
        (ssd_cx - ssd_w * 0.5, ssd_cy - ssd_d * 0.5, -4.0)
    )
    ssd_hit_vol = (assembled ^ ssd_probe).volume()
    assert ssd_hit_vol == 0.0, f"SSD collides with canopy: vol={ssd_hit_vol}"

    # Verify clearance from SSD top (13.0 mm above canopy Z=0) to sloped inner ceiling
    ssd_corners = [
        (ssd_cx + dx * ssd_w * 0.5, ssd_cy + dy * ssd_d * 0.5)
        for dx in (-1.0, 1.0)
        for dy in (-1.0, 1.0)
    ]
    calc_min_clr = min(roof_z(sx, sy) - (SSD_H - 4.0) for sx, sy in ssd_corners)
    assert calc_min_clr > 5.0, f"Insufficient SSD clearance: {calc_min_clr}"

    # Verify fan bores & cutout openings are completely open
    for idx, f in enumerate(cfg["fans"]):
        bore_r, _, _ = get_fan_dims(f.get("size", 80))
        fx = float(f["cx"])
        fy = -float(f["cz"])
        probe = (
            m3d.Manifold.cylinder(30.0, bore_r - 2.0, circular_segments=32, center=True)
            .rotate((tilt_x_deg, tilt_y_deg, 0.0))
            .translate((fx, fy, roof_z(fx, fy)))
        )
        v = (assembled ^ probe).volume()
        assert v == 0.0, f"Fan {idx} bore blocked: vol={v}"

    for cid, cprobe in cutout_open_boxes:
        assert (assembled ^ cprobe).volume() == 0.0, f"Wall cutout {cid} blocked!"

    # Handedness check: front-right vent (pos > seam_x) must cut right_half and leave left_half solid
    for c in cfg["cutouts"]:
        if c["wall"] == "front" and float(c["pos"]) > seam_x + 20.0:
            cpos = float(c["pos"])
            copen = m3d.Manifold.cube((10.0, WALL_T + 8.0, 6.0)).translate((cpos - 5.0, box_y0 - 2.0, 3.0))
            cmirror = m3d.Manifold.cube((10.0, WALL_T + 8.0, 6.0)).translate((-cpos - 5.0, box_y0 - 2.0, 3.0))
            assert (right_half ^ copen).volume() == 0.0, f"Front-right vent {c['id']} missing from right_half!"
            assert (left_half ^ cmirror).volume() > 50.0, f"Unexpected mirror cutout on left_half for {c['id']}!"

    # Verify dovetail tenons + front & rear seam alignment keys engage left & clear right
    for yc in dt_ys:
        dt_probe = m3d.Manifold.cube((4.0, 6.0, 2.0)).translate(
            (seam_x + 4.0, yc - 3.0, roof_z(seam_x + 6.0, yc) - 1.0)
        )
        assert (left_half ^ dt_probe).volume() > 15.0, f"Dovetail missing in left_half at y={yc}"
        assert (right_half ^ dt_probe).volume() == 0.0, f"Dovetail pocket blocked in right_half at y={yc}"

    if front_wall_key:
        front_seam_h = roof_z(seam_x + 3.0, box_y0) - 2.0
        front_probe_z0 = 3.0
        front_probe_h = max(4.0, min(10.0, front_seam_h - front_probe_z0))
        front_key_probe = m3d.Manifold.cube((3.0, 3.0, front_probe_h)).translate(
            (seam_x + 1.5, box_y0 + 3.0, front_probe_z0)
        )
        assert (left_half ^ front_key_probe).volume() > 25.0, "Front alignment key missing!"
        assert (right_half ^ front_key_probe).volume() == 0.0, "Front alignment key pocket blocked!"

    if rear_wall_key:
        rear_seam_h = roof_z(seam_x + 3.0, box_y1) - 2.0
        rear_probe_z0 = min(20.0, max(2.0, rear_seam_h - 14.0))
        rear_probe_h = max(4.0, min(18.0, rear_seam_h - rear_probe_z0))
        rear_key_probe = m3d.Manifold.cube((3.0, 3.0, rear_probe_h)).translate(
            (seam_x + 1.5, box_y1 - 6.0, rear_probe_z0)
        )
        assert (left_half ^ rear_key_probe).volume() > 25.0, "Rear alignment key missing!"
        assert (right_half ^ rear_key_probe).volume() == 0.0, "Rear alignment key pocket blocked!"

    # 8. Export binary STLs & run Trimesh watertightness/component/bed-fit checks
    left_print_m = snap_to_print_bed(left_half, tilt_x_deg, tilt_y_deg)
    right_print_m = snap_to_print_bed(right_half, tilt_x_deg, tilt_y_deg)
    standoffs_m = build_standoffs_grid()
    assembled_m = left_half + right_half

    exports = [
        ("01_canopy_left_print.stl", left_print_m, 1, True),
        ("02_canopy_right_print.stl", right_print_m, 1, True),
        ("03_keyboard_standoffs_x4.stl", standoffs_m, 4, True),
        ("00_assembled_preview.stl", assembled_m, 2, False),
    ]

    report = []
    loaded_meshes = {}
    for fname, m_obj, expected_bodies, check_bed in exports:
        tm = manifold_to_trimesh(m_obj)
        out_path = STL_DIR / fname
        tm.export(str(out_path))
        reloaded = trimesh.load(str(out_path), force="mesh")
        loaded_meshes[fname] = reloaded

        assert reloaded.is_watertight, f"{fname} is NOT watertight!"
        assert reloaded.is_volume, f"{fname} does not enclose positive volume!"
        assert reloaded.volume > 0.0, f"{fname} has non-positive volume!"
        bodies = reloaded.split(only_watertight=False)
        assert len(bodies) == expected_bodies, f"{fname} expected {expected_bodies} bodies, got {len(bodies)}"

        bmin, bmax = reloaded.bounds
        dims = bmax - bmin
        assert abs(bmin[2]) < 0.02, f"{fname} min_z = {bmin[2]:.4f}, expected ~0.0"
        if check_bed:
            assert dims[0] <= 220.0 and dims[1] <= 220.0, f"{fname} exceeds 220x220 bed: {dims}"

        vol_cm3 = reloaded.volume / 1000.0
        petg_g = vol_cm3 * 1.27
        report.append(
            {
                "file": fname,
                "watertight": bool(reloaded.is_watertight),
                "bodies": len(bodies),
                "triangles": int(len(reloaded.faces)),
                "dims_mm": [round(float(x), 2) for x in dims],
                "min_z": round(float(bmin[2]), 3),
                "volume_cm3": round(float(vol_cm3), 2),
                "petg_grams_100pct": round(float(petg_g), 1),
            }
        )

    # 8b. Export Bambu Studio ready .3mf files (unit="millimeter") & verify XML + reloaded scenes
    def export_and_verify_3mf(fname: str, items: list[tuple[str, trimesh.Trimesh]]) -> dict:
        sc = trimesh.Scene()
        for obj_name, obj_mesh in items:
            sc.add_geometry(obj_mesh.copy(), node_name=obj_name, geom_name=obj_name)
        sc.units = "mm"
        out_path = THREEMF_DIR / fname
        data = sc.export(file_type="3mf")
        out_path.write_bytes(data)

        with zipfile.ZipFile(out_path, "r") as zf:
            names = zf.namelist()
            assert "3D/3dmodel.model" in names, f"{fname} missing 3D/3dmodel.model"
            xml_text = zf.read("3D/3dmodel.model").decode("utf-8")
            assert 'unit="millimeter"' in xml_text, f"{fname} missing unit=millimeter in XML"
            for obj_name, _ in items:
                assert f'name="{obj_name}"' in xml_text, f"{fname} missing object name {obj_name}"

        reloaded_sc = trimesh.load(str(out_path), force="scene")
        assert len(reloaded_sc.geometry) == len(items), (
            f"{fname} expected {len(items)} objects, got {len(reloaded_sc.geometry)}"
        )
        obj_summaries = []
        for g_name, geom in reloaded_sc.geometry.items():
            assert geom.is_watertight, f"{fname}:{g_name} is NOT watertight!"
            assert geom.volume > 0.0, f"{fname}:{g_name} has non-positive volume!"
            bmin, bmax = geom.bounds
            assert abs(bmin[2]) < 0.02, f"{fname}:{g_name} min_z = {bmin[2]:.4f}, expected ~0.0"
            dims = bmax - bmin
            obj_summaries.append({
                "name": g_name,
                "dims_mm": [round(float(x), 2) for x in dims],
                "min_z": round(float(bmin[2]), 3),
                "watertight": bool(geom.is_watertight),
            })

        return {
            "file": fname,
            "bytes": int(out_path.stat().st_size),
            "object_count": len(obj_summaries),
            "objects": obj_summaries,
        }

    m_left_3mf = loaded_meshes["01_canopy_left_print.stl"]
    m_right_3mf = loaded_meshes["02_canopy_right_print.stl"]
    m_stands_3mf = loaded_meshes["03_keyboard_standoffs_x4.stl"]

    m_right_shifted = m_right_3mf.copy()
    m_right_shifted.apply_translation((200.0, 0.0, 0.0))
    m_stands_shifted = m_stands_3mf.copy()
    m_stands_shifted.apply_translation((-150.0, 0.0, 0.0))

    threemf_specs = [
        ("01_canopy_left_print.3mf", [("canopy_left_print", m_left_3mf)]),
        ("02_canopy_right_print.3mf", [("canopy_right_print", m_right_3mf)]),
        ("03_keyboard_standoffs_x4.3mf", [("keyboard_standoffs_x4", m_stands_3mf)]),
        (
            "ideapad_4fan_all_parts_bambu.3mf",
            [
                ("canopy_left_print", m_left_3mf),
                ("canopy_right_print", m_right_shifted),
                ("keyboard_standoffs_x4", m_stands_shifted),
            ],
        ),
    ]
    threemf_report = [export_and_verify_3mf(fn, objs) for fn, objs in threemf_specs]

    # 9. Render 2x2 verification PNG for visual inspection
    lm_upright = manifold_to_trimesh(left_half)
    rm_upright = manifold_to_trimesh(right_half)
    keys_desc = " & ".join(
        ([f"rear key"] if rear_wall_key else []) + ([f"front key"] if front_wall_key else [])
    )
    cut_desc = ", ".join(
        f"{c['wall']} {int(round(c['width']))}x{int(round(c['height']))}@{int(round(c['pos']))}"
        for c in cfg["cutouts"]
    )
    q1 = render_shaded_quadrant(
        lm_upright, 700, 500, (-62.0, 0.0, -24.0), (217, 119, 6),
        "1. Front-Right 3/4 Upright View", f"Left (#d97706) + Right (#64748b) | Front vent on Front-Right",
        secondary_mesh=rm_upright, secondary_rgb=(100, 116, 139)
    )
    q2 = render_shaded_quadrant(
        lm_upright, 700, 500, (0.0, 0.0, 0.0), (217, 119, 6),
        "2. Top Orthographic View (Rear=+Y Top, Front=-Y Bot)", f"{len(cfg['fans'])}x fans + {len(dt_ys)}x dovetails + {keys_desc}",
        secondary_mesh=rm_upright, secondary_rgb=(100, 116, 139)
    )
    lp_print = loaded_meshes["01_canopy_left_print.stl"]
    rp_print = loaded_meshes["02_canopy_right_print.stl"].copy()
    rp_print.apply_translation((115.0, 0.0, 0.0))
    lp_shifted = lp_print.copy()
    lp_shifted.apply_translation((-115.0, 0.0, 0.0))
    q3 = render_shaded_quadrant(
        lp_shifted, 700, 500, (-52.0, 15.0, 18.0), (217, 119, 6),
        "3. Print Orientation (Roof Down Z = 0)", "01_canopy_left_print & 02_canopy_right_print (fit 220x220)",
        secondary_mesh=rp_print, secondary_rgb=(100, 116, 139)
    )
    q4 = render_shaded_quadrant(
        lm_upright, 700, 500, (-90.0, 0.0, 0.0), (217, 119, 6),
        "4. Front Wall Elevation (X Left->Right)", f"{cut_desc} + {keys_desc}",
        secondary_mesh=rm_upright, secondary_rgb=(100, 116, 139)
    )

    canvas = Image.new("RGB", (1400, 1000), (15, 23, 42))
    canvas.paste(q1, (0, 0))
    canvas.paste(q2, (700, 0))
    canvas.paste(q3, (0, 500))
    canvas.paste(q4, (700, 500))
    canvas.save(str(SCRATCH_PREVIEW))

    print("STL_EXPORT_VERIFIED", json.dumps({
        "mid_h": mid_h,
        "overlap_vol": overlap_vol,
        "ssd_min_clearance_mm": round(calc_min_clr, 2),
        "exports": report,
        "threemf_exports": threemf_report,
        "preview_png": str(SCRATCH_PREVIEW)
    }, indent=2))


if __name__ == "__main__":
    main()

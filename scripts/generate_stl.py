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

BOX_HALF_W = 166.0
BOX_Z0 = -108.0
BOX_Z1 = 98.0
WALL_T = 3.2
PLATE_T = 4.0

FAN_BORE_R = 38.0
FAN_PITCH = 71.5
M4_R = 2.2
CIRC_SEG = 64


def manifold_to_trimesh(m: m3d.Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    return trimesh.Trimesh(vertices=verts, faces=tris, process=True)


def make_dovetail_mask_2d(
    box_z0: float,
    wall_t: float,
    dovetail_ys: list[float],
    depth: float,
    neck: float,
    head: float,
    rear_wall_key: bool,
    expand: float = 0.0,
) -> m3d.CrossSection:
    sq_left = m3d.CrossSection.square((500.0, 1000.0)).translate((-500.0, -500.0))
    parts = [sq_left]
    for yc in dovetail_ys:
        pts = [
            (-0.5, yc - neck * 0.5),
            (depth, yc - head * 0.5),
            (depth, yc + head * 0.5),
            (-0.5, yc + neck * 0.5),
        ]
        parts.append(m3d.CrossSection([pts]))
    if rear_wall_key:
        parts.append(
            m3d.CrossSection.square((6.5, wall_t + 4.0)).translate((-0.5, box_z0 + 1.4))
        )
    mask = parts[0]
    for p in parts[1:]:
        mask = mask + p
    if expand > 0.0:
        mask = mask.offset(expand, m3d.JoinType.Miter)
    return mask


def snap_to_print_bed(m: m3d.Manifold, box_tilt: float) -> m3d.Manifold:
    """Rotate roof-down onto Z = 0 and center XY footprint."""
    rotated = m.rotate((180.0 - box_tilt, 0.0, 0.0))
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

    box_tilt = float(cfg["boxTiltDeg"])
    canopy_h = float(cfg["canopyHeightMm"])
    standoffs_on = bool(cfg.get("standoffs", True))
    joint_cfg = cfg["joint"]
    joint_tol = float(joint_cfg["toleranceMm"])
    dt_depth = float(joint_cfg["depthMm"])
    dt_neck = float(joint_cfg["neckMm"])
    dt_head = float(joint_cfg["headMm"])
    dt_rib_h = float(joint_cfg["ribThicknessMm"])
    dt_ys = [float(y) for y in joint_cfg["ys"]]
    rear_wall_key = bool(joint_cfg.get("rearWallKey", True))

    tan_t = math.tan(math.radians(box_tilt))
    cos_t = math.cos(math.radians(box_tilt))
    y_stand = 8.0 if standoffs_on else 0.0
    y_gasket_top = y_stand + LAPTOP_H + 4.0
    min_mid = 16.0 + max(abs(BOX_Z0), abs(BOX_Z1)) * abs(tan_t)
    desired_mid = canopy_h - y_gasket_top
    mid_h = round(max(min_mid, desired_mid), 2)

    def roof_z(y: float) -> float:
        return mid_h + y * tan_t

    # 1. Outer sloped shell + base retention clip flanges with 45-deg print gussets
    outer_box = m3d.Manifold.cube((BOX_HALF_W * 2.0, BOX_Z1 - BOX_Z0, mid_h + 140.0)).translate(
        (-BOX_HALF_W, BOX_Z0, 0.0)
    )
    outer_roof_cap = (
        m3d.Manifold.cube((BOX_HALF_W * 2.0 + 10.0, 440.0, 320.0))
        .translate((-BOX_HALF_W - 5.0, -220.0, -320.0))
        .rotate((box_tilt, 0.0, 0.0))
        .translate((0.0, 0.0, mid_h + PLATE_T / cos_t))
    )
    outer_prism = outer_box ^ outer_roof_cap

    clips = []
    for sx in (-1.0, 1.0):
        for cy in (-55.0, 45.0):
            flange_x = (-BOX_HALF_W - 8.0) if sx < 0 else BOX_HALF_W
            clips.append(m3d.Manifold.cube((8.0, 16.0, 4.0)).translate((flange_x, cy - 8.0, 0.0)))
            pts = [(-8.0, 4.0), (0.0, 4.0), (0.0, 12.0)] if sx < 0 else [(0.0, 4.0), (8.0, 4.0), (0.0, 12.0)]
            gusset = (
                m3d.CrossSection([pts])
                .extrude(16.0)
                .translate((0.0, 0.0, -8.0))
                .rotate((90.0, 0.0, 0.0))
                .translate((sx * BOX_HALF_W, cy, 0.0))
            )
            clips.append(gusset)

    # 2. Inner hollow plenum
    inner_box = m3d.Manifold.cube(
        ((BOX_HALF_W - WALL_T) * 2.0, (BOX_Z1 - BOX_Z0) - WALL_T * 2.0, mid_h + 140.0)
    ).translate((-BOX_HALF_W + WALL_T, BOX_Z0 + WALL_T, -2.0))
    inner_roof_cap = (
        m3d.Manifold.cube((BOX_HALF_W * 2.0 + 10.0, 440.0, 320.0))
        .translate((-BOX_HALF_W - 5.0, -220.0, -320.0))
        .rotate((box_tilt, 0.0, 0.0))
        .translate((0.0, 0.0, mid_h))
    )
    inner_cavity = inner_box ^ inner_roof_cap

    shell_body = outer_prism
    for c in clips:
        shell_body = shell_body + c
    shell_body = shell_body - inner_cavity

    # 3. Localized dovetail under-roof spine pads + internal rear seam alignment boss
    pad_len_y = (dt_head + 10.0) / cos_t
    pad_box = m3d.Manifold.cube((dt_depth + 10.0, pad_len_y, dt_rib_h + 1.0))
    pads_union = None
    for yc in dt_ys:
        p = (
            pad_box.translate((-4.0, yc / cos_t - pad_len_y * 0.5, -dt_rib_h - 0.5))
            .rotate((box_tilt, 0.0, 0.0))
            .translate((0.0, 0.0, mid_h + 0.5))
        )
        pads_union = p if pads_union is None else (pads_union + p)
    pad_clip = m3d.Manifold.cube(
        ((BOX_HALF_W - 0.5) * 2.0, (BOX_Z1 - BOX_Z0) - WALL_T * 2.0 + 1.0, mid_h + 140.0)
    ).translate((-BOX_HALF_W + 0.5, BOX_Z0 + WALL_T - 0.5, 1.0))
    dovetail_pads = pads_union ^ pad_clip

    rear_boss_raw = m3d.Manifold.cube((12.0, 8.5, mid_h + 140.0)).translate((-2.0, BOX_Z0 + WALL_T - 0.5, 0.0))
    boss_roof_cap = (
        m3d.Manifold.cube((BOX_HALF_W * 2.0 + 10.0, 440.0, 320.0))
        .translate((-BOX_HALF_W - 5.0, -220.0, -320.0))
        .rotate((box_tilt, 0.0, 0.0))
        .translate((0.0, 0.0, mid_h + 0.5))
    )
    rear_boss = rear_boss_raw ^ boss_roof_cap

    full_body = shell_body + dovetail_pads + rear_boss

    # 4. Subtract 4x sloped fan bores (D76) + 16x M4 holes (71.5x71.5 pitch)
    bore_cyl = m3d.Manifold.cylinder(40.0, FAN_BORE_R, circular_segments=CIRC_SEG, center=True)
    m4_cyl = m3d.Manifold.cylinder(40.0, M4_R, circular_segments=CIRC_SEG, center=True)
    fan_cutter_template = bore_cyl
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            fan_cutter_template = fan_cutter_template + m4_cyl.translate(
                (sx * FAN_PITCH * 0.5, sy * FAN_PITCH * 0.5, 0.0)
            )
    fan_cutter_template = fan_cutter_template.rotate((box_tilt, 0.0, 0.0))

    fan_cutters = None
    for f in cfg["fans"]:
        fc = fan_cutter_template.translate((float(f["cx"]), float(f["cz"]), roof_z(float(f["cz"]))))
        fan_cutters = fc if fan_cutters is None else (fan_cutters + fc)

    # 5. Subtract custom wall cutouts
    wall_cutters = []
    for c in cfg["cutouts"]:
        w = c["wall"]
        pos = float(c["pos"])
        cw = float(c["width"])
        ch = float(c["height"])
        elev = float(c["elev"])
        if w == "rear":
            top_lim = roof_z(BOX_Z0) - 3.0
        elif w == "front":
            top_lim = roof_z(BOX_Z1) - 3.0
        else:
            top_lim = min(roof_z(pos - cw * 0.5), roof_z(pos + cw * 0.5)) - 3.0
        eff_top = min(elev + ch, top_lim)
        if eff_top <= elev + 0.5:
            continue
        cut_z0 = -2.0 if elev == 0.0 else elev
        cut_h = (eff_top + 2.0) if elev == 0.0 else (eff_top - elev)
        if w == "rear":
            wc = m3d.Manifold.cube((cw, WALL_T + 12.0, cut_h)).translate((pos - cw * 0.5, BOX_Z0 - 2.0, cut_z0))
        elif w == "front":
            wc = m3d.Manifold.cube((cw, WALL_T + 6.0, cut_h)).translate((pos - cw * 0.5, BOX_Z1 - WALL_T - 4.0, cut_z0))
        elif w == "left":
            wc = m3d.Manifold.cube((WALL_T + 6.0, cw, cut_h)).translate((-BOX_HALF_W - 2.0, pos - cw * 0.5, cut_z0))
        else:
            wc = m3d.Manifold.cube((WALL_T + 6.0, cw, cut_h)).translate((BOX_HALF_W - WALL_T - 4.0, pos - cw * 0.5, cut_z0))
        wall_cutters.append(wc)

    assembled = full_body - fan_cutters
    for wc in wall_cutters:
        assembled = assembled - wc

    # 6. Split into interlocking left & right halves with exact 0.25 mm miter offset
    left_cutter = (
        make_dovetail_mask_2d(
            BOX_Z0, WALL_T, dt_ys, dt_depth, dt_neck, dt_head, rear_wall_key, expand=0.0
        )
        .extrude(500.0)
        .translate((0.0, 0.0, -250.0))
    )
    right_cutter = (
        make_dovetail_mask_2d(
            BOX_Z0, WALL_T, dt_ys, dt_depth, dt_neck, dt_head, rear_wall_key, expand=joint_tol
        )
        .extrude(500.0)
        .translate((0.0, 0.0, -250.0))
    )

    left_half = assembled ^ left_cutter
    right_half = assembled - right_cutter

    # 7. Automated geometric verification assertions (Manifold CSG checks)
    overlap_vol = (left_half ^ right_half).volume()
    assert overlap_vol == 0.0, f"Expected 0.0 overlap between halves, got {overlap_vol}"

    ssd_cx = float(cfg["ssd"]["x"])
    ssd_cz = float(cfg["ssd"]["z"])
    ssd_w = SSD_D if cfg["ssd"].get("rotated") else SSD_W
    ssd_d = SSD_W if cfg["ssd"].get("rotated") else SSD_D
    ssd_z_base = 4.0  # SSD sits on top of laptop (yLapTop), canopy starts at yGasketTop = +4 mm above laptop
    # Wait: canopy Z=0 corresponds to yGasketTop (yLapTop + 4 mm), so SSD top is SSD_H - 4 = 13.0 mm above canopy Z=0
    ssd_probe = m3d.Manifold.cube((ssd_w, ssd_d, SSD_H)).translate(
        (ssd_cx - ssd_w * 0.5, ssd_cz - ssd_d * 0.5, -4.0)
    )
    ssd_hit_vol = (assembled ^ ssd_probe).volume()
    assert ssd_hit_vol == 0.0, f"SSD collides with canopy: vol={ssd_hit_vol}"

    # Verify clearance from SSD top (13.0 mm above canopy Z=0) to sloped inner ceiling at front edge
    ssd_front_y = ssd_cz + ssd_d * 0.5
    calc_min_clr = roof_z(ssd_front_y) - (SSD_H - 4.0)
    assert abs(calc_min_clr - 39.8) < 0.15, f"Unexpected min SSD clearance: {calc_min_clr}"

    # Verify fan bores & cutout openings are completely open
    for idx, f in enumerate(cfg["fans"]):
        probe = (
            m3d.Manifold.cylinder(30.0, FAN_BORE_R - 2.0, circular_segments=32, center=True)
            .rotate((box_tilt, 0.0, 0.0))
            .translate((float(f["cx"]), float(f["cz"]), roof_z(float(f["cz"]))))
        )
        v = (assembled ^ probe).volume()
        assert v == 0.0, f"Fan {idx} bore blocked: vol={v}"

    cut1_probe = m3d.Manifold.cube((69.0, 20.0, 12.0)).translate((5.0 - 34.5, BOX_Z0 - 4.0, 1.0))
    cut2_probe = m3d.Manifold.cube((22.0, 20.0, 12.0)).translate((0.0 - 11.0, BOX_Z1 - 10.0, 8.0))
    assert (assembled ^ cut1_probe).volume() == 0.0, "Rear cable notch cut1 blocked!"
    assert (assembled ^ cut2_probe).volume() == 0.0, "Front vent cut2 blocked!"

    # Verify 3 dovetail tenons + upper rear-wall key (above 14 mm cable notch) engage left & clear right
    for yc in dt_ys:
        dt_probe = m3d.Manifold.cube((4.0, 6.0, 2.0)).translate((4.0, yc - 3.0, roof_z(yc) + 1.0))
        assert (left_half ^ dt_probe).volume() > 20.0, f"Dovetail missing in left_half at y={yc}"
        assert (right_half ^ dt_probe).volume() == 0.0, f"Dovetail pocket blocked in right_half at y={yc}"

    rear_key_probe = m3d.Manifold.cube((3.0, 3.0, 20.0)).translate((1.5, BOX_Z0 + 3.0, 25.0))
    assert (left_half ^ rear_key_probe).volume() > 50.0, "Rear alignment key missing above cable slot!"
    assert (right_half ^ rear_key_probe).volume() == 0.0, "Rear alignment key pocket blocked!"

    # 8. Export binary STLs & run Trimesh watertightness/component/bed-fit checks
    left_print_m = snap_to_print_bed(left_half, box_tilt)
    right_print_m = snap_to_print_bed(right_half, box_tilt)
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
    q1 = render_shaded_quadrant(
        lm_upright, 700, 500, (-58.0, 22.0, -32.0), (217, 119, 6),
        "1. Assembled Isometric (3/4 View)", "Left (#d97706) + Right (#64748b) interlocked at X = 0",
        secondary_mesh=rm_upright, secondary_rgb=(100, 116, 139)
    )
    q2 = render_shaded_quadrant(
        lm_upright, 700, 500, (0.0, 0.0, 0.0), (217, 119, 6),
        "2. Top Orthographic View (X-Y)", "4x D76 bores + 16x M4 holes + 3x Dovetails at X = 0",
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
        "4. Front / Rear Cutout Profile", "Rear 71x14mm cable slot + Front 24x14mm vent + 45deg gussets",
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

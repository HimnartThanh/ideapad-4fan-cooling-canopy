// ============================================================================
// Parametric 3D Printable Cooling Canopy — IdeaPad Gaming 3 15IAH7 (82S9)
// Baked 1:1 from user's verified custom JSON configuration (1 unit = 1 mm)
// Coordinate mapping: X = width, Y = front(+) / rear(-), Z = height up
// Split halves interlock at X = 0 via 3 vertical-slide dovetails + rear key
// ============================================================================

part = "all"; // "all" | "left" | "right" | "divider" | "standoffs"
print_orientation = false; // Set true to flip "left"/"right" roof-down at Z = 0
$fn = 64;

enclosure_mode = "sealed"; // "sealed" | "open"
box_half_w = 166;
box_z0 = -108;
box_z1 = 98;
wall_t = 3.2;
plate_t = 4;
box_tilt = -10; // deg (negative = rear higher)
mid_h = 48.2;
canopy_h = 82;
bridge_half_w = 198;
bridge_z0 = -112;
bridge_z1 = 90;
legs_rear_y = -100;
legs_front_y = 78;
divider_enabled = false;
divider_y = -11;

// Interlocking Dovetail Joint Parameters (1:1 vertical Z slide-in assembly)
joint_tol = 0.25;
dovetail_depth = 10;
dovetail_neck = 11;
dovetail_head = 17;
dovetail_rib_h = 2;
dovetail_ys = [-88, -7, 74];

fan_bore_d = 76;
fan_pitch = 71.5;
m4_hole_d = 4.4;

// Fan centers [cx, cz] (cz maps to OpenSCAD Y)
fans = [
  [-72, -53], // fan0: in
  [72, -53], // fan1: in
  [-111, 46], // fan2: in
  [111, 46] // fan3: in
];

// Wall cutouts [wall, pos, width, height, elev]
cutouts = [
  ["rear", 5, 71, 14, 0], // cable
  ["front", 0, 24, 14, 7] // vent
];

function roof_z(y) = mid_h + y * tan(box_tilt);

module fan_cutouts_at_roof(use_slope) {
  for (f = fans) {
    fz = use_slope ? roof_z(f[1]) : canopy_h;
    ang = use_slope ? box_tilt : 0;
    translate([f[0], f[1], fz])
      rotate([ang, 0, 0]) {
        cylinder(d = fan_bore_d, h = 40, center = true);
        for (sx = [-1, 1], sy = [-1, 1])
          translate([sx * fan_pitch / 2, sy * fan_pitch / 2, 0])
            cylinder(d = m4_hole_d, h = 40, center = true);
      }
  }
}

module wall_cutouts() {
  for (c = cutouts) {
    w = c[0]; pos = c[1]; cw = c[2]; ch = c[3]; elev = c[4];
    top_lim = (w == "rear" ? roof_z(box_z0) : (w == "front" ? roof_z(box_z1) : min(roof_z(pos - cw / 2), roof_z(pos + cw / 2)))) - 3;
    eff_top = min(elev + ch, top_lim);
    if (eff_top > elev + 0.5) {
      cut_z0 = (elev == 0) ? -2 : elev;
      cut_h = (elev == 0) ? (eff_top + 2) : (eff_top - elev);
      if (w == "rear")
        translate([pos - cw / 2, box_z0 - 2, cut_z0]) cube([cw, wall_t + 12, cut_h]);
      else if (w == "front")
        translate([pos - cw / 2, box_z1 - wall_t - 4, cut_z0]) cube([cw, wall_t + 6, cut_h]);
      else if (w == "left")
        translate([-box_half_w - 2, pos - cw / 2, cut_z0]) cube([wall_t + 6, cw, cut_h]);
      else
        translate([box_half_w - wall_t - 4, pos - cw / 2, cut_z0]) cube([wall_t + 6, cw, cut_h]);
    }
  }
}

module dovetail_spine_pads() {
  intersection() {
    union() {
      for (yc = dovetail_ys)
        translate([0, 0, mid_h + 0.5])
          rotate([box_tilt, 0, 0])
            translate([-4, yc / cos(box_tilt) - (dovetail_head / 2 + 5) / cos(box_tilt), -dovetail_rib_h - 0.5])
              cube([dovetail_depth + 10, (dovetail_head + 10) / cos(box_tilt), dovetail_rib_h + 1]);
    }
    translate([-box_half_w + 0.5, box_z0 + wall_t - 0.5, 1])
      cube([(box_half_w - 0.5) * 2, (box_z1 - box_z0) - wall_t * 2 + 1, mid_h + 140]);
  }
}

module rear_seam_boss() {
  intersection() {
    translate([-2, box_z0 + wall_t - 0.5, 0])
      cube([12, 8.5, mid_h + 140]);
    translate([0, 0, mid_h + 0.5])
      rotate([box_tilt, 0, 0])
        translate([-box_half_w - 5, -220, -320])
          cube([box_half_w * 2 + 10, 440, 320]);
  }
}

module dovetail_spine_pads_flat() {
  for (yc = dovetail_ys)
    translate([-4, yc - (dovetail_head / 2 + 4), canopy_h - dovetail_rib_h])
      cube([dovetail_depth + 9, dovetail_head + 8, dovetail_rib_h + 0.5]);
}

module sealed_box_solid() {
  difference() {
    union() {
      difference() {
        union() {
          intersection() {
            translate([-box_half_w, box_z0, 0])
              cube([box_half_w * 2, box_z1 - box_z0, mid_h + 140]);
            translate([0, 0, mid_h + plate_t / cos(box_tilt)])
              rotate([box_tilt, 0, 0])
                translate([-box_half_w - 5, -220, -320])
                  cube([box_half_w * 2 + 10, 440, 320]);
          }
          // 4 Flush Retention Clip Flanges at Base (Z = 0..4) + 45-deg print gussets (Z = 4..12)
          for (sx = [-1, 1], cy = [-55, 45]) {
            translate([sx < 0 ? (-box_half_w - 8) : box_half_w, cy - 8, 0])
              cube([8, 16, 4]);
            translate([sx < 0 ? -box_half_w : box_half_w, cy, 0])
              rotate([90, 0, 0])
                linear_extrude(height = 16, center = true)
                  polygon(points = [[0, 4], [sx * 8, 4], [0, 12]]);
          }
        }
        // Hollow inner plenum
        intersection() {
          translate([-box_half_w + wall_t, box_z0 + wall_t, -2])
            cube([(box_half_w - wall_t) * 2, (box_z1 - box_z0) - wall_t * 2, mid_h + 140]);
          translate([0, 0, mid_h])
            rotate([box_tilt, 0, 0])
              translate([-box_half_w - 5, -220, -320])
                cube([box_half_w * 2 + 10, 440, 320]);
        }
      }
      dovetail_spine_pads();
      rear_seam_boss();
    }
    fan_cutouts_at_roof(true);
    wall_cutouts();
  }
}

module divider_plate() {
  intersection() {
    translate([-box_half_w + wall_t - 0.5, divider_y - wall_t / 2, 0])
      cube([(box_half_w - wall_t) * 2 + 1, wall_t, mid_h + 140]);
    translate([0, 0, mid_h + 0.5])
      rotate([box_tilt, 0, 0])
        translate([-box_half_w - 5, -220, -320])
          cube([box_half_w * 2 + 10, 440, 320]);
  }
}

module open_bridge_solid() {
  difference() {
    union() {
      translate([-bridge_half_w, bridge_z0, canopy_h])
        cube([bridge_half_w * 2, bridge_z1 - bridge_z0, plate_t]);
      dovetail_spine_pads_flat();
      for (sx = [-1, 1], ly = [legs_rear_y, legs_front_y])
        translate([sx < 0 ? (-bridge_half_w) : (bridge_half_w - 12), ly - 8, 0])
          cube([12, 16, canopy_h]);
    }
    fan_cutouts_at_roof(false);
  }
}

module keyboard_standoffs() {
  for (px = [-140, 116], py = [-96, 86])
    translate([px, py, 0]) cube([24, 24, 8]);
}

module assembly_body() {
  if (enclosure_mode == "sealed") {
    sealed_box_solid();
    if (divider_enabled) divider_plate();
  } else {
    open_bridge_solid();
  }
}

module dovetail_2d(yc, depth, neck, head) {
  polygon(points = [
    [-0.5, yc - neck / 2],
    [depth, yc - head / 2],
    [depth, yc + head / 2],
    [-0.5, yc + neck / 2]
  ]);
}

module left_mask_2d(expand = 0) {
  offset(delta = expand) {
    union() {
      translate([-500, -500]) square([500, 1000]);
      for (yc = dovetail_ys)
        dovetail_2d(yc, dovetail_depth, dovetail_neck, dovetail_head);
      if (enclosure_mode == "sealed")
        translate([-0.5, box_z0 + 1.4]) square([6.5, wall_t + 4.0]);
    }
  }
}

module left_half() {
  intersection() {
    assembly_body();
    linear_extrude(height = 500, center = true)
      left_mask_2d(0);
  }
}

module right_half() {
  difference() {
    assembly_body();
    linear_extrude(height = 500, center = true)
      left_mask_2d(joint_tol);
  }
}

module orient_for_print() {
  if (print_orientation) {
    if (enclosure_mode == "sealed")
      rotate([180 - box_tilt, 0, 0])
        translate([0, 0, -(mid_h + plate_t / cos(box_tilt))])
          children();
    else
      rotate([180, 0, 0])
        translate([0, 0, -(canopy_h + plate_t)])
          children();
  } else {
    children();
  }
}

if (part == "all") {
  color("#d97706") left_half();
  color("#64748b") right_half();
} else if (part == "left") {
  orient_for_print() left_half();
} else if (part == "right") {
  orient_for_print() right_half();
} else if (part == "divider") {
  divider_plate();
} else if (part == "standoffs") {
  keyboard_standoffs();
}

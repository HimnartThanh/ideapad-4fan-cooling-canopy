// ============================================================================
// Parametric 3D Printable Cooling Canopy — IdeaPad Gaming 3 15IAH7 (82S9)
// Auto-generated 1:1 from live 3D viewer state (1 unit = 1 mm)
// Coordinate mapping: X = right(+), Y = rear(+) / front(-) [= -viewer_z], Z = height up (right-handed, det = +1)
// Split halves interlock at X = 0 via 2 vertical-slide dovetails + rear key & front key
// ============================================================================

part = "all"; // "all" | "left" | "right" | "divider" | "standoffs"
print_orientation = false; // Set true to flip "left"/"right" roof-down at Z = 0
$fn = 64;

enclosure_mode = "sealed"; // "sealed" | "open"
box_x0 = -165;
box_x1 = 165;
box_y0 = -107;
box_y1 = 92;
box_x_mid = (box_x0 + box_x1) / 2;
box_y_mid = (box_y0 + box_y1) / 2;
seam_x = 0;
wall_t = 3.2;
plate_t = 4;
mid_h = 37.5;
slope_x = 0; // dZ/dX (right - left) / width
slope_y = 0.175879; // dZ/dY (rear - front) / depth
roof_n_len = sqrt(1 + slope_x * slope_x + slope_y * slope_y);
tilt_x_deg = atan2(slope_y, sqrt(1 + slope_x * slope_x));
tilt_y_deg = -atan(slope_x);
canopy_h = 71;
bridge_half_w = 198;
bridge_y0 = -90;
bridge_y1 = 112;
legs_rear_y = 100;
legs_front_y = -78;
divider_enabled = false;
divider_y = 11;

// Interlocking Dovetail Joint Parameters (1:1 vertical Z slide-in assembly)
joint_tol = 0.25;
dovetail_depth = 10;
dovetail_neck = 11;
dovetail_head = 17;
dovetail_rib_h = 2;
dovetail_ys = [-71, 59];
rear_wall_key = true;
front_wall_key = true;

fan_bore_d = 76;
fan_pitch = 71.5;
m4_hole_d = 4.4;

// Fan parameters [cx, cy, bore_d, pitch, screw_hole_d] (cy = -viewer_cz)
fans = [
  [-102, 33, 76, 71.5, 4.4], // fan4 (80mm): in
  [102, 33, 76, 71.5, 4.4], // fan6 (80mm): in
  [-1, -4, 76, 71.5, 4.4] // fan7 (80mm): in
];

// Wall cutouts [wall, pos, width, height, elev]
cutouts = [
  ["front", 127, 57, 20, 0], // vent
  ["rear", 6, 54, 14, 0] // vent
];

function roof_z(x, y) = mid_h + (x - box_x_mid) * slope_x + (y - box_y_mid) * slope_y;

module roof_halfspace_below(z_at_mid) {
  translate([box_x_mid, box_y_mid, z_at_mid])
    rotate([tilt_x_deg, tilt_y_deg, 0])
      translate([-(box_x1 - box_x0) - 60, -(box_y1 - box_y0) - 60, -400])
        cube([(box_x1 - box_x0) * 2 + 120, (box_y1 - box_y0) * 2 + 120, 400]);
}

module fan_cutouts_at_roof(use_slope) {
  for (f = fans) {
    fz = use_slope ? roof_z(f[0], f[1]) : canopy_h;
    f_bore = f[2]; f_pitch = f[3]; f_screw = f[4];
    translate([f[0], f[1], fz])
      rotate(use_slope ? [tilt_x_deg, tilt_y_deg, 0] : [0, 0, 0]) {
        cylinder(d = f_bore, h = 44, center = true);
        for (sx = [-1, 1], sy = [-1, 1])
          translate([sx * f_pitch / 2, sy * f_pitch / 2, 0])
            cylinder(d = f_screw, h = 44, center = true);
      }
  }
}

module wall_cutouts() {
  for (c = cutouts) {
    w = c[0]; pos = c[1]; cw = c[2]; ch = c[3]; elev = c[4];
    top_lim = (w == "front"
      ? min(roof_z(pos - cw / 2, box_y0), roof_z(pos + cw / 2, box_y0))
      : (w == "rear"
        ? min(roof_z(pos - cw / 2, box_y1), roof_z(pos + cw / 2, box_y1))
        : (w == "left"
          ? min(roof_z(box_x0, pos - cw / 2), roof_z(box_x0, pos + cw / 2))
          : min(roof_z(box_x1, pos - cw / 2), roof_z(box_x1, pos + cw / 2))))) - 3;
    eff_top = min(elev + ch, top_lim);
    if (eff_top > elev + 0.5) {
      cut_z0 = (elev == 0) ? -2 : elev;
      cut_h = (elev == 0) ? (eff_top + 2) : (eff_top - elev);
      if (w == "front")
        translate([pos - cw / 2, box_y0 - 2, cut_z0]) cube([cw, wall_t + 12, cut_h]);
      else if (w == "rear")
        translate([pos - cw / 2, box_y1 - wall_t - 10, cut_z0]) cube([cw, wall_t + 12, cut_h]);
      else if (w == "left")
        translate([box_x0 - 2, pos - cw / 2, cut_z0]) cube([wall_t + 12, cw, cut_h]);
      else
        translate([box_x1 - wall_t - 10, pos - cw / 2, cut_z0]) cube([wall_t + 12, cw, cut_h]);
    }
  }
}

module dovetail_spine_pads() {
  intersection() {
    difference() {
      roof_halfspace_below(mid_h + 0.5 * roof_n_len);
      roof_halfspace_below(mid_h - dovetail_rib_h * roof_n_len);
    }
    for (yc = dovetail_ys)
      translate([seam_x - 4, yc - (dovetail_head / 2 + 5), 1])
        cube([dovetail_depth + 10, dovetail_head + 10, mid_h + 220]);
    translate([box_x0 + 0.5, box_y0 + wall_t - 0.5, 1])
      cube([(box_x1 - box_x0) - 1.0, (box_y1 - box_y0) - wall_t * 2 + 1, mid_h + 220]);
  }
}

module front_seam_boss() {
  intersection() {
    translate([seam_x - 2, box_y0 + wall_t - 0.5, 0])
      cube([12, 8.5, mid_h + 220]);
    roof_halfspace_below(mid_h + 0.5 * roof_n_len);
  }
}

module rear_seam_boss() {
  intersection() {
    translate([seam_x - 2, box_y1 - wall_t - 8.0, 0])
      cube([12, 8.5, mid_h + 220]);
    roof_halfspace_below(mid_h + 0.5 * roof_n_len);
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
            translate([box_x0, box_y0, 0])
              cube([box_x1 - box_x0, box_y1 - box_y0, mid_h + 220]);
            roof_halfspace_below(mid_h + plate_t * roof_n_len);
          }
          // 4 Flush Retention Clip Flanges at Base (Z = 0..4)
          for (cy = [-45, 55]) {
            translate([box_x0 - 8, cy - 8, 0]) cube([8, 16, 4]);
            translate([box_x1, cy - 8, 0]) cube([8, 16, 4]);
          }
        }
        // Hollow inner plenum
        intersection() {
          translate([box_x0 + wall_t, box_y0 + wall_t, -2])
            cube([(box_x1 - box_x0) - wall_t * 2, (box_y1 - box_y0) - wall_t * 2, mid_h + 220]);
          roof_halfspace_below(mid_h);
        }
      }
      dovetail_spine_pads();
      if (rear_wall_key) rear_seam_boss();
      if (front_wall_key) front_seam_boss();
    }
    fan_cutouts_at_roof(true);
    wall_cutouts();
  }
}

module divider_plate() {
  intersection() {
    translate([box_x0 + wall_t - 0.5, divider_y - wall_t / 2, 0])
      cube([(box_x1 - box_x0) - wall_t * 2 + 1, wall_t, mid_h + 220]);
    roof_halfspace_below(mid_h + 0.5 * roof_n_len);
  }
}

module open_bridge_solid() {
  difference() {
    union() {
      translate([-bridge_half_w, bridge_y0, canopy_h])
        cube([bridge_half_w * 2, bridge_y1 - bridge_y0, plate_t]);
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
      translate([seam_x - 500, -500]) square([500, 1000]);
      for (yc = dovetail_ys)
        translate([seam_x, 0]) dovetail_2d(yc, dovetail_depth, dovetail_neck, dovetail_head);
      if (enclosure_mode == "sealed" && front_wall_key)
        translate([seam_x - 0.5, box_y0 + 1.4]) square([6.5, wall_t + 4.0]);
      if (enclosure_mode == "sealed" && rear_wall_key)
        translate([seam_x - 0.5, box_y1 - 1.4 - (wall_t + 4.0)]) square([6.5, wall_t + 4.0]);
    }
  }
}

module left_half() {
  intersection() {
    assembly_body();
    linear_extrude(height = 600, center = true)
      left_mask_2d(0);
  }
}

module right_half() {
  difference() {
    assembly_body();
    linear_extrude(height = 600, center = true)
      left_mask_2d(joint_tol);
  }
}

module orient_for_print() {
  if (print_orientation) {
    if (enclosure_mode == "sealed")
      rotate([180, 0, 0])
        rotate([-tilt_x_deg, 0, 0])
          rotate([0, -tilt_y_deg, 0])
            translate([-box_x_mid, -box_y_mid, -(mid_h + plate_t * roof_n_len)])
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


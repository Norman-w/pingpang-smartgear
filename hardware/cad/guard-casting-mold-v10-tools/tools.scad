// PETG auxiliary tools for guard casting mold v10.
// Units: mm.  FEATURE selects one printable tool.

FEATURE = "handle_wrench";
$fn = 96;

// Existing X/Y/Z clamp knob: grip40() envelope is about 40 mm across and 10 mm high.
HANDLE_MAX_D = 40;
HANDLE_CLEARANCE = 1.2;
SOCKET_ID = HANDLE_MAX_D + HANDLE_CLEARANCE;
SOCKET_DEPTH = 13;

module grip_outline(d=38, lobe_r=6, lobe_offset=14) {
    union() {
        circle(d=d);
        for (a=[0:60:300]) rotate(a) translate([lobe_offset,0]) circle(r=lobe_r);
    }
}

module wrench_socket() {
    difference() {
        // Thick outer shell and a rounded six-lobe external silhouette.
        linear_extrude(height=SOCKET_DEPTH)
            offset(delta=4.0) grip_outline();
        // Full open cavity: the printed knob enters from the bottom and is not trapped.
        translate([0,0,-0.2]) linear_extrude(height=SOCKET_DEPTH+0.4)
            offset(delta=HANDLE_CLEARANCE/2) grip_outline();
    }
}

module handle_outer_2d() {
    // Long force arm retained; the root remains broad for torque transfer.
    hull() {
        translate([18,0]) circle(d=23);
        translate([36,0]) circle(d=25);
        translate([75,0]) circle(d=22);
    }
}

module handle_void_2d() {
    // Through-slot leaves roughly 4 mm side walls and starts after the solid root.
    hull() {
        translate([40,0]) circle(d=14);
        translate([75,0]) circle(d=14);
    }
}

module wrench_handles() {
    // One long handle, hollow through Z in the middle section; no internal
    // roof or support is needed when printed flat.
    linear_extrude(height=SOCKET_DEPTH)
        difference() {
            handle_outer_2d();
            handle_void_2d();
        }
}

module handle_wrench() {
    // Closed ring socket: the knob is inserted axially and the ring carries
    // torque around the complete six-lobe profile.
    difference() {
        union() {
            wrench_socket();
            wrench_handles();
        }
        // The handle-to-ring blend may overlap the ring's outside envelope,
        // but it must never intrude into the knob cavity.
        translate([0,0,-.2]) linear_extrude(height=SOCKET_DEPTH+.4)
            offset(delta=HANDLE_CLEARANCE/2) grip_outline();
    }
}

// PU mixer: solid Ø10 drill shank, Ø6.5 lower rod, and a near-bottom
// three-blade pitched axial-flow propeller. The common blade tilt pumps
// material downward; the return flow rises around the cup wall.
MIXER_CHUCK_D = 10;
MIXER_CHUCK_H = 40;
MIXER_SHAFT_D = 6.5;
MIXER_TRANSITION_H = 7;
MIXER_TOTAL_H = 124;
MIXER_HEAD_Z = 5;
MIXER_HEAD_D = 34;

module paddle_wing(angle=0) {
    // Radial blade span 7..18 mm, 28 degree pitch, same handedness on all blades.
    rotate([0,0,angle])
        rotate([0,-28,0])
            translate([7,-3.5,MIXER_HEAD_Z])
                hull() {
                    translate([0,0,0]) cube([2,7,3.2]);
                    translate([11,0,0]) cube([2,7,3.2]);
                }
}

module pu_mixer() {
    union() {
        // Solid chucking section, not a sleeve: 10 mm is within the user's chuck limit.
        cylinder(d=MIXER_SHAFT_D,h=MIXER_TOTAL_H-MIXER_CHUCK_H-MIXER_TRANSITION_H);
        // 27 degree gradual transition, printable without support.
        translate([0,0,MIXER_TOTAL_H-MIXER_CHUCK_H-MIXER_TRANSITION_H])
            cylinder(d1=MIXER_SHAFT_D,d2=MIXER_CHUCK_D,h=MIXER_TRANSITION_H);
        translate([0,0,MIXER_TOTAL_H-MIXER_CHUCK_H]) cylinder(d=MIXER_CHUCK_D,h=MIXER_CHUCK_H);
        // Hub plus three pitched paddles. Max envelope remains below Ø35.
        translate([0,0,MIXER_HEAD_Z-2]) cylinder(d=12,h=7);
        paddle_wing(0);
        paddle_wing(120);
        paddle_wing(240);
        // Rounded nose leaves about 1.5 mm floor clearance for the paddle plane.
        translate([0,0,0]) sphere(d=8);
    }
}

if (FEATURE == "handle_wrench") handle_wrench();
else if (FEATURE == "pu_mixer") pu_mixer();
else echo("Set FEATURE to handle_wrench or pu_mixer");

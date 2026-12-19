// Generated from OR-MEC-001. Do not edit manually.
// PROVISIONAL FIT CHECK - NOT A TOOLING OR ENCLOSURE RELEASE.
$fn = 48;
outer = [55.0, 90.0, 25.0];
wall = 1.2;
radius = 2.0;

module rounded_box(size, r) {
  hull() for (xx=[r,size[0]-r], yy=[r,size[1]-r])
    translate([xx,yy,0]) cylinder(h=size[2], r=r);
}

module shell() {
  difference() {
    rounded_box([outer[0],outer[1],outer[2]-wall], radius);
    translate([wall,wall,wall])
      rounded_box([outer[0]-2*wall,outer[1]-2*wall,outer[2]], radius-wall);
    // Top headset/cable exit.
    translate([outer[0]/2, outer[1]+1, outer[2]/2])
      rotate([90,0,0]) cylinder(h=wall+2, d=9.0);
    // Right-side PTT opening.
    translate([outer[0]-wall-1, outer[1]-28.0-16.0/2, (outer[2]-9.0)/2])
      cube([wall+2,16.0,9.0]);
    // Guarded secondary control openings.
    for (offset=[-10.0/2,10.0/2])
      translate([outer[0]/2+offset, -1, outer[2]/2])
        rotate([-90,0,0]) cylinder(h=wall+2, d=5.0);
  }
}

// Loose cover proxy is displayed beside the body. Fasteners and gasket are
// intentionally absent until the sealing and service strategy is selected.
module rear_cover() {
  rounded_box([outer[0],outer[1],wall], radius);
}

module proxies() {
  color("green",0.65) translate([(outer[0]-52.0)/2,(outer[1]-86.0)/2,wall+0.8])
    cube([52.0,86.0,1.6]);
  color("silver",0.65) translate([(outer[0]-35.0)/2,(outer[1]-41.0)/2,wall+0.8+1.6+1.5])
    cube([35.0,41.0,9.2]);
}

color("orange",0.35) shell();
if ($preview) proxies();
color("gray",0.5) translate([outer[0]+10,0,0]) rear_cover();

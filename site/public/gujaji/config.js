// Palette definitions (pulled directly from site/public/css/styles.css).
export const PALETTES = {
  // Palette A — Warm Charcoal & Clay (default)
  ink_clay: {
    outline: "#181817",
    core: "#1a1816",
    strands: ["#544e47", "#6c655c", "#3f3a35", "#7e766b"],
    accentStrand: "#c85a32",
    shoe: "#c85a32",
    shoeBack: "#963d1d",
    shoeHi: "#df7f5b",
    eyeBg: "#fcfaf6",
    pupil: "#181817",
    loop: "#c85a32",
    faceFill: "#151412",
    shadow: "#181817",
    dust: "#847e73",
  },
  // Palette B — Warm Paper Sketch
  mono_sketch: {
    outline: "#181817",
    core: "#1e1c1a",
    strands: ["#f4efe5", "#e6dfd0", "#d6cdba", "#faf7f0"],
    accentStrand: "#c85a32",
    shoe: "#181817",
    shoeBack: "#0c0c0b",
    shoeHi: "#524c45",
    eyeBg: "#fcfaf6",
    pupil: "#181817",
    loop: "#c85a32",
    faceFill: "#181817",
    shadow: "#181817",
    dust: "#847e73",
  },
  // Palette C — Studio Sage & Clay
  sage_clay: {
    outline: "#181817",
    core: "#182920",
    strands: ["#355846", "#527a65", "#264032", "#6b8f7b"],
    accentStrand: "#c85a32",
    shoe: "#c85a32",
    shoeBack: "#963d1d",
    shoeHi: "#df7f5b",
    eyeBg: "#fcfaf6",
    pupil: "#181817",
    loop: "#c85a32",
    faceFill: "#121f18",
    shadow: "#181817",
    dust: "#847e73",
  },
};

export const GUJAJI_CONFIG = {
  palette: "ink_clay",
  heightPx: 36,
  designHeight: 54, // 1 local unit = heightPx / designHeight (2/3 px at 36 px)
  laneHeightPx: 76,
  groundY: 72,      // sits flush on top of the footer's 1px top border
  walkHalfStride: 9.0, // local units -> 12 px/step, 24 px per full 2*pi walk cycle
  sprintStrideMult: 1.25,
  grabReachLocal: 29.0,
  fps: 16,
  walkSpeed: 34,     // px/s cozy patrol (~2.8 steps/s)
  retrieveSpeed: 48, // px/s brisker trot back to a single dropped loop
  collectSpeed: 44,  // px/s cautious walk back gathering fallen loops
  fleeSpeed: 195,    // px/s startled bolt
  edgeMargin: 28,
  minDropWidth: 180,
  dropIntervalMin: 3.6,
  dropIntervalMax: 5.4,
  noticeDelay: 1.25,
  noticeHold: 0.95,
  scoopDur: 0.52,
  tuckDur: 0.85,
  startledDur: 0.55,
  hideDur: 2.8,
  peekDur: 1.45,
  maxLoops: 6,       // spam-click cap; oldest loop fades out if exceeded
  disabledPaths: [], // e.g. ["/policies"]
  // Hook for future seasonal variants ("monsoon", "festive", "winter", etc.).
  getSeason() {
    return "default";
  },
};

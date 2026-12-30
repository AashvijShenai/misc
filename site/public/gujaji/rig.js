import { GUJAJI_CONFIG } from "./config.js";

const SVG_NS = "http://www.w3.org/2000/svg";
const TAU = Math.PI * 2;
const RAD_TO_DEG = 180 / Math.PI;

export function clamp(v, lo = 0, hi = 1) {
  return Math.max(lo, Math.min(hi, v));
}

export function lerp(a, b, t) {
  return a + (b - a) * t;
}

export function easeOutCubic(t) {
  const x = clamp(t);
  return 1 - (1 - x) ** 3;
}

export function easeInOut(t) {
  const x = clamp(t);
  return x * x * (3 - 2 * x);
}

export function svgEl(tag, attrs = {}) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    el.setAttribute(k, String(v));
  }
  return el;
}

function fmt(n) {
  return Math.round(n * 100) / 100;
}

/**
 * Ground-locked two-phase walk/run cycle for one foot.
 * - u in [0.0, 0.5): swing phase — lifted in an arc moving forward (-S -> +S)
 *   with smooth sinusoidal heel-up push-off -> level apex -> toe-up landing.
 * - u in [0.5, 1.0): stance phase — flat sole moving strictly linearly backward
 *   (+S -> -S) so when phase is locked to distance (4 * S per 2*pi), the planted
 *   foot stays pinned to the exact hairline pixel with zero skating.
 */
export function evalFoot(phaseRad, amp, liftMax = 5.6, sprint = 0) {
  const u = ((phaseRad / TAU) % 1 + 1) % 1;
  const S = GUJAJI_CONFIG.walkHalfStride * (1 + sprint * (GUJAJI_CONFIG.sprintStrideMult - 1));
  if (u < 0.5) {
    const v = u * 2;
    const dx = lerp(-S, S, easeInOut(v)) * amp;
    const dyUp = Math.sin(v * Math.PI) * liftMax * (1 + sprint * 0.45) * Math.min(1, amp * 1.25);
    const ang = Math.sin(v * TAU) * 0.34 * amp;
    return { dx, dyUp, ang };
  }
  const v = (u - 0.5) * 2;
  const dx = lerp(S, -S, v) * amp;
  const ang = v > 0.85 ? ((v - 0.85) / 0.15) * 0.16 * amp : 0;
  return { dx, dyUp: 0, ang };
}

function outlinedCurve(parent, d, width, fillCol, outlineCol, outlinePad = 1.95) {
  const base = {
    fill: "none",
    "stroke-linecap": "round",
    "stroke-linejoin": "round",
  };
  if (d) base.d = d;
  const outer = svgEl("path", {
    ...base,
    stroke: outlineCol,
    "stroke-width": fmt(width + outlinePad),
  });
  const inner = svgEl("path", {
    ...base,
    stroke: fillCol,
    "stroke-width": fmt(width),
  });
  parent.append(outer, inner);
  return {
    outer,
    inner,
    setD(nextD) {
      outer.setAttribute("d", nextD);
      inner.setAttribute("d", nextD);
    },
    setVisible(on) {
      const val = on ? "" : "none";
      outer.setAttribute("display", val);
      inner.setAttribute("display", val);
    },
  };
}

function createShoe(pal, isBack) {
  const g = svgEl("g");
  // Anchored at bottom-center of sole (0, 0) so flat stance rests flush on hairline.
  g.append(
    svgEl("path", {
      d: "M -3.8,-0.9 C -5.4,-0.9 -5.2,-5.3 -2.0,-5.9 C 1.0,-6.5 5.0,-5.4 5.5,-2.5 C 5.8,-1.2 4.3,-0.9 2.0,-0.9 Z",
      fill: isBack ? pal.shoeBack : pal.shoe,
      stroke: pal.outline,
      "stroke-width": "1.9",
      "stroke-linejoin": "round",
    })
  );
  if (!isBack) {
    g.append(
      svgEl("circle", {
        cx: "1.2",
        cy: "-3.7",
        r: "1.05",
        fill: pal.shoeHi,
        opacity: "0.85",
      })
    );
  }
  return g;
}

const LOOP_SEG1 = "M -9.5,-0.5 C -5.0,-0.5 5.5,-2.5 5.2,-7.2 C 4.9,-11.6 -4.8,-11.6 -5.0,-6.8";
const LOOP_SEG2 = "M -5.0,-6.8 C -5.2,-2.4 4.8,-0.2 9.5,-0.6";

export function createLooseLoopEl(pal, withShadow = true) {
  const root = svgEl("g");
  let shadow = null;
  if (withShadow) {
    shadow = svgEl("ellipse", {
      cx: "0",
      cy: "1.0",
      rx: "9.5",
      ry: "2.5",
      fill: pal.shadow,
      opacity: "0.13",
    });
    root.append(shadow);
  }
  const body = svgEl("g");
  outlinedCurve(body, LOOP_SEG1, 2.0, pal.loop, pal.outline, 2.0);
  outlinedCurve(body, LOOP_SEG2, 2.0, pal.loop, pal.outline, 2.0);
  root.append(body);
  return { root, body, shadow };
}

/**
 * Registry for optional seasonal props mounted into `rig.slots` (`hat`, `scarf`, `heldItem`).
 * Add keys here (e.g. "monsoon", "festive", "winter") to dress Gujaji without changing the rig.
 */
export const SEASON_PROPS = {
  default() {},
};

const OUTER_STRAND_SPECS = [
  [-13, -15, -26, -12, -27, -26, -15, -29, 4.2, 2],
  [-15, -27, -24, -36, -11, -43, -2, -35, 4.0, 0],
  [-3, -36, 9, -45, 22, -37, 15, -27, 4.0, 1],
  [14, -29, 27, -26, 26, -13, 14, -12, 4.2, 2],
  [-14, -12, -22, -4, -9, -3, -2, -9, 4.1, 0],
  [13, -11, 21, -4, 8, -3, 1, -9, 4.1, 1],
];

const MID_STRAND_SPECS = [
  ["M -18,-21 C -13,-34 1,-39 13,-33", 3.7, 3],
  ["M 18,-20 C 12,-7 -6,-7 -15,-16", 3.8, 0],
  ["M -16,-26 C -20,-13 -8,-5 5,-9", 3.7, 1],
  ["M -19,-15 C -17,-29 -6,-38 8,-36", 3.5, 2],
  ["M -19,-18 C -23,-24 -16,-31 -11,-28", 2.9, "accent"],
  ["M 14,-12 C 20,-11 21,-17 17,-20", 2.7, "accent"],
  ["M -12,-13 C -3,-8 8,-9 15,-14", 3.6, 3],
];

export function createGujajiRig(pal, season = "default") {
  const st = pal.strands;
  const out = pal.outline;
  const ol = 1.95;

  const root = svgEl("g");
  const shadow = svgEl("ellipse", {
    cx: "0",
    cy: "0",
    rx: "18",
    ry: "3.6",
    fill: pal.shadow,
    opacity: "0.14",
  });
  root.append(shadow);

  const actor = svgEl("g");
  root.append(actor);

  const backShoe = createShoe(pal, true);
  actor.append(backShoe);

  const body = svgEl("g");
  actor.append(body);

  // Trailing loose clay loop peeking behind (ready to slip free)
  const tail = outlinedCurve(body, "", 2.3, pal.accentStrand, out, 1.8);

  // Airy curled filament cowlick loop on top (with delayed follow-through)
  const cowlick = outlinedCurve(body, "", 2.3, st[1], out, 1.75);

  // Tiny stray flicked strand upper-left back
  const flick = outlinedCurve(body, "", 2.4, st[3], out, 1.85);

  // Cozy dark core cavity holding the tangled yarn ball together
  body.append(
    svgEl("ellipse", {
      cx: "0",
      cy: "-22.8",
      rx: "18.1",
      ry: "13.4",
      fill: pal.core,
    })
  );

  // Outer scalloped puff loops (gentle breathing wiggle)
  const outerStrands = OUTER_STRAND_SPECS.map((spec) => ({
    spec,
    curve: outlinedCurve(body, "", spec[8], st[spec[9]], out, ol),
  }));

  // Mid-layer crisscrossing woven strands
  for (const [d, lw, colKey] of MID_STRAND_SPECS) {
    outlinedCurve(body, d, lw, colKey === "accent" ? pal.accentStrand : st[colKey], out, ol);
  }

  // Recessed face window
  const faceWindow = svgEl("ellipse", {
    cx: "2.6",
    cy: "-23.6",
    rx: "10.56",
    ry: "6.86",
    fill: pal.faceFill,
  });
  body.append(faceWindow);

  // Side framing curls outside face cavity
  outlinedCurve(body, "M -21,-21 C -20,-30 -12,-32 -10.8,-25.5", 3.3, st[1], out, ol * 0.9);
  outlinedCurve(body, "M 19,-22 C 21,-15 14,-11 12.2,-17.5", 3.3, st[3], out, ol * 0.9);

  // Brow and cheek tangled strands
  outlinedCurve(body, "M -13,-30 C -4,-36.5 7,-36.0 16,-29", 3.5, st[1], out, ol * 0.88);
  outlinedCurve(body, "M -11,-33 C -1,-31.5 8,-33.5 14,-30.5", 3.1, st[3], out, ol * 0.88);
  outlinedCurve(body, "M -12,-16.2 C -3,-13.4 7,-13.6 15,-17.5", 3.4, st[0], out, ol * 0.88);
  outlinedCurve(body, "M -9,-13.2 C 0,-15.4 9,-12.6 14,-15.0", 3.0, st[2], out, ol * 0.88);

  // Tiny peeking clay strand tip tucked into lower-back wrap
  outlinedCurve(body, "M -14.5,-11.8 C -11.5,-9.8 -7.8,-10.2 -6.2,-12.0", 2.3, pal.accentStrand, out, 1.6);

  // Eyes (drawn after framing curls so they never clip)
  const eyesGroup = svgEl("g");
  body.append(eyesGroup);

  function makeNormalEye(ox) {
    const g = svgEl("g", { transform: `translate(${ox},-0.1) scale(0.92,1.12)` });
    const white = svgEl("circle", { cx: "0", cy: "0", r: "3.15", fill: pal.eyeBg });
    const pupil = svgEl("circle", { cx: "0", cy: "0", r: "1.76", fill: pal.pupil });
    const glint = svgEl("circle", { cx: "-0.65", cy: "-0.85", r: "0.69", fill: pal.eyeBg });
    g.append(white, pupil, glint);
    return { g, white, pupil, glint };
  }
  const eyesNormal = svgEl("g");
  const eyeL = makeNormalEye(-3.9);
  const eyeR = makeNormalEye(4.0);
  eyesNormal.append(eyeL.g, eyeR.g);

  const eyesHappy = svgEl("g", {
    fill: "none",
    stroke: pal.eyeBg,
    "stroke-width": "2.2",
    "stroke-linecap": "round",
    display: "none",
  });
  eyesHappy.append(
    svgEl("path", { d: "M -6.4,0.8 A 2.7,2.7 0 0 1 -1.4,0.8" }),
    svgEl("path", { d: "M 1.5,0.8 A 2.7,2.7 0 0 1 6.5,0.8" })
  );

  const eyesBlink = svgEl("g", {
    stroke: pal.eyeBg,
    "stroke-width": "2.0",
    "stroke-linecap": "round",
    display: "none",
  });
  eyesBlink.append(
    svgEl("line", { x1: "-6.5", y1: "0.6", x2: "-1.3", y2: "0.6" }),
    svgEl("line", { x1: "1.4", y1: "0.6", x2: "6.6", y2: "0.6" })
  );

  const eyesStartled = svgEl("g", { display: "none" });
  const sPupilL = svgEl("circle", { cx: "-3.9", cy: "-0.4", r: "1.3", fill: pal.pupil });
  const sPupilR = svgEl("circle", { cx: "4.0", cy: "-0.4", r: "1.3", fill: pal.pupil });
  eyesStartled.append(
    svgEl("circle", { cx: "-3.9", cy: "-0.4", r: "3.65", fill: pal.eyeBg }),
    sPupilL,
    svgEl("circle", { cx: "4.0", cy: "-0.4", r: "3.65", fill: pal.eyeBg }),
    sPupilR
  );

  eyesGroup.append(eyesNormal, eyesHappy, eyesBlink, eyesStartled);

  // Swappable seasonal prop slots
  const slots = {
    scarf: svgEl("g"),
    hat: svgEl("g"),
    heldItem: svgEl("g"),
  };
  body.append(slots.scarf, slots.hat);

  // Articulated front filament tendril + held loop for scooping & tucking
  const tendril = outlinedCurve(body, "", 2.9, st[1], out, 1.9);
  tendril.setVisible(false);
  const heldLoop = createLooseLoopEl(pal, false);
  heldLoop.root.setAttribute("display", "none");
  body.append(heldLoop.root);

  body.append(slots.heldItem);

  // Crisp vector '?' mark (avoids cross-OS font metric drift)
  const huhMark = svgEl("g", {
    transform: "translate(-9,-61)",
    fill: "none",
    stroke: pal.accentStrand,
    "stroke-width": "2.4",
    "stroke-linecap": "round",
    "stroke-linejoin": "round",
    display: "none",
  });
  huhMark.append(
    svgEl("path", { d: "M -2.4,-2.2 C -2.4,-5.0 2.6,-5.0 2.6,-2.2 C 2.6,-0.2 0.1,0.2 0.1,2.4" }),
    svgEl("circle", { cx: "0.1", cy: "6.0", r: "1.2", fill: pal.accentStrand, stroke: "none" })
  );
  body.append(huhMark);

  // Startle shock ticks
  const shockTicks = svgEl("g", {
    stroke: pal.accentStrand,
    "stroke-width": "2.2",
    "stroke-linecap": "round",
    display: "none",
  });
  for (const [ang, r0, r1] of [
    [-2.35, 30, 38],
    [-1.57, 34, 42],
    [-0.78, 30, 38],
  ]) {
    shockTicks.append(
      svgEl("line", {
        x1: fmt(Math.cos(ang) * r0),
        y1: fmt(-24 + Math.sin(ang) * r0),
        x2: fmt(Math.cos(ang) * r1),
        y2: fmt(-24 + Math.sin(ang) * r1),
      })
    );
  }
  body.append(shockTicks);

  // Front (near) foot
  const frontShoe = createShoe(pal, false);
  actor.append(frontShoe);

  const applySeason = SEASON_PROPS[season] || SEASON_PROPS.default;
  applySeason(slots, pal);

  function update(state) {
    const {
      x,
      groundY,
      scale,
      facing = 1,
      phase = 0,
      walkAmp = 0,
      sprint = 0,
      hop = 0,
      squashX = 1,
      squashY = 1,
      tilt = 0,
      expr = "normal",
      lookX = 0.35,
      lookY = 0,
      tuftPerk = 0,
      tailOut = 0.8,
      reach = 0,
      holdLoop = 0,
      wiggle = 0,
      visible = true,
    } = state;

    if (!visible) {
      root.setAttribute("display", "none");
      return;
    }
    root.setAttribute("display", "");

    const shScale = Math.max(0.32, 1 - hop / 42);
    shadow.setAttribute(
      "transform",
      `translate(${fmt(x)},${fmt(groundY)}) scale(${fmt(scale * shScale)},${fmt(scale * shScale)})`
    );
    shadow.setAttribute("opacity", fmt(0.14 * shScale));

    actor.setAttribute(
      "transform",
      `translate(${fmt(x)},${fmt(groundY - hop * scale)}) scale(${fmt(scale * facing * squashX)},${fmt(scale * squashY)})`
    );

    let backFx, backFy, angL, frontFx, frontFy, angR;
    let bob, walkSqX, walkSqY, waddleRot, followBob;

    if (expr === "startled") {
      backFx = -7.5;
      backFy = 1.5;
      angL = 0.5;
      frontFx = 7.5;
      frontFy = 0.2;
      angR = -0.45;
      bob = 0;
      walkSqX = 1;
      walkSqY = 1;
      waddleRot = tilt;
      followBob = -1.2;
    } else {
      const a = clamp(walkAmp, 0, 1.15);
      const fL = evalFoot(phase, a, 5.6, sprint);
      const fR = evalFoot(phase + Math.PI, a, 5.6, sprint);
      const idleBlend = 1 - easeInOut(clamp(a));
      const hipL = lerp(-1.2, -4.8, idleBlend);
      const hipR = lerp(1.2, 4.8, idleBlend);
      backFx = hipL + fL.dx;
      frontFx = hipR + fR.dx;
      backFy = -fL.dyUp;
      frontFy = -fR.dyUp;
      angL = fL.ang;
      angR = fR.ang;

      // Contact (down + slight squash) -> passing (up + slight stretch)
      const bounceWave = 0.5 * (1 - Math.cos(2 * phase - 0.35));
      const aCap = Math.min(1, a);
      bob = bounceWave * (2.8 + sprint * 2.2) * aCap;
      const sq = (0.5 - bounceWave) * (0.055 + sprint * 0.03) * aCap;
      walkSqX = 1 + sq;
      walkSqY = 1 - sq;
      waddleRot = tilt + Math.sin(phase) * (0.055 + sprint * 0.03) * aCap;
      followBob = 0.5 * (1 - Math.cos(2 * phase - 1.25)) * aCap;
    }

    backShoe.setAttribute(
      "transform",
      `translate(${fmt(backFx)},${fmt(backFy)}) rotate(${fmt(angL * RAD_TO_DEG)})`
    );
    frontShoe.setAttribute(
      "transform",
      `translate(${fmt(frontFx)},${fmt(frontFy)}) rotate(${fmt(angR * RAD_TO_DEG)})`
    );

    const bodyLift = 3.8;
    body.setAttribute(
      "transform",
      `translate(0,${fmt(-bodyLift - 14 - bob)}) rotate(${fmt(waddleRot * RAD_TO_DEG)}) scale(${fmt(walkSqX)},${fmt(walkSqY)}) translate(0,14)`
    );

    if (tailOut > 0.05) {
      const tw = Math.sin(wiggle * 2.2) * 1.1 + (followBob - 0.5) * 3.0;
      const tx = -17 - tailOut * 11;
      const ty = -12 + tailOut * 4.5 + tw;
      tail.setVisible(true);
      tail.setD(
        `M -13,-15.5 C -20,-21 ${fmt(tx - 4)},${fmt(ty - 9.5)} ${fmt(tx - 2)},${fmt(ty - 3)} C ${fmt(tx)},${fmt(ty + 3.2)} -20.5,${fmt(ty + 3.5)} -16,-10`
      );
    } else {
      tail.setVisible(false);
    }

    const wig = Math.sin(wiggle * 1.9) * 1.3;
    const perk = tuftPerk + (followBob - 0.5) * 0.45;
    const cy = -48 - perk * 4.2;
    const cx = 1.5 + perk * 1.0 + wig;
    cowlick.setD(
      `M -5,-37 C -7.5,-45.5 ${fmt(cx - 2.5)},${fmt(cy - 3.5)} ${fmt(cx + 2.5)},${fmt(cy - 2.5)} C ${fmt(cx + 8)},${fmt(cy - 1.2)} ${fmt(cx + 7.2)},${fmt(cy + 6.8)} ${fmt(cx + 0.5)},${fmt(cy + 5.8)} C ${fmt(cx - 4)},${fmt(cy + 5)} ${fmt(cx - 2.5)},-39.5 4.5,-37.5`
    );

    flick.setD(
      `M -12,-33 C -19.5,${fmt(-39.5 - perk * 3)} ${fmt(-24 - perk * 2)},${fmt(-36 + wig * 0.4)} -22.5,${fmt(-31.5 + wig * 0.4)}`
    );

    const wa = Math.sin(wiggle * 1.5) * 0.8;
    const wb = Math.cos(wiggle * 1.7) * 0.8;
    for (let i = 0; i < outerStrands.length; i++) {
      const { spec, curve } = outerStrands[i];
      const dx = (i % 2 === 0 ? wa : wb) * 0.55;
      const dy = (i % 2 === 0 ? wb : -wa) * 0.55;
      curve.setD(
        `M ${spec[0]},${spec[1]} C ${fmt(spec[2] + dx)},${fmt(spec[3] + dy)} ${fmt(spec[4] + dx)},${fmt(spec[5] + dy)} ${spec[6]},${spec[7]}`
      );
    }

    const fx = expr === "huh" ? -0.4 : 2.6;
    const fy = -23.6;
    faceWindow.setAttribute("cx", fmt(fx));
    eyesGroup.setAttribute("transform", `translate(${fmt(fx)},${fmt(fy)})`);

    eyesNormal.setAttribute("display", expr === "normal" || expr === "huh" ? "" : "none");
    eyesHappy.setAttribute("display", expr === "happy" ? "" : "none");
    eyesBlink.setAttribute("display", expr === "blink" ? "" : "none");
    eyesStartled.setAttribute("display", expr === "startled" ? "" : "none");

    if (expr === "normal" || expr === "huh") {
      const r1 = expr === "huh" ? 2.65 : 3.15;
      const r2 = expr === "huh" ? 3.45 : 3.15;
      const px = lookX * 1.45;
      const py = lookY * 1.05;
      for (const [eye, er] of [
        [eyeL, r1],
        [eyeR, r2],
      ]) {
        eye.white.setAttribute("r", fmt(er));
        eye.pupil.setAttribute("cx", fmt(px));
        eye.pupil.setAttribute("cy", fmt(py));
        eye.pupil.setAttribute("r", fmt(er * 0.56));
        eye.glint.setAttribute("cx", fmt(px - 0.65));
        eye.glint.setAttribute("cy", fmt(py - 0.85));
        eye.glint.setAttribute("r", fmt(er * 0.22));
      }
    } else if (expr === "startled") {
      sPupilL.setAttribute("cx", fmt(-3.9 + lookX * 1.1));
      sPupilL.setAttribute("cy", fmt(-0.4 + lookY * 0.7));
      sPupilR.setAttribute("cx", fmt(4.0 + lookX * 1.1));
      sPupilR.setAttribute("cy", fmt(-0.4 + lookY * 0.7));
    }

    if (reach > 0.02 || holdLoop > 0.02) {
      const tR = easeInOut(reach);
      const tH = easeInOut(holdLoop);
      const grabX = GUJAJI_CONFIG.grabReachLocal;
      const grabY = -0.8;
      let tipX, tipY, ctrlX, ctrlY;
      if (holdLoop <= 0.02) {
        tipX = lerp(13, grabX, tR);
        tipY = lerp(-18, grabY, tR);
        ctrlX = lerp(17, 26, tR);
        ctrlY = lerp(-20, -17, tR);
      } else {
        tipX = lerp(grabX, 8, tH);
        tipY = lerp(grabY, -26, tH) - Math.sin(tH * Math.PI) * 16;
        ctrlX = lerp(26, 22, tH);
        ctrlY = lerp(-17, -38, tH);
      }
      tendril.setVisible(true);
      tendril.setD(
        `M 12,-19 C ${fmt(ctrlX)},${fmt(ctrlY)} ${fmt(tipX + 1)},${fmt(tipY - 4)} ${fmt(tipX)},${fmt(tipY)}`
      );
      if (holdLoop > 0.02 && holdLoop < 0.96) {
        const ls = lerp(1, 0.25, clamp((tH - 0.68) / 0.32));
        heldLoop.root.setAttribute("display", "");
        heldLoop.root.setAttribute(
          "transform",
          `translate(${fmt(tipX)},${fmt(tipY + 4)}) rotate(${fmt(tH * 1.8 * RAD_TO_DEG)}) scale(${fmt(ls)})`
        );
        heldLoop.root.setAttribute("opacity", fmt(clamp(1.18 - tH)));
      } else {
        heldLoop.root.setAttribute("display", "none");
      }
    } else {
      tendril.setVisible(false);
      heldLoop.root.setAttribute("display", "none");
    }

    huhMark.setAttribute("display", expr === "huh" ? "" : "none");
    shockTicks.setAttribute("display", expr === "startled" ? "" : "none");
  }

  return { root, slots, update };
}

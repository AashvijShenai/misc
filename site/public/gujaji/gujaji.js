import { GUJAJI_CONFIG, PALETTES } from "./config.js";
import {
  clamp,
  createGujajiRig,
  createLooseLoopEl,
  easeInOut,
  easeOutCubic,
  lerp,
  svgEl,
} from "./rig.js";

const RAD_TO_DEG = 180 / Math.PI;
const TAU = Math.PI * 2;
const STYLE_ID = "gujaji-styles";

function ensureStylesheet(onReady, onError) {
  if (typeof document === "undefined") {
    onReady();
    return;
  }
  const existing = document.getElementById(STYLE_ID);
  if (existing) {
    if (existing.dataset?.loaded === "1" || existing.sheet) {
      onReady();
    } else if (existing.dataset?.failed === "1") {
      onError();
    } else {
      existing.addEventListener("load", onReady, { once: true });
      existing.addEventListener("error", onError, { once: true });
    }
    return;
  }
  const link = document.createElement("link");
  link.id = STYLE_ID;
  link.rel = "stylesheet";
  link.href = "/gujaji/gujaji.css";
  link.addEventListener(
    "load",
    () => {
      link.dataset.loaded = "1";
      onReady();
    },
    { once: true }
  );
  link.addEventListener(
    "error",
    () => {
      link.dataset.failed = "1";
      onError();
    },
    { once: true }
  );
  (document.head || document.documentElement).append(link);
}

function prefersReducedMotion() {
  return (
    typeof window !== "undefined" &&
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );
}

function randRange(min, max, rng) {
  return min + (max - min) * rng();
}

export function mountGujaji(footer, options = {}) {
  try {
    if (!footer || footer.dataset?.gujajiMounted === "1") return null;
    if (typeof document === "undefined" || typeof document.createElementNS !== "function") return null;

    const cfg = { ...GUJAJI_CONFIG, ...options };
    const pathname = typeof window !== "undefined" ? window.location?.pathname || "/" : "/";
    if (Array.isArray(cfg.disabledPaths) && cfg.disabledPaths.includes(pathname)) return null;

    const pal = PALETTES[cfg.palette] || PALETTES.ink_clay;
    const season = typeof cfg.getSeason === "function" ? cfg.getSeason() : "default";
    const rng = typeof options.rng === "function" ? options.rng : Math.random;
    const canAnimate = !options.forceStatic && typeof requestAnimationFrame === "function";

    footer.dataset.gujajiMounted = "1";
    footer.classList.add("has-gujaji");

    const unitPx = cfg.heightPx / cfg.designHeight;
    const cyclePx = 4 * cfg.walkHalfStride * unitPx;
    const phasePerPx = TAU / cyclePx;
    const grabDist = cfg.grabReachLocal * unitPx;
    const groundY = cfg.groundY;
    const laneH = cfg.laneHeightPx;
    const frameIntervalMs = 1000 / cfg.fps;

    let width = Math.max(240, footer.clientWidth || (typeof window !== "undefined" ? window.innerWidth : 960) || 960);

    const lane = document.createElement("div");
    lane.className = "gujaji-lane";
    lane.hidden = true;

    const svg = svgEl("svg", {
      class: "gujaji-svg",
      viewBox: `0 0 ${Math.round(width)} ${laneH}`,
      width: String(Math.round(width)),
      height: String(laneH),
      "aria-hidden": "true",
    });

    const loopsLayer = svgEl("g");
    const dustLayer = svgEl("g");
    const rig = createGujajiRig(pal, season);
    const fxLayer = svgEl("g");
    const rippleEl = svgEl("circle", {
      fill: "none",
      stroke: pal.accentStrand,
      "stroke-width": "1.4",
      display: "none",
    });
    fxLayer.append(rippleEl);

    svg.append(loopsLayer, dustLayer, rig.root, fxLayer);

    const hitBtn = document.createElement("button");
    hitBtn.type = "button";
    hitBtn.className = "gujaji-hit";
    hitBtn.setAttribute("aria-label", "Gujaji");
    hitBtn.title = "Gujaji";

    lane.append(svg, hitBtn);
    footer.append(lane);

    // Runtime state
    const startStill = !canAnimate || prefersReducedMotion();
    let mode = startStill ? "still" : "patrol";
    let modeT = 0;
    let totalT = 0;
    let x = startStill
      ? clamp(width * 0.28, 72, Math.max(72, width - 72))
      : Math.min(cfg.edgeMargin + 40, width * 0.2);
    let facing = 1;
    let resumeDir = 1;
    let fleeDir = 1;
    let returnDir = -1;
    let phase = 0;
    let walkAmp = 0;
    let dropTimer = randRange(cfg.dropIntervalMin * 0.7, cfg.dropIntervalMax * 0.9, rng);
    let blinkTimer = randRange(2.4, 4.6, rng);
    let blinkLeft = 0;
    let pendingLoopId = null;
    let noticeElapsed = 0;
    let targetLoopId = null;
    let cleanupMode = false;
    let dustTimer = 0;
    let hideEdgeX = width + 34;
    let peekStartX = width + 24;
    let peekEndX = width - 7;
    let peekBlinked = false;
    let userWoke = false;
    let isVisible = true;
    let destroyed = false;
    let rafId = null;
    let lastNow = 0;
    let accumMs = 0;
    let nextLoopId = 1;

    const loops = [];
    const dust = [];
    let ripple = null;

    function addLoop({ lx, startX = lx, peakY = 0, dur = 0.42, startRot = 0, endRot = 0.06, scaleMult = 1 }) {
      const clampedX = clamp(lx, 20, Math.max(20, width - 20));
      const clampedStartX = clamp(startX, 20, Math.max(20, width - 20));
      const view = createLooseLoopEl(pal, true);
      loopsLayer.append(view.root);
      const item = {
        id: nextLoopId++,
        startX: clampedStartX,
        x: clampedX,
        curX: dur > 0 ? clampedStartX : clampedX,
        y: 0,
        peakY,
        dur,
        age: dur > 0 ? 0 : dur,
        startRot,
        endRot,
        rot: endRot,
        scaleMult,
        fading: false,
        fadeAge: 0,
        opacity: 1,
        view,
      };
      loops.push(item);

      // Spam-click cap: gently fade out the oldest active loop beyond maxLoops
      const active = loops.filter((l) => !l.fading);
      while (active.length > cfg.maxLoops) {
        const oldest = active.shift();
        oldest.fading = true;
        oldest.fadeAge = 0;
        if (oldest.id === pendingLoopId) pendingLoopId = null;
        if (oldest.id === targetLoopId) targetLoopId = null;
      }
      return item;
    }

    function removeLoopById(id) {
      const idx = loops.findIndex((l) => l.id === id);
      if (idx === -1) return null;
      const [removed] = loops.splice(idx, 1);
      removed.view.root.remove();
      if (removed.id === pendingLoopId) pendingLoopId = null;
      if (removed.id === targetLoopId) targetLoopId = null;
      return removed;
    }

    function getLoop(id) {
      return loops.find((l) => l.id === id && !l.fading) || null;
    }

    function pickNearestLoop() {
      let best = null;
      let bestDist = Infinity;
      for (const l of loops) {
        if (l.fading) continue;
        const d = Math.abs(l.x - x);
        if (d < bestDist) {
          bestDist = d;
          best = l;
        }
      }
      return best;
    }

    function spawnDust(px) {
      const el = svgEl("circle", {
        cx: String(Math.round(px)),
        cy: String(groundY - 4),
        r: "2.2",
        fill: pal.dust,
        opacity: "0.48",
      });
      dustLayer.append(el);
      dust.push({ x: px, age: 0, dur: 0.5, el });
    }

    function enterMode(next) {
      mode = next;
      modeT = 0;
      if (next === "patrol") {
        targetLoopId = null;
      } else if (next === "flee") {
        facing = fleeDir;
        dustTimer = 0.04;
        hideEdgeX = fleeDir === 1 ? width + 36 : -36;
      } else if (next === "peek") {
        facing = returnDir;
        peekStartX = fleeDir === 1 ? width + 24 : -24;
        peekEndX = fleeDir === 1 ? width - 7 : 7;
        x = peekStartX;
        peekBlinked = false;
      } else if (next === "collect") {
        const nextLoop = pickNearestLoop();
        if (nextLoop) {
          targetLoopId = nextLoop.id;
        } else {
          cleanupMode = false;
          facing = returnDir;
          dropTimer = randRange(cfg.dropIntervalMin, cfg.dropIntervalMax, rng);
          mode = "patrol";
        }
      }
    }

    function triggerStartle() {
      if (destroyed) return;
      if (mode === "startled" || mode === "flee" || mode === "hide") return;
      if (mode === "still" && !canAnimate) return;

      if (mode === "still") {
        userWoke = true;
      }

      // If startled while actively holding a loop in tuck, drop it back first
      if (mode === "tuck" && modeT < cfg.tuckDur * 0.72) {
        addLoop({
          lx: x + facing * 12,
          startX: x + facing * 8,
          peakY: 12,
          dur: 0.4,
          startRot: -0.6,
          endRot: 0.05,
        });
      }

      pendingLoopId = null;
      targetLoopId = null;
      cleanupMode = false;
      ripple = { x: clamp(x + facing * 4, 16, width - 16), y: groundY - 14, age: 0, dur: 0.45 };

      // Pop 2 loose filament loops arcing left and right onto the hairline
      addLoop({
        lx: x - 26 - rng() * 14,
        startX: x - 6,
        peakY: 14,
        dur: 0.46,
        startRot: -0.85,
        endRot: 0.08,
        scaleMult: 0.95,
      });
      addLoop({
        lx: x + 24 + rng() * 14,
        startX: x + 4,
        peakY: 11,
        dur: 0.46,
        startRot: 0.8,
        endRot: -0.1,
        scaleMult: 0.88,
      });

      // Run toward whichever edge gives more runway (so Gujaji doesn't vanish in 1 frame)
      fleeDir = width - x >= x ? 1 : -1;
      returnDir = -fleeDir;
      enterMode("startled");
      render();
      syncLoop();
    }

    function updateLoopsAndFx(dt) {
      for (let i = loops.length - 1; i >= 0; i--) {
        const l = loops[i];
        if (l.age < l.dur) {
          l.age = Math.min(l.dur, l.age + dt);
          const u = l.age / l.dur;
          l.curX = lerp(l.startX, l.x, easeOutCubic(u));
          l.y = -Math.abs(Math.sin(u * Math.PI * 1.4)) * l.peakY * (1 - u * 0.75);
          l.rot = Math.sin(u * Math.PI) * l.startRot + l.endRot * u;
        } else {
          l.curX = l.x;
          l.y = 0;
          l.rot = l.endRot;
        }
        if (l.fading) {
          l.fadeAge += dt;
          l.opacity = clamp(1 - l.fadeAge / 0.42);
          if (l.opacity <= 0) {
            l.view.root.remove();
            loops.splice(i, 1);
            continue;
          }
        }
      }

      for (let i = dust.length - 1; i >= 0; i--) {
        const d = dust[i];
        d.age += dt;
        if (d.age >= d.dur) {
          d.el.remove();
          dust.splice(i, 1);
        }
      }

      if (ripple) {
        ripple.age += dt;
        if (ripple.age >= ripple.dur) ripple = null;
      }
    }

    function step(dt) {
      const clampedDt = clamp(dt, 0, 0.1);
      totalT += clampedDt;
      modeT += clampedDt;

      updateLoopsAndFx(clampedDt);

      // Periodic natural blinks during calm states
      if (mode === "patrol" || mode === "retrieve" || mode === "collect") {
        if (blinkLeft > 0) {
          blinkLeft = Math.max(0, blinkLeft - clampedDt);
        } else {
          blinkTimer -= clampedDt;
          if (blinkTimer <= 0) {
            blinkLeft = 0.16;
            blinkTimer = randRange(2.8, 5.2, rng);
          }
        }
      } else {
        blinkLeft = 0;
      }

      if (mode === "still") {
        walkAmp = 0;
        return;
      }

      if (mode === "patrol") {
        walkAmp = clamp(walkAmp + clampedDt / 0.18);
        const dx = facing * cfg.walkSpeed * clampedDt;
        x += dx;
        phase += Math.abs(dx) * phasePerPx;

        const minX = Math.min(cfg.edgeMargin, width * 0.4);
        const maxX = Math.max(width - cfg.edgeMargin, width * 0.6);
        if (facing === 1 && x >= maxX) {
          x = maxX;
          facing = -1;
        } else if (facing === -1 && x <= minX) {
          x = minX;
          facing = 1;
        }

        if (pendingLoopId !== null) {
          noticeElapsed += clampedDt;
          const pending = getLoop(pendingLoopId);
          if (!pending) {
            pendingLoopId = null;
            noticeElapsed = 0;
          } else if (noticeElapsed >= cfg.noticeDelay) {
            targetLoopId = pendingLoopId;
            pendingLoopId = null;
            noticeElapsed = 0;
            resumeDir = facing;
            enterMode("notice");
          }
        } else {
          dropTimer -= clampedDt;
          const activeCount = loops.filter((l) => !l.fading).length;
          const roomAhead = facing === 1 ? width - x : x;
          const roomBehind = facing === 1 ? x : width - x;
          if (
            dropTimer <= 0 &&
            width >= cfg.minDropWidth &&
            roomAhead >= 56 &&
            roomBehind >= 36 &&
            activeCount < cfg.maxLoops
          ) {
            const dropped = addLoop({
              lx: x - facing * 18,
              startX: x - facing * 10,
              peakY: 8,
              dur: 0.42,
              startRot: -0.65 * facing,
              endRot: 0.06 * facing,
            });
            pendingLoopId = dropped.id;
            noticeElapsed = 0;
            dropTimer = randRange(cfg.dropIntervalMin, cfg.dropIntervalMax, rng);
          }
        }
      } else if (mode === "notice") {
        walkAmp = clamp(walkAmp - clampedDt / 0.16);
        if (!getLoop(targetLoopId)) {
          enterMode("patrol");
          return;
        }
        if (modeT >= cfg.noticeHold) {
          enterMode("retrieve");
        }
      } else if (mode === "retrieve" || mode === "collect") {
        let target = getLoop(targetLoopId);
        if (!target) {
          if (mode === "collect") {
            enterMode("collect");
          } else {
            enterMode("patrol");
          }
          return;
        }
        // In cleanup mode, always grab whichever fallen loop is closest along the way
        if (mode === "collect") {
          const nearest = pickNearestLoop();
          if (nearest) {
            target = nearest;
            targetLoopId = nearest.id;
          }
        }
        const dirToLoop = target.x >= x ? 1 : -1;
        facing = dirToLoop;
        const stopX = clamp(target.x - dirToLoop * grabDist, 16, Math.max(16, width - 16));
        const dist = stopX - x;
        const speed = mode === "collect" ? cfg.collectSpeed : cfg.retrieveSpeed;
        if (Math.abs(dist) <= 1.2) {
          x = stopX;
          walkAmp = 0;
          enterMode("scoop");
        } else {
          const moveDir = dist > 0 ? 1 : -1;
          facing = moveDir;
          const stepDist = Math.min(Math.abs(dist), speed * clampedDt);
          x += moveDir * stepDist;
          phase += stepDist * phasePerPx;
          const rampDown = clamp(Math.abs(dist) / 7);
          walkAmp = Math.min(clamp(walkAmp + clampedDt / 0.14), rampDown);
        }
      } else if (mode === "scoop") {
        walkAmp = 0;
        const target = getLoop(targetLoopId);
        if (!target && modeT < cfg.scoopDur * 0.85) {
          enterMode(cleanupMode ? "collect" : "patrol");
          return;
        }
        if (target) {
          facing = target.x >= x ? 1 : -1;
        }
        if (modeT >= cfg.scoopDur * 0.9) {
          removeLoopById(targetLoopId);
          enterMode("tuck");
        }
      } else if (mode === "tuck") {
        walkAmp = 0;
        if (modeT >= cfg.tuckDur) {
          if (cleanupMode && pickNearestLoop()) {
            enterMode("collect");
          } else if (cleanupMode) {
            cleanupMode = false;
            facing = returnDir;
            dropTimer = randRange(cfg.dropIntervalMin, cfg.dropIntervalMax, rng);
            enterMode("patrol");
          } else {
            facing = resumeDir;
            dropTimer = randRange(cfg.dropIntervalMin, cfg.dropIntervalMax, rng);
            enterMode("patrol");
          }
        }
      } else if (mode === "startled") {
        walkAmp = 0;
        if (modeT >= cfg.startledDur) {
          enterMode("flee");
        }
      } else if (mode === "flee") {
        facing = fleeDir;
        const accel = lerp(0.72, 1.08, clamp(modeT / 0.45));
        const dx = fleeDir * cfg.fleeSpeed * accel * clampedDt;
        x += dx;
        phase += Math.abs(dx) * (phasePerPx / cfg.sprintStrideMult);
        walkAmp = 1.02;
        dustTimer -= clampedDt;
        if (dustTimer <= 0) {
          dustTimer = 0.17;
          spawnDust(x - fleeDir * 14);
        }
        hideEdgeX = fleeDir === 1 ? width + 36 : -36;
        if ((fleeDir === 1 && x >= hideEdgeX) || (fleeDir === -1 && x <= hideEdgeX)) {
          enterMode("hide");
        }
      } else if (mode === "hide") {
        walkAmp = 0;
        if (modeT >= cfg.hideDur) {
          enterMode("peek");
        }
      } else if (mode === "peek") {
        walkAmp = 0;
        facing = returnDir;
        peekStartX = fleeDir === 1 ? width + 24 : -24;
        peekEndX = fleeDir === 1 ? width - 7 : 7;
        const slideU = clamp(modeT / 0.55);
        x = lerp(peekStartX, peekEndX, easeOutCubic(slideU));
        if (!peekBlinked && modeT >= 0.92) {
          peekBlinked = true;
        }
        if (modeT >= cfg.peekDur) {
          if (pickNearestLoop()) {
            cleanupMode = true;
            enterMode("collect");
          } else {
            facing = returnDir;
            dropTimer = randRange(cfg.dropIntervalMin, cfg.dropIntervalMax, rng);
            enterMode("patrol");
          }
        }
      }
    }

    function render() {
      // Update dropped loops
      for (const l of loops) {
        const s = unitPx * l.scaleMult;
        l.view.root.setAttribute(
          "transform",
          `translate(${l.curX.toFixed(2)},${(groundY + l.y).toFixed(2)})`
        );
        l.view.body.setAttribute(
          "transform",
          `rotate(${(l.rot * RAD_TO_DEG).toFixed(1)}) scale(${s.toFixed(3)})`
        );
        l.view.root.setAttribute("opacity", l.opacity.toFixed(2));
        if (l.view.shadow) {
          l.view.shadow.setAttribute("display", Math.abs(l.y) < 0.8 ? "" : "none");
          l.view.shadow.setAttribute("transform", `scale(${s.toFixed(3)})`);
        }
      }

      // Update dust puffs
      for (const d of dust) {
        const u = clamp(d.age / d.dur);
        const dir = fleeDir || 1;
        d.el.setAttribute("cx", (d.x - dir * u * 12).toFixed(1));
        d.el.setAttribute("cy", (groundY - 4 - u * 8).toFixed(1));
        d.el.setAttribute("r", lerp(2.2, 4.8, u).toFixed(2));
        d.el.setAttribute("opacity", ((1 - u) * 0.48).toFixed(2));
      }

      // Update click ripple
      if (ripple) {
        const u = clamp(ripple.age / ripple.dur);
        rippleEl.setAttribute("display", "");
        rippleEl.setAttribute("cx", ripple.x.toFixed(1));
        rippleEl.setAttribute("cy", ripple.y.toFixed(1));
        rippleEl.setAttribute("r", lerp(3, 20, easeOutCubic(u)).toFixed(1));
        rippleEl.setAttribute("opacity", ((1 - u) * 0.65).toFixed(2));
      } else {
        rippleEl.setAttribute("display", "none");
      }

      // Derive pose parameters from active mode
      let expr = blinkLeft > 0 ? "blink" : "normal";
      let lookX = 0.4;
      let lookY = 0;
      let tilt = 0;
      let hop = 0;
      let squashX = 1;
      let squashY = 1;
      let tuftPerk = 0;
      let tailOut = pendingLoopId !== null || cleanupMode ? 0 : 0.72;
      let reach = 0;
      let holdLoop = 0;
      let sprint = 0;
      const visible = mode !== "hide";

      if (mode === "still") {
        expr = "normal";
        lookX = 0.35;
        tailOut = 0.6;
      } else if (mode === "patrol") {
        tilt = 0.045 * walkAmp;
        if (pendingLoopId === null) {
          tailOut = lerp(0.55, 1.15, clamp((1.2 - dropTimer) / 1.2));
        }
      } else if (mode === "notice") {
        const target = getLoop(targetLoopId);
        const behind = !target || (target.x - x) * facing <= 0;
        if (modeT < 0.22) {
          lookX = 0.35;
        } else {
          const u = clamp((modeT - 0.22) / 0.22);
          expr = "huh";
          tilt = lerp(0, behind ? -0.09 : 0.07, u);
          lookX = behind ? -0.8 : 0.8;
          tuftPerk = lerp(0, 0.85, u);
          squashX = 1 + Math.sin(u * Math.PI) * 0.055;
          squashY = 1 - Math.sin(u * Math.PI) * 0.045;
        }
        tailOut = 0;
      } else if (mode === "retrieve" || mode === "collect") {
        tilt = 0.065 * walkAmp;
        lookX = 0.55;
        lookY = 0.18;
        tailOut = 0;
      } else if (mode === "scoop") {
        const u = clamp(modeT / cfg.scoopDur);
        reach = u;
        tilt = lerp(0.02, 0.13, easeInOut(u));
        lookX = 0.65;
        lookY = 0.45;
        tailOut = 0;
      } else if (mode === "tuck") {
        const u = clamp(modeT / cfg.tuckDur);
        holdLoop = u;
        tilt = lerp(0.13, -0.02, easeOutCubic(u));
        expr = u > 0.3 ? "happy" : "normal";
        lookY = -0.35;
        if (u > 0.55) {
          const sq = Math.sin(clamp((u - 0.55) / 0.35) * Math.PI);
          squashX = 1 + sq * 0.1;
          squashY = 1 - sq * 0.08;
        }
        tailOut = clamp((u - 0.58) / 0.3) * 1.0;
      } else if (mode === "startled") {
        const u = clamp(modeT / cfg.startledDur);
        hop = Math.sin(u * Math.PI) * 16;
        expr = "startled";
        lookX = 0.15;
        tuftPerk = 1;
        tailOut = 0;
        if (u < 0.2) {
          squashX = 0.91;
          squashY = 1.11;
        } else if (u > 0.85) {
          squashX = 1.11;
          squashY = 0.89;
        }
      } else if (mode === "flee") {
        sprint = 1;
        tilt = 0.2;
        expr = modeT < 0.42 ? "startled" : "normal";
        lookX = modeT < 0.5 ? -0.35 : 0.75;
        tuftPerk = 0.7;
        tailOut = 0;
      } else if (mode === "peek") {
        tilt = 0.16;
        lookX = 0.75;
        tuftPerk = 0.4;
        tailOut = 0;
        if (modeT >= 0.92 && modeT <= 1.08) {
          expr = "blink";
        }
      }

      rig.update({
        x,
        groundY,
        scale: unitPx,
        facing,
        phase,
        walkAmp,
        sprint,
        hop,
        squashX,
        squashY,
        tilt,
        expr,
        lookX,
        lookY,
        tuftPerk,
        tailOut,
        reach,
        holdLoop,
        wiggle: totalT * 2.4,
        visible,
      });

      const clickable =
        visible &&
        mode !== "flee" &&
        mode !== "startled" &&
        !(mode === "still" && !canAnimate) &&
        x >= -14 &&
        x <= width + 14;
      if (clickable) {
        hitBtn.style.visibility = "visible";
        hitBtn.style.pointerEvents = "auto";
        hitBtn.style.transform = `translate3d(${(x - 22).toFixed(1)}px,${(-hop * unitPx).toFixed(1)}px,0)`;
      } else {
        hitBtn.style.visibility = "hidden";
        hitBtn.style.pointerEvents = "none";
      }
    }

    function shouldRun() {
      if (destroyed || !canAnimate) return false;
      if (mode === "still") return false;
      if (!isVisible) return false;
      if (typeof document !== "undefined" && document.hidden) return false;
      return true;
    }

    function stopLoop() {
      if (rafId !== null && typeof cancelAnimationFrame === "function") {
        cancelAnimationFrame(rafId);
      }
      rafId = null;
      lastNow = 0;
      accumMs = 0;
    }

    function tick(now) {
      if (!shouldRun()) {
        stopLoop();
        return;
      }
      if (lastNow === 0) {
        lastNow = now;
      } else {
        accumMs += Math.min(now - lastNow, 120);
        lastNow = now;
        if (accumMs >= frameIntervalMs) {
          const steps = Math.min(3, Math.floor(accumMs / frameIntervalMs));
          accumMs -= steps * frameIntervalMs;
          for (let i = 0; i < steps; i++) {
            step(frameIntervalMs / 1000);
          }
          render();
        }
      }
      rafId = requestAnimationFrame(tick);
    }

    function syncLoop() {
      if (shouldRun()) {
        if (rafId === null) {
          lastNow = 0;
          accumMs = 0;
          rafId = requestAnimationFrame(tick);
        }
      } else {
        stopLoop();
      }
    }

    function handleResize() {
      const nextW = Math.max(
        200,
        footer.clientWidth || (typeof window !== "undefined" ? window.innerWidth : width) || width
      );
      if (Math.abs(nextW - width) < 1) return;
      width = nextW;
      svg.setAttribute("viewBox", `0 0 ${Math.round(width)} ${laneH}`);
      svg.setAttribute("width", String(Math.round(width)));
      if (mode !== "flee" && mode !== "hide" && mode !== "peek") {
        x = clamp(x, 18, Math.max(18, width - 18));
      }
      for (const l of loops) {
        l.x = clamp(l.x, 20, Math.max(20, width - 20));
        l.curX = clamp(l.curX, 20, Math.max(20, width - 20));
      }
      render();
    }

    const onVisibility = () => syncLoop();
    const onClick = (ev) => {
      ev?.preventDefault?.();
      triggerStartle();
    };
    hitBtn.addEventListener("click", onClick);
    document.addEventListener("visibilitychange", onVisibility);

    let io = null;
    if (typeof IntersectionObserver === "function") {
      io = new IntersectionObserver(
        (entries) => {
          isVisible = entries.some((e) => e.isIntersecting);
          syncLoop();
        },
        { rootMargin: "120px 0px" }
      );
      io.observe(footer);
    }

    let ro = null;
    const onWinResize = () => handleResize();
    if (typeof ResizeObserver === "function") {
      ro = new ResizeObserver(handleResize);
      ro.observe(footer);
    } else if (typeof window !== "undefined" && typeof window.addEventListener === "function") {
      window.addEventListener("resize", onWinResize);
    }

    // Seed 1 resting dropped loop in still mode so the reduced-motion pose tells the story
    if (startStill) {
      addLoop({ lx: x - 26, dur: 0, endRot: -0.08 });
    }

    // Keep lane hidden until gujaji.css finishes loading (prevents CLS on slow networks)
    ensureStylesheet(
      () => {
        if (!destroyed) lane.hidden = false;
      },
      () => destroy()
    );

    render();
    syncLoop();

    function destroy() {
      if (destroyed) return;
      destroyed = true;
      stopLoop();
      hitBtn.removeEventListener("click", onClick);
      document.removeEventListener("visibilitychange", onVisibility);
      if (io) io.disconnect();
      if (ro) ro.disconnect();
      if (typeof window !== "undefined" && typeof window.removeEventListener === "function") {
        window.removeEventListener("resize", onWinResize);
      }
      lane.remove();
      footer.classList.remove("has-gujaji");
      delete footer.dataset.gujajiMounted;
    }

    return {
      destroy,
      wake: triggerStartle,
      getState() {
        return {
          mode,
          x,
          facing,
          fleeDir,
          returnDir,
          cleanupMode,
          userWoke,
          phase,
          walkAmp,
          activeLoops: loops.filter((l) => !l.fading).length,
          totalLoops: loops.length,
          running: rafId !== null,
        };
      },
    };
  } catch {
    return null;
  }
}

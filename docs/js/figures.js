// The figures of the documentation: each one shows how a measure comes about on the numbers of
// its example. The data come from the example while the site is built (docs/show.py); the
// figures draw at the width of the page and follow the pointer, a finger or the keyboard.
//
// <figure class="fig" data-kind="errors"><script type="application/json">{...}</script></figure>
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const C = name => `var(--fig-${name})`;

  function make(doc, name, attrs, parent, text) {
    const e = doc(name);
    for (const k in attrs) if (attrs[k] != null) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  const el = (...a) => make(n => document.createElementNS(NS, n), ...a);
  const tag = (...a) => make(n => document.createElement(n), ...a);

  // the marks the figures are made of; colours are names of the --fig- variables
  const label = (p, x, y, text, fill = "hi", cls = null, anchor = null) => el("text", { x, y, fill: C(fill), class: cls, "text-anchor": anchor }, p, text);
  const bold = (p, x, y, text) => el("text", { x, y, fill: C("hi"), "font-weight": 600 }, p, text);
  const line = (p, x1, y1, x2, y2, stroke = "lo", width = 1, more = {}) => el("line", { x1, y1, x2, y2, stroke: C(stroke), "stroke-width": width, ...more }, p);
  const dot = (p, cx, cy, r, fill, stroke = null) => el("circle", { cx, cy, r, fill: C(fill), stroke: stroke && C(stroke), "stroke-width": 1.5 }, p);
  const box = (p, x, y, width, height, fill, more = {}) => el("rect", { x, y, width, height, fill: C(fill), ...more }, p);
  const ticks = (p, X, values, y0, y1, text) => values.forEach(t => {
    line(p, X(t), y0, X(t), y1, "lo", 0.6);
    label(p, X(t), y0 - 8, text(t), "mid", "fig-small", "middle");
  });

  // a number with d decimals, a real minus sign, and NaN for a missing value
  const f = (v, d = 2) => (v == null ? "NaN" : v.toFixed(d).replace("-", "−"));
  const linear = (d0, d1, r0, r1) => v => r0 + ((v - d0) / (d1 - d0)) * (r1 - r0);
  const sum = a => a.reduce((s, v) => s + v, 0);
  const at = (svg, e) => new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.getScreenCTM().inverse());

  // an svg and a caption: draw(svg, width, hover) returns [height, caption]; pick(point) says
  // what the pointer is on, and a change of it draws again
  function panel(figure, aria, draw, pick = null) {
    const svg = el("svg", { role: "img", "aria-label": aria }, figure);
    const caption = tag("figcaption", { "aria-live": "polite" }, figure);
    let width = 0, hover = null;
    const redraw = () => {
      if (!width) return;
      svg.replaceChildren();
      const [height, text] = draw(svg, width, hover);
      svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
      caption.innerHTML = text;
    };
    // in the next frame, so that a new height does not trigger the observer again
    new ResizeObserver(() => requestAnimationFrame(() => {
      const w = Math.round(figure.getBoundingClientRect().width);
      if (w && w !== width) { width = w; redraw(); }
    })).observe(figure);
    if (pick) {
      const set = h => { if (JSON.stringify(h) !== JSON.stringify(hover)) { hover = h; redraw(); } };
      svg.addEventListener("pointermove", e => set(pick(at(svg, e))));
      svg.addEventListener("pointerleave", () => set(null));
    }
    return { svg, redraw };
  }

  // calls step() every frame while it returns true; with reduced motion, until it is done
  function animation(step) {
    let frame = 0;
    const run = () => {
      let more = step();
      while (more && still.matches) more = step();
      frame = more ? requestAnimationFrame(run) : 0;
    };
    return () => { if (!frame) frame = requestAnimationFrame(run); };
  }

  // a row of buttons, one pressed; onpick(value) when another is pressed
  function buttons(figure, name, options, value, onpick) {
    const row = tag("div", { class: "fig-controls", role: "group", "aria-label": name }, figure);
    tag("span", {}, row, name);
    const all = options.map(([v, text]) => {
      const b = tag("button", { type: "button", class: "fig-button", "aria-pressed": String(v === value) }, row, text);
      b.addEventListener("click", () => { all.forEach(o => o.setAttribute("aria-pressed", String(o === b))); onpick(v); });
      return b;
    });
  }

  // Continuous errors: per question the reference, the answer and the error between them; the
  // band of the tolerance shows which answers are within it.
  function errors(figure, d) {
    const top = 28, rowH = 38, n = d.places.length;
    let x = d.thresholds[Math.min(1, d.thresholds.length - 1)];
    buttons(figure, "tolerance", d.thresholds.map(t => [t, `± ${t} m`]), x, v => { x = v; redraw(); });
    const { redraw } = panel(figure, "Per question the reference depth, the agent's answer and the error between them", (svg, W, hover) => {
      const max = Math.ceil(Math.max(...d.reference, ...d.answer.filter(v => v != null)) + 0.5);
      const X = linear(0, max, Math.min(130, W * 0.3), W - 64), H = top + n * rowH;
      ticks(svg, X, [...Array(max + 1).keys()], top - 4, H, t => `${t} m`);
      label(svg, W, top - 12, "error", "mid", "fig-small", "end");
      const errs = [];
      d.places.forEach((place, i) => {
        const y = top + i * rowH + rowH / 2, ref = d.reference[i], a = d.answer[i], lo = Math.max(0, ref - x);
        const g = el("g", { opacity: hover == null || hover === i ? 1 : 0.3 }, svg);
        label(g, 0, y + 4, place);
        box(g, X(lo), y - 10, X(ref + x) - X(lo), 20, "water", { rx: 2, opacity: 0.4 });
        line(g, X(ref), y - 12, X(ref), y + 12, "hi", 1.6);
        if (a == null) {
          label(g, X(ref + x) + 8, y + 4, "no answer", "mid", "fig-small");
          return label(g, W, y + 4, "left out", "mid", "fig-small", "end");
        }
        const e = Math.abs(a - ref);
        errs.push([i, e]);
        line(g, X(ref), y, X(a), y, "answer", 2);
        dot(g, X(a), y, 5, e <= x + 1e-9 ? "answer" : "plate", "answer");
        label(g, W, y + 4, f(e), "hi", null, "end");
      });
      const term = ([i, e], s) => (i === hover ? `<b>${s(e)}</b>` : s(e)), k = errs.length;
      return [H + 4,
        `<b>MAE</b> = (${errs.map(r => term(r, f)).join(" + ")}) / ${k} = <b>${f(d.mae, 3)}</b> m. ` +
        `<b>RMSE</b> = √((${errs.map(r => term(r, e => `${f(e)}²`)).join(" + ")}) / ${k}) = <b>${f(d.rmse, 3)}</b> m. ` +
        `<b>Within ± ${x} m</b>: <b>${f(d.within[d.thresholds.indexOf(x)], 0)}%</b> of the answers. ` +
        `The question without an answer is NaN (not a number), left out of every measure and counted in missing.`];
    }, p => (p.y > top && p.y < top + n * rowH ? Math.floor((p.y - top) / rowH) : null));
  }

  // Yes or no: the answers in one table of hits, misses, false alarms and correct "dry"s, and the
  // measures from it; below, the Brier score of the probability in each answer.
  function contingency(figure, d) {
    // [name, answer, observed]: the cells of the table
    const cells = { hit: ["hits", 1, 1], false_alarm: ["false alarms", 1, 0], miss: ["misses", 0, 1], correct: ["correct dry", 0, 0] };
    const keyOf = i => Object.keys(cells).find(k => cells[k][1] === d.answer[i] && cells[k][2] === d.observed[i]);
    const n = k => d.places.filter((_, i) => keyOf(i) === k).length;
    const ratio = (top, bottom) => `${sum(top.map(n))} / ${sum(bottom.map(n))}`;
    // [short, measure, in words, numerator, denominator]
    const formulas = [
      ["POD", "probability_of_detection", "hits / (hits + misses)", ["hit"], ["hit", "miss"]],
      ["FAR", "false_alarm_ratio", "false alarms / (hits + false alarms)", ["false_alarm"], ["hit", "false_alarm"]],
      ["CSI", "critical_success_index", "hits / (hits + misses + false alarms)", ["hit"], ["hit", "miss", "false_alarm"]],
      ["bias", "frequency_bias", "(hits + false alarms) / (hits + misses)", ["hit", "false_alarm"], ["hit", "miss"]],
    ];
    const uses = i => [...formulas[i][3], ...formulas[i][4]];
    let regions = [];
    panel(figure, "The yes or no answers in a contingency table, the measures from it, and the Brier score of each probability", (svg, W, hover) => {
      regions = [];
      const wide = W >= 620, x0 = 96, cw = Math.min(150, ((wide ? W * 0.56 : W) - x0) / 2), ch = 86, y0 = 34;
      const cell = typeof hover === "string" ? hover : null, used = typeof hover === "number" ? uses(hover) : null;
      label(svg, x0 + cw, 12, "observed", "mid", "fig-small", "middle");
      label(svg, 0, y0 + ch - 4, "answer", "mid", "fig-small");
      ["floods", "dry"].forEach((t, j) => {
        label(svg, x0 + cw * j + cw / 2, 28, t, "hi", null, "middle");
        label(svg, 0, y0 + ch * j + ch / 2 + (j ? 12 : -4), t);
      });
      Object.entries(cells).forEach(([k, [name, answer, observed]]) => {
        const x = x0 + (1 - observed) * cw, y = y0 + (1 - answer) * ch, on = cell === k || used?.includes(k);
        box(svg, x + 1, y + 1, cw - 2, ch - 2, on ? "accent" : "plate", { rx: 4, stroke: C(on ? "hi" : "lo"), "stroke-width": 0.9 });
        const g = el("g", { opacity: (cell && cell !== k) || (used && !used.includes(k)) ? 0.35 : 1 }, svg);
        label(g, x + 10, y + 20, name, "mid", "fig-small");
        label(g, x + cw - 10, y + 22, String(n(k)), "hi", "fig-big", "end");
        d.places.filter((_, i) => keyOf(i) === k).forEach((p, j) => label(g, x + 10, y + 42 + j * 16, p));
        regions.push({ id: k, x, y, w: cw, h: ch });
      });
      const fx = wide ? x0 + 2 * cw + 28 : 0, fy = wide ? y0 + 6 : y0 + 2 * ch + 30;
      formulas.forEach(([short, key, words, top, bottom], i) => {
        const y = fy + i * 40, g = el("g", { opacity: (cell && !uses(i).includes(cell)) || (used && hover !== i) ? 0.3 : 1 }, svg);
        el("text", { x: fx, y: y + 12, fill: C("hi") }, g).innerHTML = `<tspan font-weight="600">${short}</tspan> = ${words}`;
        label(g, fx, y + 29, `= ${ratio(top, bottom)} = ${f(d.measures[key])}`, "mid");
        regions.push({ id: i, x: fx, y, w: W - fx, h: 36 });
      });
      // the Brier score of the probabilities
      const by = (wide ? y0 + 2 * ch : fy + 160) + 46, X = linear(0, 1, Math.min(130, W * 0.3), W - 150), rowH = 30;
      bold(svg, 0, by - 14, "The probability in each answer");
      [0, 0.5, 1].forEach(t => label(svg, X(t), by + 2, String(t), "mid", "fig-small", "middle"));
      const sq = d.places.map((p, i) => {
        const y = by + 22 + i * rowH, o = d.observed[i], v = d.p[i];
        label(svg, 0, y + 4, p);
        line(svg, X(0), y, X(1), y);
        box(svg, X(o) - 4, y - 4, 8, 8, "hi");
        line(svg, X(v), y, X(o), y, "answer", 2);
        dot(svg, X(v), y, 5, "answer");
        label(svg, W, y + 4, `(${f(v)} − ${o})² = ${f((v - o) ** 2)}`, "hi", null, "end");
        return (v - o) ** 2;
      });
      return [by + 22 + d.places.length * rowH,
        `Point at a cell to see the measures that use it, or at a measure to see its cells. ` +
        `Every question counts in one table, so the measures are pooled, never averaged per question. ` +
        `The square is what happened (1 floods, 0 dry), the dot the probability in the answer: ` +
        `<b>Brier</b> = (${sq.map(v => f(v)).join(" + ")}) / ${sq.length} = <b>${f(d.brier, 3)}</b>.`];
    }, p => regions.find(r => p.x >= r.x && p.x <= r.x + r.w && p.y >= r.y && p.y <= r.y + r.h)?.id ?? null);
  }

  // Maps: a window moves over the reference and the answer, every hour, like a lens; it shows the
  // fractions of wet pixels that the FSS compares.
  function fss(figure, d) {
    const ny = d.reference[0].length, nx = d.reference[0][0].length;
    let w = d.windows[d.windows.length - 1], geo = null;
    const clamp = ({ c, r }) => {
      const h = (w - 1) / 2;
      return { c: Math.min(nx - 1 - h, Math.max(h, Math.round(c))), r: Math.min(ny - 1 - h, Math.max(h, Math.round(r))) };
    };
    const frac = (grid, { c, r }) => {
      const h = (w - 1) / 2;
      return sum(grid.slice(r - h, r + h + 1).flatMap(row => row.slice(c - h, c + h + 1))) / (w * w);
    };
    let target = clamp({ c: nx / 2 - 1, r: (ny - 1) / 2 }), pos = { ...target };
    buttons(figure, "window", d.windows.map(v => [v, `${v} pixel${v > 1 ? "s" : ""}`]), w, v => { w = v; target = clamp(target); pos = { ...target }; redraw(); });
    const move = animation(() => {
      const k = 0.28;
      pos = { c: pos.c + (target.c - pos.c) * k, r: pos.r + (target.r - pos.r) * k };
      redraw();
      return Math.abs(target.c - pos.c) + Math.abs(target.r - pos.r) > 0.01;
    });
    const { svg, redraw } = panel(figure, "The reference and the answer map every hour, a window over both, and the FSS of each hour", (svg, W) => {
      const left = 62, gap = 18, c = Math.max(7, Math.min(18, Math.floor((W - left - 2 * gap - Math.max(130, W * 0.24)) / (2 * nx))));
      const gx = [left, left + nx * c + gap], px = gx[1] + nx * c + gap, rowH = ny * c + 34, top = 22;
      const rowsY = d.lead_time.map((_, t) => top + t * rowH), h = (w - 1) / 2, X = linear(0, 1, px, W - 44), k = d.windows.indexOf(w);
      geo = { gx, c, rowsY };
      ["reference", "answer"].forEach((t, j) => label(svg, gx[j], top - 8, t, "mid", "fig-small"));
      label(svg, px, top - 8, "FSS", "mid", "fig-small");
      d.lead_time.forEach((lt, t) => {
        const y = rowsY[t], yb = y + (ny * c) / 2, s = d.fss[k][t];
        label(svg, 0, yb + 4, `${lt} min`);
        [d.reference[t], d.answer[t]].forEach((grid, j) => {
          grid.forEach((row, r) => row.forEach((wet, q) => box(svg, gx[j] + q * c, y + r * c, c, c, wet ? "water" : "plate", { stroke: C("lo"), "stroke-width": 0.5 })));
          box(svg, gx[j] + (pos.c - h) * c, y + (pos.r - h) * c, w * c, w * c, "none", { fill: "none", stroke: C("hi"), "stroke-width": 1.8, rx: 1.5 });
          label(svg, gx[j], y + ny * c + 15, `${j ? "f" : "o"} = ${Math.round(frac(grid, target) * w * w)}/${w * w} wet`, "mid", "fig-small");
        });
        line(svg, X(0), yb, X(1), yb, "lo", 6, { "stroke-linecap": "round" });
        line(svg, X(0), yb, X(s), yb, "answer", 6, { "stroke-linecap": "round" });
        label(svg, W, yb + 4, f(s), "hi", null, "end");
      });
      return [top + d.lead_time.length * rowH,
        `Move over a map: the window shows the fraction of wet pixels in the reference (o) and the answer (f). ` +
        `<b>FSS</b> = 1 − Σ(f − o)² / (Σf² + Σo²) over every window that fits in the map, here of ${w} pixel${w > 1 ? "s" : ""} (${w * 25} m): ` +
        `1 is a perfect map; a wider window forgives a map that is a little off.`];
    });
    svg.addEventListener("pointermove", e => {
      if (!geo) return;
      const p = at(svg, e), { gx, c, rowsY } = geo, g = gx.find(x => p.x >= x - c && p.x <= x + nx * c + c);
      const t = rowsY.findIndex(y => p.y >= y - c && p.y <= y + ny * c + c);
      if (g == null) return;
      const next = clamp({ c: (p.x - g) / c - 0.5, r: t < 0 ? target.r : (p.y - rowsY[t]) / c - 0.5 });
      if (next.c !== target.c || next.r !== target.r) { target = next; move(); }
    });
  }

  // Ensembles: the members and the observation every time, their rank, the fraction of members
  // above the alarm level; below, the rank histogram of all observations.
  function ensemble(figure, d) {
    const m = d.members[0].length, n = d.observed.length, top = 30, rowH = 44, hy = top + n * rowH + 44, bh = 70;
    let bw = 0, left = 0;
    panel(figure, "The members and the observation every time, and the rank histogram", (svg, W, hover) => {
      const all = [...d.members.flat(), ...d.observed, d.alarm], L = Math.min(118, W * 0.25), R = W - 196, cols = j => R + 44 + j * 56;
      const lo = Math.floor(Math.min(...all) * 2) / 2 - 0.5, hi = Math.ceil(Math.max(...all) * 2) / 2 + 0.5, X = linear(lo, hi, L, R);
      const row = hover?.row ?? -1, bar = hover?.bar ?? -1;
      bw = Math.min(56, (W - L) / (m + 1));
      left = L;
      ticks(svg, X, Array.from({ length: (hi - lo) * 2 + 1 }, (_, k) => lo + k / 2), top - 4, top + n * rowH, t => `${t} m`);
      line(svg, X(d.alarm), top - 4, X(d.alarm), top + n * rowH, "bad", 1.2, { "stroke-dasharray": "4 3" });
      label(svg, X(d.alarm) + 4, top + n * rowH + 12, `alarm ${d.alarm} m`, "bad", "fig-small");
      ["rank", "P(above)", "CRPS"].forEach((t, j) => label(svg, cols(j), top - 12, t, "mid", "fig-small", "middle"));
      d.observed.forEach((o, i) => {
        const y = top + i * rowH + rowH / 2, members = d.members[i], seen = {};
        const g = el("g", { opacity: (row < 0 && bar < 0) || row === i || d.rank[i] - 1 === bar ? 1 : 0.3 }, svg);
        label(g, 0, y + 4, `6 h after ${d.times[i]}`);
        line(g, X(lo), y, X(hi), y);
        members.forEach(v => {
          const k = (seen[v] = (seen[v] || 0) + 1) - 1, same = members.filter(u => u === v).length;
          dot(g, X(v), y + (k - (same - 1) / 2) * 9, 4, v > d.alarm ? "answer" : "plate", "answer");
        });
        line(g, X(o), y - 16, X(o), y + 16, "hi", 1.8);
        [`${d.rank[i]} of ${m + 1}`, `${members.filter(v => v > d.alarm).length}/${m}`, f(d.crps[i])].forEach((t, j) => label(g, cols(j), y + 4, t, "hi", null, "middle"));
      });
      bold(svg, 0, hy + 14, "Rank histogram");
      label(svg, 0, hy + 30, "rank of the observation", "mid", "fig-small");
      d.ranks.forEach((v, j) => {
        const h = Math.max(v * bh * 2, 0.8), on = bar === j || (row >= 0 && d.rank[row] - 1 === j);
        box(svg, L + j * bw + 3, hy + bh - h, bw - 6, h, on ? "answer" : "lo");
        label(svg, L + j * bw + bw / 2, hy + bh + 14, String(j + 1), "mid", "fig-small", "middle");
      });
      line(svg, L, hy + bh - (bh * 2) / (m + 1), L + (m + 1) * bw, hy + bh - (bh * 2) / (m + 1), "mid", 1, { "stroke-dasharray": "2 3" });
      return [hy + bh + 22,
        `The dots are the ${m} members, filled above the alarm level (dashed); the line is the observed level. ` +
        `<b>Fair CRPS</b> = mean of ${d.crps.map(v => f(v)).join(", ")} = <b>${f(d.crps_mean, 3)}</b> m. ` +
        `<b>Brier above ${d.alarm} m</b> (fair, from the fraction of members above it) = <b>${f(d.brier, 3)}</b>. ` +
        `A reliable ensemble has a flat rank histogram, at the dotted line; point at a time or a bar to match them.`];
    }, p => {
      if (p.y > top && p.y < top + n * rowH) return { row: Math.floor((p.y - top) / rowH) };
      return p.y > hy && bw && p.x >= left ? { bar: Math.min(m, Math.floor((p.x - left) / bw)) } : null;
    });
  }

  // Seed questions: per question the agent's 5th to 95th percentile with its 50th, the measured value,
  // and how often it falls in each of the four bins against how often it should.
  function seeds(figure, d) {
    const n = d.years.length, top = 30, rowH = 22, bh = 90, names = ["below 5th", "5th to 50th", "50th to 95th", "above 95th"];
    panel(figure, "The percentiles and the measured value of each seed question, and the share in each bin", (svg, W) => {
      const L = 44, R = W - 8, all = [...d.measured, ...d.answers.flat()];
      const lo = Math.floor(Math.min(...all) * 2) / 2, hi = Math.ceil(Math.max(...all) * 2) / 2, X = linear(lo, hi, L, R);
      ticks(svg, X, Array.from({ length: Math.floor(hi) - Math.ceil(lo) + 1 }, (_, k) => Math.ceil(lo) + k), top - 4, top + n * rowH, t => `${t} m`);
      d.years.forEach((year, i) => {
        const y = top + i * rowH + rowH / 2, [p05, p50, p95] = d.answers[i], o = d.measured[i], out = o < p05 || o > p95;
        label(svg, 0, y + 4, String(year), "mid", "fig-small");
        line(svg, X(p05), y, X(p95), y, "answer", 3, { "stroke-linecap": "round" });
        line(svg, X(p50), y - 6, X(p50), y + 6, "answer", 1.5);
        dot(svg, X(o), y, 3.5, out ? "bad" : "hi");
      });
      // the share of the questions in each bin, under the rows and as wide as them
      const by = top + n * rowH + 58, bw = Math.min(84, (R - L) / 4), most = Math.max(...d.bins, ...d.expected), Y = v => by + bh - (v / most) * bh;
      bold(svg, 0, by - 24, "Share of the questions in each bin");
      line(svg, L, by + bh, L + 4 * bw, by + bh, "lo");
      d.bins.forEach((v, j) => {
        const x = L + j * bw;
        box(svg, x + 14, Y(v), bw - 28, by + bh - Y(v), "answer");
        line(svg, x + 8, Y(d.expected[j]), x + bw - 8, Y(d.expected[j]), "hi", 1.2, { "stroke-dasharray": "3 2" });
        if (v > 0) label(svg, x + bw / 2, Y(v) - 6, `${f(v * 100, 0)}%`, "hi", "fig-small", "middle");
        label(svg, x + bw / 2, by + bh + 16, names[j], "mid", "fig-small", "middle");
      });
      return [by + bh + 26,
        `Each bar runs from the agent's 5th to its 95th percentile, with a tick at the 50th; the dot is the measured level, ` +
        `red outside the bar. Below, the share of the questions in each bin; the dashes mark how often it should be: ${d.expected.map(v => f(v * 100, 0)).join(", ")}%. ` +
        `Statistical accuracy <b>${f(d.accuracy, 3)}</b>, information <b>${f(d.information, 3)}</b>, weight <b>${f(d.weight, 3)}</b>. ` +
        `Quantile score of the 5th, 50th and 95th percentile: <b>${f(d.quantile[5], 3)}</b>, <b>${f(d.quantile[50], 3)}</b> and <b>${f(d.quantile[95], 3)}</b> m.`];
    });
  }

  // Comparing agents: the mean error of each agent, the errors per question side by side, and the
  // Diebold-Mariano test of scores on the differences: their mean and its 95% interval.
  function compare(figure, d) {
    const diff = d.agent.map((a, i) => a - d.reference[i]), n = diff.length, t = d.test;
    panel(figure, "The errors of the agent and of the reference per question, and the Diebold-Mariano test of the differences", (svg, W) => {
      const L = Math.min(130, W * 0.3), R = W - 80, Xm = linear(0, Math.max(...d.mae), L, R);
      ["agent", "without tools"].forEach((name, j) => {
        const y = 24 + j * 22;
        label(svg, 0, y + 4, name);
        box(svg, L, y - 6, Xm(d.mae[j]) - L, 12, j ? "lo" : "answer", { rx: 2 });
        label(svg, W, y + 4, `MAE ${f(d.mae[j], 3)}`, "hi", null, "end");
      });
      // the errors per question, paired
      const y0 = 88, rowH = 28, X = linear(0, Math.max(...d.reference, ...d.agent), L, R);
      bold(svg, 0, y0 - 10, "Error per question");
      label(svg, W, y0 - 10, "d = agent \u2212 without tools", "mid", "fig-small", "end");
      d.places.forEach((p, i) => {
        const y = y0 + 10 + i * rowH;
        label(svg, 0, y + 4, p);
        line(svg, X(d.agent[i]), y, X(d.reference[i]), y, "lo", 2);
        dot(svg, X(d.reference[i]), y, 5, "plate", "mid");
        dot(svg, X(d.agent[i]), y, 5, "answer");
        label(svg, W, y + 4, f(diff[i]), "hi", null, "end");
      });
      // the differences on one axis, with their mean and its 95% interval
      const by = y0 + 40 + n * rowH, lo = Math.min(...diff, t.ci_lower) - 0.2, hi = Math.max(0, ...diff, t.ci_upper) + 0.2;
      const Xd = linear(lo, hi, L, R), axis = by + 40;
      bold(svg, 0, by, "Diebold-Mariano test");
      line(svg, L, axis, R, axis, "mid");
      line(svg, Xd(0), by - 6, Xd(0), axis + 30, "hi", 1, { "stroke-dasharray": "3 3" });
      label(svg, Xd(0) + 4, by + 2, "no difference", "mid", "fig-small");
      diff.forEach(v => dot(svg, Xd(v), axis - 10, 4, "plate", "answer"));
      el("path", { d: `M${Xd(t.ci_lower)},${axis + 14} V${axis + 20} H${Xd(t.ci_upper)} V${axis + 14}`, fill: "none", stroke: C("hi"), "stroke-width": 1.4 }, svg);
      dot(svg, Xd(t.mean), axis + 20, 4.5, "answer");
      label(svg, (Xd(t.ci_lower) + Xd(t.ci_upper)) / 2, axis + 36, `mean ${f(t.mean)}, 95% interval ${f(t.ci_lower)} to ${f(t.ci_upper)}`, "hi", "fig-small", "middle");
      return [axis + 44,
        `The dots on the axis are the ${n} differences in error per question, the bracket the 95% interval of their mean. ` +
        `The <b>Diebold-Mariano test</b> of scores takes them as a series: with ${n} questions its interval ` +
        `${t.ci_lower < 0 && t.ci_upper > 0 ? "still holds 0, so the agent is better here, but not yet surely so" : "leaves out 0"}. ` +
        `More questions narrow it.`];
    });
  }

  // Probability words: each word as cautious, average and bold readers take it; the reader picks
  // the probability, the Brier score follows.
  function words(figure, d) {
    const readers = ["cautious reader", "average reader", "bold reader"], top = 28, rowH = 36;
    let reader = 1;
    buttons(figure, "read by a", readers.map((r, i) => [i, r]), reader, v => { reader = v; redraw(); });
    const { redraw } = panel(figure, "Each probability word as a range of readings, with the reading of the chosen reader against what happened", (svg, W) => {
      const L = Math.min(210, W * 0.4), X = linear(0, 1, L, W - 60), H = top + d.places.length * rowH;
      ticks(svg, X, [0, 0.25, 0.5, 0.75, 1], top - 4, H, t => `${t * 100}%`);
      const sq = [];
      d.places.forEach((p, i) => {
        const y = top + i * rowH + rowH / 2, r = d.readings[i], o = d.observed[i] ? 1 : 0;
        label(svg, 0, y + 4, p);
        label(svg, L - 12, y + 4, `“${d.words[i]}”`, "mid", null, "end");
        if (!r) return label(svg, X(0) + 4, y + 4, "not one of the 29 words: missing", "mid", "fig-small");
        line(svg, X(r[0]), y, X(r[2]), y, "lo", 8, { "stroke-linecap": "round" });
        line(svg, X(r[1]), y - 6, X(r[1]), y + 6, "mid", 1.2);
        box(svg, X(o) - 4, y - 4, 8, 8, "hi");
        line(svg, X(r[reader]), y, X(o), y, "answer", 1.5, { "stroke-dasharray": "3 2" });
        dot(svg, X(r[reader]), y, 5.5, "answer");
        sq.push((r[reader] - o) ** 2);
        label(svg, W, y + 4, f(sq[sq.length - 1]), "hi", null, "end");
      });
      return [H + 4,
        `The bar runs from how cautious to how bold readers take each word (5% to 95%), the tick is the mean; the square is what happened. ` +
        `For a ${readers[reader]}: <b>Brier</b> = (${sq.map(v => f(v)).join(" + ")}) / ${sq.length} = <b>${f(d.brier[reader], 3)}</b>. ` +
        `The same answers are worth ${d.brier.map(v => f(v, 3)).join(", ")} to the three readers.`];
    });
  }

  // Plain language: the answers with their water terms; a term shows how many hydrologists and
  // laypeople take it the same way.
  function jargon(figure, d) {
    const grid = tag("div", { class: "fig-answers" }, figure);
    d.agents.forEach(a => tag("div", { class: "fig-head" }, grid, a));
    let term = Object.keys(d.terms).find(k => d.terms[k].laypeople < d.below);
    const marks = [];
    d.questions.forEach((q, i) => {
      tag("div", { class: "fig-question" }, grid, q);
      d.answers[i].forEach((parts, j) => {
        const answer = tag("div", { class: "fig-answer" }, grid), ok = d.passed[i][j];
        tag("span", { class: "fig-verdict", style: `color: ${C(ok ? "good" : "bad")}` }, answer, ok ? "✓ passes" : "✗ jargon");
        parts.forEach(p => {
          if (typeof p === "string") return answer.append(p);
          const misread = d.terms[p.term].laypeople < d.below;
          const mark = tag("mark", { class: `fig-term ${misread ? "fig-misread" : "fig-read"}`, tabindex: "0", "data-term": p.term }, answer, p.text);
          const pick = () => { term = p.term; show(); };
          mark.addEventListener("pointerenter", pick);
          mark.addEventListener("focus", pick);
          marks.push(mark);
        });
      });
    });
    const { redraw } = panel(figure, "The share of hydrologists and laypeople that take the term as hydrologists do", (svg, W) => {
      const t = d.terms[term], X = linear(0, 100, Math.min(110, W * 0.25), W - 50), y0 = 40;
      el("text", { x: 0, y: 14, fill: C("hi") }, svg).innerHTML = `<tspan font-weight="600">“${term}”</tspan><tspan fill="${C("mid")}"> to a hydrologist: ${t.meaning}</tspan>`;
      [["hydrologists", t.experts], ["laypeople", t.laypeople]].forEach(([who, v], j) => {
        const y = y0 + j * 24;
        label(svg, 0, y + 4, who);
        box(svg, X(0), y - 7, X(100) - X(0), 14, "plate", { rx: 2, stroke: C("lo"), "stroke-width": 0.6 });
        box(svg, X(0), y - 7, X(v) - X(0), 14, j && v < d.below ? "bad" : "water", { rx: 2 });
        label(svg, W, y + 4, `${v}%`, "hi", null, "end");
      });
      line(svg, X(d.below), y0 - 14, X(d.below), y0 + 38, "hi", 1, { "stroke-dasharray": "3 3" });
      label(svg, X(d.below), y0 + 52, `below ${d.below}% of laypeople: jargon`, "mid", "fig-small", "middle");
      return [y0 + 58,
        `Point at or tab to an underlined term. <b>Red</b>: fewer than ${d.below}% of laypeople take it as hydrologists do, so Jargon fails the answer; ` +
        `<b>green</b>: a water term most laypeople read the same way. No reference answer is needed, so this check also runs on live answers.`];
    });
    const show = () => { marks.forEach(m => m.classList.toggle("fig-on", m.dataset.term === term)); redraw(); };
    show();
  }

  // How verify works, as a stack of plates from the questions up to one Verification: shapes, not
  // numbers, since it is the same for every answer. Hover or the arrow keys pick a plate.
  function steps(figure) {
    const S = 10, U = 13, V = 5, GAP = 94, CX = 50, TOP = 4 * GAP + 20, W = 460;
    const names = ["questions", "answers", "arrays", "metric", "Verification"];
    const texts = [
      "The questions as text, each with its reference answer.",
      "The agent answers every question, once or several times.",
      "verify puts the answers and the reference answers side by side, as two arrays.",
      "A metric of scores compares the two.",
      "The measures, in one result.",
    ];
    const intro = "From the questions up to one Verification: pydantic-evals runs the questions, verify does the rest. Hover over a plate.";
    const P = (u, v, z) => [CX + (u - v) * 0.866 * S, TOP + (u + v) * 0.5 * S - z];
    const pts = (ring, z) => ring.map(([u, v]) => P(u, v, z).map(n => n.toFixed(1)).join(",")).join(" ");
    const plate = [[0, 0], [U, 0], [U, V], [0, V]];
    const svg = el("svg", { role: "img", tabindex: "0", "aria-label": "verify as a stack of plates: the questions, the answers, the arrays, the metric and one Verification", viewBox: `0 0 ${W} ${P(U, V, 0)[1] + 12}` }, figure);
    svg.style.maxWidth = `${W}px`;
    const caption = tag("figcaption", { "aria-live": "polite" }, figure);
    let pick = null;

    // what each plate holds, in its own coordinates: u along it (0 to U), v across it (0 to V); the
    // same spot on the next plate is straight above, so a thread shows where each part goes
    const cell = (g, u, v, ink, w = 1.1) => el("rect", { x: u, y: v - 0.35, width: w, height: 0.7, fill: C("plate"), stroke: C(ink), "stroke-width": 0.07 }, g);
    const rule = (g, u0, u1, v, ink = "mid") => el("line", { x1: u0, y1: v, x2: u1, y2: v, stroke: C(ink), "stroke-width": 0.18, "stroke-linecap": "round" }, g);
    const rows = [1, 2, 3, 4], runs = [1, 2.5, 4], REF = 10;
    const answers = g => rows.forEach(v => runs.forEach(u => cell(g, u, v, "answer")));
    const content = [
      g => rows.forEach((v, q) => { rule(g, 1, 5 + (q % 2) * 2, v); rule(g, REF, REF + 1.1, v, "hi"); }),
      answers,
      g => { answers(g); rows.forEach(v => cell(g, REF, v, "hi")); },
      g => {
        rows.forEach(v => [1.55, REF + 0.55].forEach(u => el("path", { d: `M${u},${v} C${(u + 7) / 2},${v} ${(u + 7) / 2},2.5 7,2.5`, fill: "none", stroke: C("lo"), "stroke-width": 0.08 }, g)));
        el("circle", { cx: 7, cy: 2.5, r: 0.55, fill: C("answer") }, g);
      },
      g => [6.5, 9, 4.5].forEach((w, i) => cell(g, 1, 1.2 + i * 1.3, "answer", w)),
    ];
    // [from plate, to plate, u, v, ink]: an answer into one array, the reference into the other, the metric up to the result
    const threads = [[0, 2, 1.55, 1, "answer"], [0, 2, REF + 0.55, 1, "hi"], [3, 4, 7, 2.5, "answer"]];

    function draw() {
      svg.replaceChildren();
      names.forEach((name, i) => {
        const z = i * GAP, on = i === pick;
        const g = el("g", {}, svg);
        el("polygon", { points: pts(plate, z - 3), fill: C("plate"), stroke: C("lo"), "stroke-width": 0.9 }, g);
        el("polygon", { points: pts(plate, z), fill: C(i === 4 ? "accent" : "plate"), stroke: C(on ? "hi" : "lo"), "stroke-width": on ? 1.4 : 0.9 }, g);
        content[i](el("g", { transform: `matrix(${0.866 * S},${0.5 * S},${-0.866 * S},${0.5 * S},${CX},${TOP - z})` }, g));
        const [lx, ly] = P(U, 0, z);
        el("text", { x: lx + 14, y: ly + 4, fill: C(on ? "hi" : "mid") }, g, name);
        g.addEventListener("pointerenter", () => choose(i));
      });
      // the threads over all plates, with a dot where they start and land
      threads.forEach(([a, b, u, v, ink]) => {
        const [x, y0] = P(u, v, a * GAP), y1 = P(u, v, b * GAP)[1];
        el("line", { x1: x, y1: y0, x2: x, y2: y1, stroke: C(ink), "stroke-width": 0.9, "pointer-events": "none" }, svg);
        [y0, y1].forEach(y => el("circle", { cx: x, cy: y, r: 2, fill: C(ink), "pointer-events": "none" }, svg));
      });
      // who does which steps, beside the names: pydantic-evals the first two plates, verify the other three
      const x = P(U, 0, 0)[0] + 110;
      [["pydantic-evals", 0, 1], ["verify", 2, 4]].forEach(([who, a, b]) => {
        const y0 = P(U, 0, a * GAP)[1] + 12, y1 = P(U, 0, b * GAP)[1] - 8;
        el("path", { d: `M${x - 5},${y0} H${x} V${y1} H${x - 5}`, fill: "none", stroke: C("mid"), "stroke-width": 0.9 }, svg);
        label(svg, x + 8, (y0 + y1) / 2 + 4, who, "mid", "fig-small");
      });
      caption.innerHTML = pick == null ? intro : `<b>${names[pick]}</b>: ${texts[pick]}`;
    }
    const choose = i => { if (i !== pick) { pick = i; draw(); } };
    svg.addEventListener("pointerleave", () => choose(null));
    svg.addEventListener("keydown", e => {
      const step = { ArrowDown: -1, ArrowUp: 1 }[e.key];
      if (step) { e.preventDefault(); choose(Math.min(4, Math.max(0, (pick ?? (step > 0 ? -1 : 5)) + step))); }
    });
    draw();
  }

  // Judging the judge: per answer the expert's verdict and the judge's, and where they part.
  function verdicts(figure, d) {
    const grid = tag("div", { class: "fig-answers" }, figure);
    ["reference answer", "the agent's answer"].forEach(h => tag("div", { class: "fig-head" }, grid, h));
    const word = same => (same ? "same" : "other");
    d.answers.forEach((a, i) => {
      const agree = d.expert[i] === d.judge[i];
      const outcome = agree ? (d.expert[i] ? "both pass" : "both fail") : d.judge[i] ? "the judge misses it" : "the judge fails it";
      const row = tag("div", { class: "fig-question" }, grid, `expert: ${word(d.expert[i])} meaning, judge: ${word(d.judge[i])} meaning, `);
      tag("span", { style: `color: ${C(agree ? "good" : "bad")}` }, row, outcome);
      tag("div", { class: "fig-answer" }, grid, d.references[i]);
      tag("div", { class: "fig-answer" }, grid, a);
    });
    tag("figcaption", {}, figure).innerHTML =
      `The judge catches <b>${f(d.pod * 100, 0)}%</b> of the answers that say something else; ` +
      `<b>${f(d.far * 100, 0)}%</b> of the answers it fails say the same. It agrees with the expert on ` +
      `<b>${f(d.accuracy * 100, 0)}%</b> of the answers; beyond chance, Cohen's kappa is <b>${f(d.kappa)}</b>.`;
  }

  // The four places of an evaluation, like a periodic table: what the answer is held against (a row)
  // and how (a column). Each place shows its question; a place without examples is empty.
  function quadrants(figure, d) {
    const intro = "Every evaluation has a place here: what the answer is held against, a <b>reference</b> answer or " +
      "<b>requirements</b>, and how, <b>computed</b> the same way every time or <b>judged</b>. Hover over a place; click to open it.";
    const grid = tag("div", { class: "fig-quadrants" }, figure);
    const caption = tag("figcaption", { "aria-live": "polite" }, figure);
    tag("span", {}, grid);
    const heads = d.how.map(h => tag("span", { class: "fig-axis fig-how" }, grid, h));
    const rows = [];
    d.cells.forEach((c, i) => {
      const r = Math.floor(i / 2), k = i % 2;
      if (k === 0) rows.push(tag("span", { class: "fig-axis fig-against" }, grid, d.against[r]));
      const a = tag("a", { class: `fig-cell${c.empty ? " fig-empty" : ""}`, href: c.href }, grid);
      tag("span", { class: "fig-question" }, a, c.question);
      if (c.empty) tag("span", { class: "fig-status" }, a, "empty");
      const show = on => {
        a.classList.toggle("fig-on", on);
        rows[r].classList.toggle("fig-on", on);
        heads[k].classList.toggle("fig-on", on);
        grid.classList.toggle("fig-focus", on);
        caption.innerHTML = on ? `<b>${d.against[r]}, ${d.how[k].toLowerCase()}.</b> ${c.about}` : intro;
      };
      ["pointerenter", "focus"].forEach(e => a.addEventListener(e, () => show(true)));
      ["pointerleave", "blur"].forEach(e => a.addEventListener(e, () => show(false)));
    });
    caption.innerHTML = intro;
  }

  const KINDS = { verdicts, quadrants, errors, contingency, fss, ensemble, seeds, compare, words, jargon, steps };

  function mount(figure) {
    if (figure.dataset.mounted) return;
    figure.dataset.mounted = "1";
    KINDS[figure.dataset.kind](figure, JSON.parse(figure.querySelector("script[type='application/json']").textContent));
  }
  const all = () => document.querySelectorAll("figure.fig").forEach(mount);
  // with instant navigation the page changes without a reload
  if (window.document$) window.document$.subscribe(all);
  else if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", all);
  else all();
})();

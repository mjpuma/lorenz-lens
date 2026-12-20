// Lorenz lens core: same math as lorenzlens/__init__.py.
// units: array of [size, value]; size > 0, value >= 0.
(function (root) {
  function curve(units, desc) {
    const u = units.filter(r => r[0] > 0 && r[1] >= 0 && isFinite(r[0]) && isFinite(r[1]));
    u.sort((a, b) => desc ? b[1] / b[0] - a[1] / a[0] : a[1] / a[0] - b[1] / b[0]);
    const x = [0], y = [0];
    for (const [s, v] of u) { x.push(x[x.length - 1] + s); y.push(y[y.length - 1] + v); }
    return { x, y, S: x[x.length - 1], V: y[y.length - 1] };
  }
  function interp(c, xv) {
    const x = c.x, y = c.y;
    if (xv <= 0) return 0;
    if (xv >= x[x.length - 1]) return y[y.length - 1];
    let lo = 0, hi = x.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (x[m] <= xv) lo = m; else hi = m; }
    const dx = x[hi] - x[lo];
    return dx > 0 ? y[lo] + (y[hi] - y[lo]) * (xv - x[lo]) / dx : y[hi];
  }
  function build(units) {
    const L = curve(units, false), D = curve(units, true);
    let a = 0;
    for (let i = 1; i < L.x.length; i++) a += (L.x[i] - L.x[i - 1]) / L.S * (L.y[i] + L.y[i - 1]) / L.V;
    return {
      L, D, S: L.S, V: L.V, n: L.x.length - 1, gini: 1 - a,
      lo: xs => interp(L, xs * L.S) / L.V,   // share in, share out
      hi: xs => interp(D, xs * L.S) / L.V,
      position(xs, ys) { const l = this.lo(xs), h = this.hi(xs); return h > l ? (ys - l) / (h - l) : NaN; }
    };
  }
  root.Lens = { build };
})(this);

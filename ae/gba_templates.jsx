// GBA overlay templates. Each takes (fields, item) and returns a 1080x1920 comp (transparent background).
// Colours and fonts come from BRAND roles (brand.json), so re-skinning = editing brand.json.
// Each template is a from-scratch rebuild of an editing technique measured on top creator reels (see README).

GBA.size = function (l, t) { var r = l.sourceRectAtTime(t || 0, false); return [r.width, r.height]; };
GBA.ctrl = function (comp, pos, name) {
    var n = comp.layers.addNull(); n.name = name || "CTRL"; n.property("Position").setValue(pos);
    n.property("Anchor Point").setValue([50, 50]);    // null is 100x100; centre it
    return n;
};
GBA.parentAll = function (comp, ctrl, skip) {
    for (var i = 1; i <= comp.numLayers; i++) {
        var l = comp.layer(i);
        if (l !== ctrl && !l.parent && (!skip || skip.indexOf(l.name) < 0)) l.parent = ctrl;
    }
};
// standard card motion on the control null: slide-up + stretch in (6 f), drift, slide-down + fade out (5 f)
GBA.cardIO = function (ctrl, dur, dy) {
    dy = dy || 70;
    var p = ctrl.property("Position").value;
    GBA.keys(ctrl.property("Position"), [0, 6, dur - 5, dur], [[p[0], p[1] + dy], [p[0], p[1]], [p[0], p[1]], [p[0], p[1] + dy * 0.6]], "easeOut");
    GBA.keys(ctrl.property("Scale"), [0, 4, 7, dur - 5, dur], [[100, 0], [100, 112], [100, 100], [100, 100], [100, 85]], "easeOut");
    GBA.keys(ctrl.property("Opacity"), [0, 2, dur - 5, dur], [0, 100, 100, 0], "linear");
};
GBA.clampX = function (x, halfW) {
    var m = BRAND.safe_zone.left, W = BRAND.frame.w;        // symmetric margins → centred cards stay on the true centre
    return Math.max(m + halfW, Math.min(W - m - halfW, x));
};

// ---------------------------------------------------------------------------------------------
// SpecCard: big value + unit, small letter-spaced label underneath, on a plate.
// fields: value "110", unit "PS", label "POWER", sub "@ 5000 RPM" (opt), x, y, color (accent role)
GBA.T.SpecCard = function (f, it) {
    var D = it.duration_frames || 60, comp = GBA.comp(it.name, D);
    var accent = f.color || "accent";
    var val = GBA.text(comp, f.value, "display", f.size || 150, "text");
    var unit = f.unit ? GBA.text(comp, f.unit, "label_heavy", Math.round((f.size || 150) * 0.42), accent, {caps: true}) : null;
    var lab = GBA.text(comp, f.label + (f.sub ? "  ·  " + f.sub : ""), "label", 40, "muted", {caps: true, tracking: 180});
    var vs = GBA.size(val), us = unit ? GBA.size(unit) : [0, 0], ls = GBA.size(lab);
    var rowW = vs[0] + (unit ? us[0] + 18 : 0), padX = 48, padY = 34;
    var w = Math.max(rowW, ls[0], f.min_w || 0) + padX * 2, h = vs[1] + ls[1] + padY * 2 + 14;
    var cx = GBA.clampX(f.x || 540, w / 2), cy = f.y || 520;
    var box = GBA.box(comp, w, h, "plate", 22, "plate"); box.property("Position").setValue([cx, cy]);
    box.property("Opacity").setValue(94);
    var bar = GBA.box(comp, 10, h - 36, accent, 5, "accent bar"); bar.property("Position").setValue([cx - w / 2 + 24, cy]);
    var top = cy - h / 2 + padY;
    val.property("Position").setValue([cx - rowW / 2 + vs[0] / 2, top + vs[1] / 2]);
    if (unit) unit.property("Position").setValue([cx - rowW / 2 + vs[0] + 18 + us[0] / 2, top + vs[1] - us[1] / 2 - 6]);
    lab.property("Position").setValue([cx, top + vs[1] + 14 + ls[1] / 2]);
    // value pops a beat after the plate lands; label slides up
    GBA.keys(val.property("Scale"), [3, 7, 10], [[60, 60], [110, 110], [100, 100]], "easeOut");
    GBA.keys(val.property("Opacity"), [3, 5], [0, 100], "linear");
    var lp = lab.property("Position").value;
    GBA.keys(lab.property("Position"), [6, 11], [[lp[0], lp[1] + 24], lp], "easeOut");
    GBA.keys(lab.property("Opacity"), [6, 10], [0, 100], "linear");
    box.moveToEnd();
    var ctrl = GBA.ctrl(comp, [cx, cy]); GBA.parentAll(comp, ctrl); GBA.cardIO(ctrl, D);
    return comp;
};

// ---------------------------------------------------------------------------------------------
// DimensionLine: measured line with end ticks between two points + value pill (+ ripple).
// fields: p1 [x,y], p2 [x,y], value "2498 MM", label "WHEELBASE", pill_offset [dx,dy] (opt)
GBA.T.DimensionLine = function (f, it) {
    var D = it.duration_frames || 75, comp = GBA.comp(it.name, D);
    var p1 = f.p1, p2 = f.p2, dx = p2[0] - p1[0], dy = p2[1] - p1[1], len = Math.sqrt(dx * dx + dy * dy);
    var nx = -dy / len * 30, ny = dx / len * 30;           // tick half-length, perpendicular
    var ln = GBA.line(comp, p1, p2, 9, "text", "dim line");
    GBA.keys(ln.trimEnd, [0, 10], [0, 100], "easeOut");
    var t1 = GBA.line(comp, [p1[0] - nx, p1[1] - ny], [p1[0] + nx, p1[1] + ny], 9, "text", "tick A");
    var t2 = GBA.line(comp, [p2[0] - nx, p2[1] - ny], [p2[0] + nx, p2[1] + ny], 9, "text", "tick B");
    GBA.keys(t1.trimEnd, [0, 4], [0, 100], "easeOut"); GBA.keys(t2.trimEnd, [8, 12], [0, 100], "easeOut");
    GBA.shadow(ln, 0.5); GBA.shadow(t1, 0.5); GBA.shadow(t2, 0.5);
    var off = f.pill_offset || [0, -90];
    var mx = (p1[0] + p2[0]) / 2 + off[0], my = (p1[1] + p2[1]) / 2 + off[1];
    var v = GBA.text(comp, f.value, "display", 86, "text");
    var lab = GBA.text(comp, f.label, "label", 34, "accent", {caps: true, tracking: 200});
    var vs = GBA.size(v), ls = GBA.size(lab), w = Math.max(vs[0], ls[0]) + 70, h = vs[1] + ls[1] + 46;
    mx = GBA.clampX(mx, w / 2);
    var pill = GBA.box(comp, w, h, "plate", h / 2.6, "pill");
    var stroke = pill.property("Contents").property(1).property("Contents").addProperty("ADBE Vector Graphic - Stroke");
    stroke.property("Color").setValue(GBA.col("accent")); stroke.property("Stroke Width").setValue(6);
    pill.property("Position").setValue([mx, my]);
    v.property("Position").setValue([mx, my - ls[1] / 2 - 4]); lab.property("Position").setValue([mx, my + vs[1] / 2 + 2]);
    var ring = GBA.box(comp, w, h, "accent", h / 2.6, "ripple"); ring.property("Position").setValue([mx, my]);
    ring.property("Contents").property(1).property("Contents").property(2).enabled = false;      // no fill
    var rs = ring.property("Contents").property(1).property("Contents").addProperty("ADBE Vector Graphic - Stroke");
    rs.property("Color").setValue(GBA.col("accent")); rs.property("Stroke Width").setValue(5);
    GBA.keys(ring.property("Scale"), [11, 24], [[100, 100], [135, 160]], "easeOut");
    GBA.keys(ring.property("Opacity"), [11, 24], [90, 0], "linear");
    v.moveToBeginning(); lab.moveToBeginning();
    var ctrl = GBA.ctrl(comp, [mx, my], "PILL");
    pill.parent = ctrl; v.parent = ctrl; lab.parent = ctrl;
    var pf = (f.pill_frame === undefined) ? 10 : f.pill_frame;     // 0 = pill on screen from the first frame
    GBA.keys(ctrl.property("Scale"), [pf, pf + 4, pf + 7], [[0, 0], [112, 112], [100, 100]], "easeOut");
    GBA.keys(ctrl.property("Opacity"), [D - 5, D], [100, 0], "linear");
    var all = [ln, t1, t2];
    for (var i = 0; i < all.length; i++) GBA.keys(all[i].property("Opacity"), [D - 5, D], [100, 0], "linear");
    return comp;
};

// ---------------------------------------------------------------------------------------------
// VerdictStamp: ✅ / ❌ rubber-stamp slam. fields: type "positive"|"negative", text "LE LO", sub "CITY + FAMILY", x, y
GBA.T.VerdictStamp = function (f, it) {
    var D = it.duration_frames || 60, comp = GBA.comp(it.name, D);
    var role = f.type === "negative" ? "negative" : "positive";
    var cx = f.x || 540, cy = f.y || 760;
    var t = GBA.fit(GBA.text(comp, f.text, "display", 140, role, {caps: true, tracking: 20}), 520);
    var sub = f.sub ? GBA.fit(GBA.text(comp, f.sub, "label_heavy", 44, "text", {caps: true, tracking: 160}), 520) : null;
    var ts = GBA.size(t), ss = sub ? GBA.size(sub) : [0, 0];
    var icon = 120, w = icon + 40 + Math.max(ts[0], ss[0]) + 110, h = Math.max(icon, ts[1] + ss[1] + 12) + 80;
    var back = GBA.box(comp, w, h, "plate", 26, "stamp plate"); back.property("Opacity").setValue(92);
    var frame = GBA.box(comp, w - 22, h - 22, role, 20, "stamp frame");
    frame.property("Contents").property(1).property("Contents").property(2).enabled = false;
    var fs = frame.property("Contents").property(1).property("Contents").addProperty("ADBE Vector Graphic - Stroke");
    fs.property("Color").setValue(GBA.col(role)); fs.property("Stroke Width").setValue(10);
    back.property("Position").setValue([cx, cy]); frame.property("Position").setValue([cx, cy]);
    var ix = cx - w / 2 + 55 + icon / 2;
    var circ = comp.layers.addShape(); circ.name = "icon";
    var g = circ.property("Contents").addProperty("ADBE Vector Group");
    g.property("Contents").addProperty("ADBE Vector Shape - Ellipse").property("Size").setValue([icon, icon]);
    g.property("Contents").addProperty("ADBE Vector Graphic - Fill").property("Color").setValue(GBA.col(role));
    circ.property("Position").setValue([ix, cy]);
    var mk = comp.layers.addShape(); mk.name = "mark"; mk.property("Position").setValue([ix, cy]);
    g = mk.property("Contents").addProperty("ADBE Vector Group");
    var mark = g.property("Contents").addProperty("ADBE Vector Shape - Group"), s = new Shape();
    if (role === "positive") { s.vertices = [[-30, 2], [-8, 24], [32, -20]]; s.closed = false; }
    else { s.vertices = [[-24, -24], [24, 24]]; s.closed = false; }
    mark.property("Path").setValue(s);
    if (role === "negative") {
        var m2 = g.property("Contents").addProperty("ADBE Vector Shape - Group"), s2 = new Shape();
        s2.vertices = [[24, -24], [-24, 24]]; s2.closed = false; m2.property("Path").setValue(s2);
    }
    var ms = g.property("Contents").addProperty("ADBE Vector Graphic - Stroke");
    ms.property("Color").setValue(GBA.col("plate")); ms.property("Stroke Width").setValue(16); ms.property("Line Cap").setValue(2);
    ms.property("Line Join").setValue(2);
    frame.moveToEnd(); back.moveToEnd();
    var tx = ix + icon / 2 + 40;
    t.property("Position").setValue([tx + ts[0] / 2, cy - (sub ? ss[1] / 2 + 6 : 0)]);
    if (sub) sub.property("Position").setValue([tx + ss[0] / 2, cy + ts[1] / 2 + 6]);
    var ctrl = GBA.ctrl(comp, [cx, cy], "STAMP"); GBA.parentAll(comp, ctrl);
    ctrl.property("Rotation").setValue(-6);
    GBA.keys(ctrl.property("Scale"), [0, 3, 6], [[260, 260], [94, 94], [100, 100]], "easeIn");
    GBA.keys(ctrl.property("Opacity"), [0, 2, D - 5, D], [0, 100, 100, 0], "linear");
    // impact shake on landing
    var p = ctrl.property("Position");
    GBA.keys(p, [3, 4, 5, 6, 7], [[cx, cy], [cx + 10, cy - 6], [cx - 8, cy + 5], [cx + 4, cy - 2], [cx, cy]], "linear");
    return comp;
};

// ---------------------------------------------------------------------------------------------
// TeaseCard: "18.8 KMPL (ARAI)" + "BUT……" dots typing on.  fields: value, unit, note "(ARAI)", tease "BUT", y
GBA.T.TeaseCard = function (f, it) {
    var D = it.duration_frames || 75, comp = GBA.comp(it.name, D);
    var cy = f.y || 520, cx = 540;
    var main = GBA.fit(GBA.text(comp, f.value + " " + (f.unit || "") + (f.note ? " " + f.note : ""), "display", 104, "text", {caps: true}), 760);
    var tease = GBA.fit(GBA.text(comp, (f.tease || "BUT") + "……", "display", 120, "accent", {caps: true}), 760);
    var ms = GBA.size(main), ts = GBA.size(tease);
    var w = Math.max(ms[0], ts[0]) + 100, h = ms[1] + ts[1] + 90;
    var box = GBA.box(comp, w, h, "plate", 22, "plate"); box.property("Opacity").setValue(94); box.property("Position").setValue([cx, cy]);
    main.property("Position").setValue([cx, cy - h / 2 + 40 + ms[1] / 2]);
    tease.property("Position").setValue([cx, cy + h / 2 - 40 - ts[1] / 2]);
    // dots appear one by one: reveal by characters with a range selector
    var an = tease.property("Text").property("Animators").addProperty("ADBE Text Animator");
    an.property("Properties").addProperty("ADBE Text Opacity").setValue(0);
    var sel = an.property("Selectors").addProperty("ADBE Text Selector");
    var n = (f.tease || "BUT").length + 2;
    sel.property("Advanced").property("Units").setValue(2);
    var st = sel.property("ADBE Text Index Start");
    sel.property("ADBE Text Index End").setValue(99);
    GBA.keys(st, [8, 14, 22, 30], [0, n - 2, n - 1, n], "hold");
    GBA.keys(main.property("Scale"), [2, 6, 9], [[70, 70], [106, 106], [100, 100]], "easeOut");
    box.moveToEnd();
    var ctrl = GBA.ctrl(comp, [cx, cy]); GBA.parentAll(comp, ctrl); GBA.cardIO(ctrl, D);
    return comp;
};

// ---------------------------------------------------------------------------------------------
// HookTitle: the claim on screen from frame 0, one plate per line, key word in accent.
// fields: lines ["YEH SUV", "TATA KI IMAGE", "BADAL GAYI"], accent_line 2 (index, opt), y (top of block)
GBA.T.HookTitle = function (f, it) {
    var D = it.duration_frames || 75, comp = GBA.comp(it.name, D);
    var y = f.y || 300, gap = 14;
    for (var i = 0; i < f.lines.length; i++) {
        var role = (i === f.accent_line) ? "accent" : "text";
        var t = GBA.text(comp, f.lines[i], "display", f.size || 112, role, {caps: true});
        var s = GBA.size(t), w = s[0] + 50, h = s[1] + 30;
        var b = GBA.box(comp, w, h, "plate", 12, "line plate " + i); b.property("Opacity").setValue(94);
        var cx = BRAND.frame.w / 2;
        b.property("Position").setValue([cx, y + h / 2]); t.property("Position").setValue([cx, y + h / 2]);
        t.moveBefore(b);
        var f0 = i * 3;
        var n = GBA.ctrl(comp, [cx, y + h / 2], "L" + i); b.parent = n; t.parent = n;
        if (i === 0) {   // line 0 is fully legible on frame 0, because frame 0 is the Reels cover
            GBA.keys(n.property("Scale"), [0, 3, 6], [[100, 100], [104, 104], [100, 100]], "easeOut");
            GBA.keys(n.property("Opacity"), [D - 4, D], [100, 0], "linear");
        } else {
            GBA.keys(n.property("Scale"), [f0, f0 + 4, f0 + 7], [[100, 0], [100, 115], [100, 100]], "easeOut");
            GBA.keys(n.property("Opacity"), [f0, f0 + 2, D - 4, D], [0, 100, 100, 0], "linear");
        }
        y += h + gap;
    }
    return comp;
};

// ---------------------------------------------------------------------------------------------
// NumberTicker: counts from → to (eased), unit + label.  fields: from 0, to 5.1, decimals 1, unit "M", label "TURNING RADIUS", y
GBA.T.NumberTicker = function (f, it) {
    var D = it.duration_frames || 60, comp = GBA.comp(it.name, D);
    var cx = f.x || BRAND.frame.w / 2, cy = f.y || 560;
    var dec = f.decimals || 0, T1 = (f.count_frames || 18) / BRAND.frame.fps;
    var num = GBA.text(comp, String(f.to), "display", 190, "text");
    num.property("Source Text").expression =
        "var v = ease(time, " + GBA.F(2) + ", " + (GBA.F(2) + T1) + ", " + (f.from || 0) + ", " + f.to + ");" +
        "v.toFixed(" + dec + ");";
    var unit = GBA.text(comp, f.unit || "", "label_heavy", 80, "accent", {caps: true});
    var lab = GBA.text(comp, f.label, "label", 42, "muted", {caps: true, tracking: 200});
    var ns = GBA.size(num, 2), us = GBA.size(unit), ls = GBA.size(lab);
    var w = Math.max(ns[0] + us[0] + 18, ls[0], f.min_w || 0) + 110, h = ns[1] + ls[1] + 110;
    var box = GBA.box(comp, w, h, "plate", 24, "plate"); box.property("Opacity").setValue(94); box.property("Position").setValue([cx, cy]);
    GBA.centerAnchor(num);
    var rowW = ns[0] + 18 + us[0], top = cy - h / 2 + 40;
    num.property("Position").setValue([cx - rowW / 2 + ns[0] / 2, top + ns[1] / 2]);
    unit.property("Position").setValue([cx - rowW / 2 + ns[0] + 18 + us[0] / 2, top + ns[1] - us[1] / 2 - 8]);
    lab.property("Position").setValue([cx, top + ns[1] + 26 + ls[1] / 2]);
    box.moveToEnd();
    var ctrl = GBA.ctrl(comp, [cx, cy]); GBA.parentAll(comp, ctrl); GBA.cardIO(ctrl, D);
    // landing pulse when the count finishes
    var land = 2 + (f.count_frames || 18);
    GBA.keys(num.property("Scale"), [land, land + 3, land + 6], [[100, 100], [112, 112], [100, 100]], "easeOut");
    return comp;
};

// ---------------------------------------------------------------------------------------------
// SeriesTitle: series pill + episode line, slides in from the left.  fields: series "GBA MEASURED", episode "EP 07 · TATA NEXON"
GBA.T.SeriesTitle = function (f, it) {
    var D = it.duration_frames || 60, comp = GBA.comp(it.name, D);
    var cx = BRAND.frame.w / 2, y = f.y || 300;
    var s = GBA.text(comp, f.series, "label_heavy", 46, "plate", {caps: true, tracking: 220});
    var ss = GBA.size(s), pw = ss[0] + 46, ph = ss[1] + 26;
    var pill = GBA.box(comp, pw, ph, "accent", ph / 2, "pill");
    pill.property("Position").setValue([cx, y]); s.property("Position").setValue([cx, y]); s.moveToBeginning();
    var e = GBA.text(comp, f.episode, "display", 84, "text", {caps: true});
    var es = GBA.size(e); e.property("Position").setValue([cx, y + ph / 2 + 18 + es[1] / 2]);
    GBA.shadow(e, 0.6);
    var all = [pill, s, e];
    for (var i = 0; i < all.length; i++) {
        var p = all[i].property("Position").value, f0 = (i === 2) ? 3 : 0;
        GBA.keys(all[i].property("Scale"), [f0, f0 + 4, f0 + 7, D - 5, D], [[0, 0], [110, 110], [100, 100], [100, 100], [0, 0]], "easeOut");
    }
    return comp;
};

// ---------------------------------------------------------------------------------------------
// ProsConsCounter: "3 ACHHI BAATEIN" / "2 KAMIYAN" preview cards.  fields: pros 3, cons 2, pros_label, cons_label
GBA.T.ProsConsCounter = function (f, it) {
    var D = it.duration_frames || 60, comp = GBA.comp(it.name, D);
    var rows = [["positive", f.pros, f.pros_label || "ACHHI BAATEIN"], ["negative", f.cons, f.cons_label || "KAMIYAN"]];
    var cx = BRAND.frame.w / 2, y = f.y || 520;
    for (var i = 0; i < 2; i++) {
        var role = rows[i][0];
        var n = GBA.text(comp, String(rows[i][1]), "display", 150, "plate");
        var l = GBA.text(comp, rows[i][2], "label_heavy", 62, "text", {caps: true, tracking: 60});
        var ns = GBA.size(n), ls = GBA.size(l), w = 170 + ls[0] + 80, h = 190;
        var plate = GBA.box(comp, w, h, "plate", 28, "plate " + i); plate.property("Opacity").setValue(94);
        var chip = GBA.box(comp, 150, 150, role, 24, "chip " + i);
        var cy = y + i * (h + 24);
        plate.property("Position").setValue([cx, cy]);
        chip.property("Position").setValue([cx - w / 2 + 20 + 75, cy]);
        n.property("Position").setValue([cx - w / 2 + 20 + 75, cy]);
        l.property("Position").setValue([cx - w / 2 + 190 + ls[0] / 2, cy]);
        chip.moveBefore(plate); n.moveBefore(chip); l.moveBefore(chip);
        var ctrl = GBA.ctrl(comp, [cx, cy], "ROW" + i);
        plate.parent = ctrl; chip.parent = ctrl; n.parent = ctrl; l.parent = ctrl;
        var f0 = i * 5, dir = i === 0 ? -1 : 1, p = [cx, cy];
        GBA.keys(ctrl.property("Position"), [f0, f0 + 7, D - 5, D], [[cx + dir * 900, cy], p, p, [cx - dir * 900, cy]], "easeOut");
        GBA.keys(n.property("Scale"), [f0 + 6, f0 + 9, f0 + 12], [[60, 60], [118, 118], [100, 100]], "easeOut");
    }
    return comp;
};

// ---------------------------------------------------------------------------------------------
// FollowerCommentCard: a REAL follower's comment (never invented) as the Budget Batao hook.
// fields: handle "@rahul.drives", text "6 lakh me family ke liye kaunsi car?", y
GBA.T.FollowerCommentCard = function (f, it) {
    var D = it.duration_frames || 90, comp = GBA.comp(it.name, D);
    var cx = BRAND.frame.w / 2, cy = f.y || 480;
    var h1 = GBA.text(comp, f.handle, "label_heavy", 40, "muted", {left: true});
    var body = GBA.text(comp, f.text, "caption", 56, "plate", {left: true});
    var bd = body.property("Source Text").value;            // wrap long comments
    var bs0 = GBA.size(body);
    if (bs0[0] > 680) { body.remove(); body = comp.layers.addBoxText([680, 300], f.text);
        var d2 = body.property("Source Text").value; d2.font = GBA.font("caption"); d2.fontSize = 56; d2.fillColor = GBA.col("plate");
        d2.applyFill = true; d2.justification = ParagraphJustification.LEFT_JUSTIFY; body.property("Source Text").setValue(d2); GBA.centerAnchor(body); }
    var bs = GBA.size(body), hs = GBA.size(h1), w = Math.max(bs[0], hs[0]) + 190, h = bs[1] + hs[1] + 90;
    var bub = GBA.box(comp, w, h, "text", 36, "bubble");
    bub.property("Position").setValue([cx, cy]); GBA.shadow(bub, 0.35);
    var av = comp.layers.addShape(); av.name = "avatar";
    var g = av.property("Contents").addProperty("ADBE Vector Group");
    g.property("Contents").addProperty("ADBE Vector Shape - Ellipse").property("Size").setValue([90, 90]);
    g.property("Contents").addProperty("ADBE Vector Graphic - Fill").property("Color").setValue(GBA.col("accent"));
    var ax = cx - w / 2 + 40 + 45, ay = cy - h / 2 + 40 + 45; av.property("Position").setValue([ax, ay]);
    var ini = GBA.text(comp, f.handle.replace("@", "").charAt(0).toUpperCase(), "display", 52, "plate"); ini.property("Position").setValue([ax, ay]);
    var tx = ax + 45 + 30;
    h1.property("Position").setValue([tx + hs[0] / 2, cy - h / 2 + 40 + hs[1] / 2]);
    body.property("Position").setValue([tx + bs[0] / 2, cy - h / 2 + 40 + hs[1] + 14 + bs[1] / 2]);
    bub.moveToEnd();
    var ctrl = GBA.ctrl(comp, [cx, cy]); GBA.parentAll(comp, ctrl); ctrl.property("Rotation").setValue(-2);
    GBA.keys(ctrl.property("Scale"), [0, 5, 8, D - 4, D], [[40, 40], [106, 106], [100, 100], [100, 100], [80, 80]], "easeOut");
    GBA.keys(ctrl.property("Opacity"), [0, 2, D - 4, D], [0, 100, 100, 0], "linear");
    return comp;
};

// ---------------------------------------------------------------------------------------------
// MagnifierCallout: ring on a reading (e.g. odometer / fuel gauge) + leader line + label pill.
// fields: x, y (centre of ring), r 110, label "38,420 KM", label_pos [x, y]
GBA.T.MagnifierCallout = function (f, it) {
    var D = it.duration_frames || 60, comp = GBA.comp(it.name, D);
    var r = f.r || 110, c = [f.x, f.y], lp = f.label_pos || [f.x, f.y - r - 170];
    var ring = comp.layers.addShape(); ring.name = "ring";
    var g = ring.property("Contents").addProperty("ADBE Vector Group");
    g.property("Contents").addProperty("ADBE Vector Shape - Ellipse").property("Size").setValue([2 * r, 2 * r]);
    var st = g.property("Contents").addProperty("ADBE Vector Graphic - Stroke");
    st.property("Color").setValue(GBA.col("accent")); st.property("Stroke Width").setValue(12);
    var trim = g.property("Contents").addProperty("ADBE Vector Filter - Trim");
    ring.property("Position").setValue(c); GBA.shadow(ring, 0.5);
    GBA.keys(trim.property("End"), [0, 9], [0, 100], "easeOut");
    var dx = lp[0] - c[0], dy = lp[1] - c[1], d = Math.sqrt(dx * dx + dy * dy);
    var ln = GBA.line(comp, [c[0] + dx / d * r, c[1] + dy / d * r], [lp[0] - dx / d * 40, lp[1] - dy / d * 40], 7, "accent", "leader");
    GBA.keys(ln.trimEnd, [7, 13], [0, 100], "easeOut");
    var t = GBA.text(comp, f.label, "display", 80, "text", {caps: true});
    var ts = GBA.size(t), bx = GBA.box(comp, ts[0] + 60, ts[1] + 34, "plate", 16, "label plate");
    var px = GBA.clampX(lp[0], (ts[0] + 60) / 2);
    bx.property("Position").setValue([px, lp[1]]); t.property("Position").setValue([px, lp[1]]); t.moveBefore(bx);
    var ctrl = GBA.ctrl(comp, [px, lp[1]], "LABEL"); bx.parent = ctrl; t.parent = ctrl;
    GBA.keys(ctrl.property("Scale"), [12, 16, 19], [[0, 0], [112, 112], [100, 100]], "easeOut");
    var all = [ring, ln, ctrl];
    for (var i = 0; i < all.length; i++) GBA.keys(all[i].property("Opacity"), [D - 5, D], [100, 0], "linear");
    return comp;
};

// ---------------------------------------------------------------------------------------------
// EndCardCTA: "COMMENT KARO / APNA BUDGET" + bouncing arrow + handle.  fields: line1, line2, handle
GBA.T.EndCardCTA = function (f, it) {
    var D = it.duration_frames || 90, comp = GBA.comp(it.name, D);
    var cx = BRAND.frame.w / 2, cy = f.y || 900;
    var l1 = GBA.text(comp, f.line1 || "COMMENT KARO", "label_heavy", 70, "text", {caps: true, tracking: 120});
    var l2 = GBA.fit(GBA.text(comp, f.line2 || "APNA BUDGET", "display", 150, "accent", {caps: true}), 760);
    var hd = GBA.text(comp, f.handle || BRAND.handle, "label", 44, "muted", {tracking: 60});
    var s1 = GBA.size(l1), s2 = GBA.size(l2), s3 = GBA.size(hd);
    var w = Math.max(s1[0], s2[0]) + 120, h = s1[1] + s2[1] + s3[1] + 220;
    var box = GBA.box(comp, w, h, "plate", 30, "plate"); box.property("Opacity").setValue(95); box.property("Position").setValue([cx, cy]);
    var top = cy - h / 2 + 50;
    l1.property("Position").setValue([cx, top + s1[1] / 2]);
    l2.property("Position").setValue([cx, top + s1[1] + 16 + s2[1] / 2]);
    var ay = top + s1[1] + s2[1] + 70;
    var arrow = GBA.line(comp, [cx, ay - 34], [cx, ay + 30], 14, "accent", "arrow");
    var head = comp.layers.addShape(); head.name = "arrowhead";
    var g = head.property("Contents").addProperty("ADBE Vector Group"), sh = new Shape();
    sh.vertices = [[-30, -18], [0, 14], [30, -18]]; sh.closed = false;
    g.property("Contents").addProperty("ADBE Vector Shape - Group").property("Path").setValue(sh);
    var hs = g.property("Contents").addProperty("ADBE Vector Graphic - Stroke");
    hs.property("Color").setValue(GBA.col("accent")); hs.property("Stroke Width").setValue(14); hs.property("Line Cap").setValue(2); hs.property("Line Join").setValue(2);
    head.property("Position").setValue([cx, ay + 24]);
    var an = GBA.ctrl(comp, [cx, ay], "ARROW"); arrow.parent = an; head.parent = an;
    an.property("Position").expression = "value + [0, Math.abs(Math.sin(time * 7)) * 22]";
    hd.property("Position").setValue([cx, cy + h / 2 - 40 - s3[1] / 2]);
    box.moveToEnd();
    var ctrl = GBA.ctrl(comp, [cx, cy]); GBA.parentAll(comp, ctrl); GBA.cardIO(ctrl, D, 120);
    return comp;
};

// ---------------------------------------------------------------------------------------------
// HoodCycle: a panel laid ON a surface in the shot (e.g. the bonnet) via Corner Pin. It shows a header, then cycles
// through items with a counter. fields: quad [[ULx,ULy],[URx,URy],[LRx,LRy],[LLx,LLy]] (comp px), header, items[],
// header_frames, item_frames.  Built flat in a precomp (Wp x Hp), then pinned in perspective.
GBA.T.HoodCycle = function (f, it) {
    var D = it.duration_frames || 120, comp = GBA.comp(it.name, D);
    var Wp = 1000, Hp = 200;
    var inner = app.project.items.addComp(it.name + "_panel", Wp, Hp, 1, D / BRAND.frame.fps, BRAND.frame.fps);
    var plate = GBA.box(inner, Wp - 8, Hp - 8, "plate", 26, "plate"); plate.property("Position").setValue([Wp / 2, Hp / 2]);
    plate.property("Opacity").setValue(90);
    var rim = GBA.box(inner, Wp - 20, Hp - 20, "accent", 20, "rim");
    rim.property("Contents").property(1).property("Contents").property(2).enabled = false;
    var rs = rim.property("Contents").property(1).property("Contents").addProperty("ADBE Vector Graphic - Stroke");
    rs.property("Color").setValue(GBA.col("accent")); rs.property("Stroke Width").setValue(6);
    rim.property("Position").setValue([Wp / 2, Hp / 2]);
    var hf = f.header_frames || 45, step = f.item_frames || 15;
    // header
    var h = GBA.fit(GBA.text(inner, f.header, "display", 104, "text", {caps: true}), Wp - 120);
    h.property("Position").setValue([Wp / 2, Hp / 2 + 4]); h.outPoint = GBA.F(hf);
    GBA.keys(h.property("Scale"), [0, 4, 7], [[70, 70], [106, 106], [100, 100]], "easeOut");
    // items, one at a time, each with an n/N chip
    var N = f.items.length;
    for (var i = 0; i < N; i++) {
        var f0 = hf + i * step, f1 = (i === N - 1) ? D : f0 + step;
        var chip = GBA.box(inner, 128, 96, "accent", 18, "chip " + i); chip.property("Position").setValue([96, Hp / 2]);
        var n = GBA.text(inner, (i + 1) + "/" + N, "display", 64, "plate"); n.property("Position").setValue([96, Hp / 2 + 2]);
        var t = GBA.fit(GBA.text(inner, f.items[i], "label_heavy", 92, "text", {caps: true, tracking: 20}), Wp - 250);
        t.property("Position").setValue([Wp / 2 + 66, Hp / 2 + 2]);
        var grp = [chip, n, t];
        for (var k = 0; k < grp.length; k++) {
            grp[k].inPoint = GBA.F(f0); grp[k].outPoint = GBA.F(f1);
            GBA.keys(grp[k].property("Scale"), [f0, f0 + 3, f0 + 5], [[80, 80], [106, 106], [100, 100]], "easeOut");
        }
        n.moveBefore(chip);
    }
    plate.moveToEnd();
    // pin the panel onto the surface
    var L = comp.layers.add(inner);
    L.property("Anchor Point").setValue([0, 0]); L.property("Position").setValue([0, 0]);
    var cp = L.property("Effects").addProperty("ADBE Corner Pin");
    var q = f.quad;
    cp.property("ADBE Corner Pin-0001").setValue(q[0]);   // upper left
    cp.property("ADBE Corner Pin-0002").setValue(q[1]);   // upper right
    cp.property("ADBE Corner Pin-0003").setValue(q[3]);   // lower left
    cp.property("ADBE Corner Pin-0004").setValue(q[2]);   // lower right
    GBA.keys(L.property("Opacity"), [0, 4, D - 4, D], [0, 100, 100, 0], "linear");
    return comp;
};

// ---------------------------------------------------------------------------------------------
// HandList: a header, then a numbered list whose rows FLY OUT of a point in the shot (the presenter's open hand) into
// stacked slots, and stay. fields: origin [x,y], x (left edge of rows), header_y, top (first row y), row_h, items[],
// header, items_frame (when the first item leaves the hand), stagger (frames between items).
GBA.T.HandList = function (f, it) {
    var D = it.duration_frames || 150, comp = GBA.comp(it.name, D);
    var x0 = f.x || 130, top = f.top || 680, rh = f.row_h || 62, o = f.origin, s0 = f.items_frame || 30, st = f.stagger || 7;
    // header
    if (f.header) {
        var ht = GBA.fit(GBA.text(comp, f.header, "label_heavy", 46, "plate", {caps: true, tracking: 120}), 560);
        var hs = GBA.size(ht), hp = GBA.box(comp, hs[0] + 44, hs[1] + 24, "accent", (hs[1] + 24) / 2, "header pill");
        var hx = x0 + (hs[0] + 44) / 2, hy = f.header_y || (top - 80);
        hp.property("Position").setValue([hx, hy]); ht.property("Position").setValue([hx, hy]); ht.moveBefore(hp);
        var hc = GBA.ctrl(comp, [hx, hy], "HEADER"); hp.parent = hc; ht.parent = hc;
        GBA.keys(hc.property("Scale"), [0, 4, 7], [[0, 0], [110, 110], [100, 100]], "easeOut");
        GBA.keys(hc.property("Opacity"), [D - 4, D], [100, 0], "linear");
    }
    // rows
    for (var i = 0; i < f.items.length; i++) {
        var y = top + i * rh, f0 = s0 + i * st;
        var t = GBA.fit(GBA.text(comp, f.items[i], "label_heavy", 46, "text", {caps: true, tracking: 40, left: true}), 420);
        var ts = GBA.size(t), w = ts[0] + 110, h = rh - 10;
        var plate = GBA.box(comp, w, h, "plate", 12, "row " + i); plate.property("Opacity").setValue(92);
        var chip = GBA.box(comp, 52, h - 12, "accent", 9, "chip " + i);
        var n = GBA.text(comp, String(i + 1), "display", 36, "plate");
        var cx = x0 + w / 2;
        plate.property("Position").setValue([cx, y]); chip.property("Position").setValue([x0 + 32, y]); n.property("Position").setValue([x0 + 32, y + 1]);
        t.property("Position").setValue([x0 + 70 + ts[0] / 2, y + 1]);
        chip.moveBefore(plate); n.moveBefore(chip); t.moveBefore(chip);
        var c = GBA.ctrl(comp, [cx, y], "ROW" + i);
        plate.parent = c; chip.parent = c; n.parent = c; t.parent = c;
        // fly from the hand to the slot: small → overshoot → settle
        GBA.keys(c.property("Position"), [f0, f0 + 7], [o, [cx, y]], "easeOut");
        GBA.keys(c.property("Scale"), [f0, f0 + 6, f0 + 9], [[15, 15], [106, 106], [100, 100]], "easeOut");
        GBA.keys(c.property("Opacity"), [f0, f0 + 2, D - 4, D], [0, 100, 100, 0], "linear");
    }
    return comp;
};

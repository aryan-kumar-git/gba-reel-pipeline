// GBA After Effects library: builds branded overlay comps and renders them as ProRes 4444 + alpha.
// It is loaded by scripts that gba_gfx.py generates. The globals BRAND and JOB are injected as JS literals.
// ExtendScript is ES3: no JSON, no let/const, no arrow functions.

var GBA = {};

GBA.hex = function (h) {
    h = h.replace("#", "");
    return [parseInt(h.substr(0, 2), 16) / 255, parseInt(h.substr(2, 2), 16) / 255, parseInt(h.substr(4, 2), 16) / 255];
};
GBA.col = function (role) { return GBA.hex(BRAND.colors[role] || role); };
GBA.font = function (role) { return BRAND.fonts[role].postscript; };
GBA.F = function (f) { return f / BRAND.frame.fps; };            // frames → seconds

GBA.comp = function (name, durFrames) {
    var fr = BRAND.frame;
    return app.project.items.addComp(name, fr.w, fr.h, 1, durFrames / fr.fps, fr.fps);
};

// ---- easing helpers ---------------------------------------------------------------------------
GBA.ease = function (prop, kind) {
    var n = prop.numKeys, i, e;
    for (i = 1; i <= n; i++) {
        if (kind === "linear") { prop.setInterpolationTypeAtKey(i, KeyframeInterpolationType.LINEAR); continue; }
        if (kind === "hold") { prop.setInterpolationTypeAtKey(i, KeyframeInterpolationType.HOLD); continue; }
        var dims = (prop.propertyValueType === PropertyValueType.TwoD || prop.propertyValueType === PropertyValueType.TwoD_SPATIAL) ? 2
                 : (prop.propertyValueType === PropertyValueType.ThreeD || prop.propertyValueType === PropertyValueType.ThreeD_SPATIAL) ? 3 : 1;
        if (prop.propertyValueType === PropertyValueType.TwoD_SPATIAL || prop.propertyValueType === PropertyValueType.ThreeD_SPATIAL) dims = 1;
        var inf = (kind === "easeIn") ? [80, 15] : (kind === "easeOut") ? [15, 85] : [60, 60];
        var arrIn = [], arrOut = [];
        for (e = 0; e < dims; e++) { arrIn.push(new KeyframeEase(0, inf[0])); arrOut.push(new KeyframeEase(0, inf[1])); }
        try { prop.setTemporalEaseAtKey(i, arrIn, arrOut); } catch (err) {}
    }
};
// keys: frames [], values [], ease: "easeOut" | "easeIn" | "ease" | "linear" | "hold"
GBA.keys = function (prop, frames, values, ease, offset) {
    offset = offset || 0;
    for (var i = 0; i < frames.length; i++) prop.setValueAtTime(GBA.F(frames[i] + offset), values[i]);
    GBA.ease(prop, ease || "easeOut");
};
GBA.pop = function (layer, f0, overshoot) {            // 0 → overshoot → 100 over 7 frames
    GBA.keys(layer.property("Scale"), [f0, f0 + 4, f0 + 7], [[0, 0], [overshoot || 112, overshoot || 112], [100, 100]], "easeOut");
};
GBA.fadeOut = function (layer, f1, len) {
    GBA.keys(layer.property("Opacity"), [f1 - (len || 4), f1], [100, 0], "easeIn");
};

// ---- primitives -------------------------------------------------------------------------------
GBA.text = function (comp, str, role, size, colorRole, opts) {
    opts = opts || {};
    var l = comp.layers.addText(opts.caps ? String(str).toUpperCase() : str);
    var p = l.property("Source Text"), d = p.value;
    d.resetCharStyle();
    d.font = GBA.font(role); d.fontSize = size;
    d.applyFill = true; d.fillColor = GBA.col(colorRole);
    d.applyStroke = !!opts.stroke;
    if (opts.stroke) { d.strokeColor = GBA.col(opts.stroke); d.strokeWidth = opts.strokeWidth || 8; d.strokeOverFill = false; }
    d.tracking = opts.tracking || 0;
    d.justification = opts.left ? ParagraphJustification.LEFT_JUSTIFY : ParagraphJustification.CENTER_JUSTIFY;
    p.setValue(d);
    GBA.centerAnchor(l);
    return l;
};
GBA.fit = function (l, maxW) {               // shrink a text layer so it is never wider than maxW
    var w = l.sourceRectAtTime(0, false).width;
    if (w > maxW) { var d = l.property("Source Text").value; d.fontSize = Math.floor(d.fontSize * maxW / w); l.property("Source Text").setValue(d); GBA.centerAnchor(l); }
    return l;
};
GBA.centerAnchor = function (l) {
    var r = l.sourceRectAtTime(0, false);
    l.property("Anchor Point").setValue([r.left + r.width / 2, r.top + r.height / 2]);
};
GBA.box = function (comp, w, h, colorRole, radius, name) {
    var l = comp.layers.addShape(); l.name = name || "box";
    var g = l.property("Contents").addProperty("ADBE Vector Group");
    var rect = g.property("Contents").addProperty("ADBE Vector Shape - Rect");
    rect.property("Size").setValue([w, h]);
    rect.property("Roundness").setValue(radius || 0);
    var fill = g.property("Contents").addProperty("ADBE Vector Graphic - Fill");
    fill.property("Color").setValue(GBA.col(colorRole));
    return l;
};
GBA.line = function (comp, p1, p2, width, colorRole, name) {
    var l = comp.layers.addShape(); l.name = name || "line";
    l.property("Anchor Point").setValue([0, 0]); l.property("Position").setValue([0, 0]);   // vertices = comp coordinates
    var g = l.property("Contents").addProperty("ADBE Vector Group");
    var path = g.property("Contents").addProperty("ADBE Vector Shape - Group");
    var s = new Shape(); s.vertices = [p1, p2]; s.closed = false;
    path.property("Path").setValue(s);
    var st = g.property("Contents").addProperty("ADBE Vector Graphic - Stroke");
    st.property("Color").setValue(GBA.col(colorRole)); st.property("Stroke Width").setValue(width);
    st.property("Line Cap").setValue(1);    // butt
    var trim = g.property("Contents").addProperty("ADBE Vector Filter - Trim");
    l.trimEnd = trim.property("End");
    return l;
};
GBA.shadow = function (layer, opacity) {
    var fx = layer.property("Effects").addProperty("ADBE Drop Shadow");
    fx.property("Shadow Color").setValue([0, 0, 0]);
    fx.property("Opacity").setValue(255 * (opacity || 0.45));
    fx.property("Distance").setValue(6); fx.property("Softness").setValue(18);
    fx.property("Direction").setValue(180);
};
GBA.motionBlur = function (comp) {
    comp.motionBlur = true; comp.shutterAngle = 180;
    for (var i = 1; i <= comp.numLayers; i++) comp.layer(i).motionBlur = true;
};

// ---- captions: Roman-Hinglish word-pop ----------------------------------------------------------
// chunks: [{s, e, words:[{w, s, e}], hi:[indices of key words → accent fill all chunk long]}], times in seconds
GBA.captions = function (comp, chunks, opts) {
    opts = opts || {};
    var y = opts.y || 1290, size = opts.size || 92;
    for (var c = 0; c < chunks.length; c++) {
        var ch = chunks[c], txt = [];
        for (var k = 0; k < ch.words.length; k++) txt.push(ch.words[k].w);
        var l = GBA.text(comp, txt.join(" "), "caption", size, "text", {stroke: "plate", strokeWidth: 10, caps: true});
        l.name = "cap " + c;
        var maxW = opts.max_w || 860, cw = l.sourceRectAtTime(0, false).width;     // shrink-to-fit long chunks
        if (cw > maxW) { var dd = l.property("Source Text").value; dd.fontSize = Math.floor(size * maxW / cw); l.property("Source Text").setValue(dd); GBA.centerAnchor(l); }
        l.property("Position").setValue([BRAND.frame.w / 2, y]);
        l.inPoint = ch.s; l.outPoint = ch.e;
        // entrance pop
        GBA.keys(l.property("Scale"), [0, 3, 5], [[82, 82], [106, 106], [100, 100]], "easeOut", Math.round(ch.s * BRAND.frame.fps));
        // active-word highlight: an animator whose range follows the spoken word
        var an = l.property("Text").property("Animators").addProperty("ADBE Text Animator");
        an.name = "active word";
        an.property("Properties").addProperty("ADBE Text Fill Color").setValue(GBA.col("accent"));
        an.property("Properties").addProperty("ADBE Text Scale 3D").setValue([108, 108, 100]);
        var sel = an.property("Selectors").addProperty("ADBE Text Selector");
        var adv = sel.property("Advanced");
        adv.property("Units").setValue(2);       // Index
        adv.property("Based On").setValue(3);    // Words
        adv.property("Shape").setValue(1);       // Square
        var st = sel.property("ADBE Text Index Start"), en = sel.property("ADBE Text Index End");
        for (k = 0; k < ch.words.length; k++) {
            st.setValueAtTime(ch.words[k].s, k); en.setValueAtTime(ch.words[k].s, k + 1);
        }
        GBA.ease(st, "hold"); GBA.ease(en, "hold");
        // key words (numbers/specs) stay accent for the whole chunk
        if (ch.hi && ch.hi.length) {
            for (k = 0; k < ch.hi.length; k++) {
                var an2 = l.property("Text").property("Animators").addProperty("ADBE Text Animator");
                an2.property("Properties").addProperty("ADBE Text Fill Color").setValue(GBA.col("accent"));
                var s2 = an2.property("Selectors").addProperty("ADBE Text Selector");
                s2.property("Advanced").property("Units").setValue(2);
                s2.property("Advanced").property("Based On").setValue(3);
                s2.property("ADBE Text Index Start").setValue(ch.hi[k]); s2.property("ADBE Text Index End").setValue(ch.hi[k] + 1);
            }
        }
    }
};

// ---- render -----------------------------------------------------------------------------------
GBA.render = function (comp, path) {
    var rq = app.project.renderQueue.items.add(comp);
    rq.outputModule(1).applyTemplate("High Quality with Alpha");
    rq.outputModule(1).file = new File(path);
    return rq;
};

GBA.run = function () {
    var log = new File(JOB.log); log.encoding = "UTF-8"; log.open("w");
    try {
        app.beginSuppressDialogs();
        app.newProject();
        app.project.bitsPerChannel = 8;
        for (var i = 0; i < JOB.items.length; i++) {
            var it = JOB.items[i];
            var fn = GBA.T[it.template];
            if (!fn) { log.write("SKIP unknown template " + it.template + "\n"); continue; }
            var comp = fn(it.fields || {}, it);
            GBA.motionBlur(comp);
            GBA.render(comp, it.out);
        }
        app.project.renderQueue.render();
        for (i = 0; i < JOB.items.length; i++) log.write((new File(JOB.items[i].out).exists ? "OK " : "MISSING ") + JOB.items[i].out + "\n");
        if (JOB.save_aep) app.project.save(new File(JOB.save_aep));
        app.project.close(CloseOptions.DO_NOT_SAVE_CHANGES);
        app.endSuppressDialogs(false);
    } catch (e) { log.write("ERR " + e.toString() + " line " + e.line + "\n"); }
    log.close();
};

// Template registry: each template takes (fields, item) and returns a comp. Templates live in gba_templates.jsx.
GBA.T = {};
GBA.T.Captions = function (f, it) {
    var comp = GBA.comp(it.name || "Captions", it.duration_frames);
    GBA.captions(comp, f.chunks, f);
    return comp;
};

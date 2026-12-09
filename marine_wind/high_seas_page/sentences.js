/* High Seas Draft, Sentences tab: the draft's wind and seas areas as loose sentences, which the
   forecaster places under a low (or on their own); this file turns the placements into product
   text with the writer's rules (marine_wind/hsf/writer.py: time_text, motion, warning = top of
   the wind range, lines of 64). Pure functions, browser (window.HSSentences) and node. ES2020. */
(function (root) {
  "use strict";
  var WIDTH = 64;   // the OPC send page re-breaks longer lines
  var R_NM = 3440.065;
  var DIR8 = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];

  function lonTxt(x) {   // writer.lon_txt: rounded first, 180 reads 180W
    x = ((Math.round(x) % 360) + 360) % 360;
    if (x === 180) return "180W";
    return x < 180 ? x + "E" : (360 - x) + "W";
  }
  function llTxt(lat, lon) { return Math.round(lat) + "N" + lonTxt(lon); }
  function lowName(l) { return "LOW " + llTxt(l.lat, l.lon) + " " + l.mb + " MB"; }
  function dist(la1, lo1, la2, lo2) {
    var r = Math.PI / 180, p1 = la1 * r, p2 = la2 * r, dl = (lo2 - lo1) * r;
    var a = Math.pow(Math.sin((p2 - p1) / 2), 2) + Math.cos(p1) * Math.cos(p2) * Math.pow(Math.sin(dl / 2), 2);
    return 2 * R_NM * Math.asin(Math.sqrt(Math.min(1, a)));
  }
  function bearing(la1, lo1, la2, lo2) {
    var r = Math.PI / 180, p1 = la1 * r, p2 = la2 * r, dl = (lo2 - lo1) * r;
    var y = Math.sin(dl) * Math.cos(p2), x = Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl);
    return (Math.atan2(y, x) / r + 360) % 360;
  }
  // writer.motion: from this point to the track's next one
  function motion(a, b) {
    if (!b) return "STATIONARY";
    var kt = dist(a.lat, a.lon, b.lat, b.lon) / Math.max(1, b.hour - a.hour);
    if (kt < 3) return "NEARLY STATIONARY";
    return "MOVING " + DIR8[Math.floor((bearing(a.lat, a.lon, b.lat, b.lon) + 22.5) / 45) % 8] + " " + (5 * Math.round(kt / 5) || 5) + " KT";
  }
  function num(v) { return String(+(+v).toFixed(1)); }
  // greedy fill to 64 characters, as the draft and the send page do
  function wrap(text, width) {
    width = width || WIDTH;
    var out = [], line = "";
    text.replace(/\s+/g, " ").trim().split(" ").forEach(function (w) {
      if (!line) line = w;
      else if (line.length + 1 + w.length <= width) line += " " + w;
      else { out.push(line); line = w; }
    });
    if (line) out.push(line);
    return out.join("\n");
  }
  // the level a wind range names: its top (Jason: warning = top of range)
  function level(top) { return top >= 64 ? 64 : top >= 48 ? 48 : top >= 34 ? 34 : 0; }
  var HEADER = { 64: "...HURRICANE FORCE WIND WARNING...", 48: "...STORM WARNING...", 34: "...GALE WARNING..." };

  // one area as a sentence of its own: "FROM ... WINDS 40 TO 55 KT. SEAS 6.5 TO 11 M."
  function sentence(a) {
    return a.text + " " + windTxt(a.wind) + seasTxt(a.seas, a.near);
  }
  function windTxt(w) { return w[0] ? "WINDS " + w[0] + " TO " + w[1] + " KT." : "WINDS TO " + w[1] + " KT."; }
  // writer.fmt_seas: where the seas peak is named when the high is more than double the low
  function seasTxt(s, near) {
    if (!s) return "";
    if (s[0] == null) return " SEAS TO " + num(s[1]) + " M.";
    return " SEAS " + num(s[0]) + " TO " + num(s[1]) + " M" + (near && s[1] > 2 * s[0] ? "...HIGHEST NEAR " + near : "") + ".";
  }
  // writer.time_text's body: strongest first; areas with one wind range share a sentence
  // ("...AND"); the last group ELSEWHERE, any between ALSO
  function body(areas) {
    var list = areas.slice().sort(function (x, y) { return y.wind[1] - x.wind[1] || y.wind[0] - x.wind[0]; });
    var groups = [];
    list.forEach(function (a) {
      var g = groups[groups.length - 1];
      if (g && g[0].wind[0] === a.wind[0] && g[0].wind[1] === a.wind[1]) g.push(a); else groups.push([a]);
    });
    return groups.map(function (g, i) {
      var pre = i === 0 ? "" : i === groups.length - 1 ? "ELSEWHERE " : "ALSO ";
      var ss = g.map(function (a) { return a.seas; }).filter(Boolean), seas = null;
      if (ss.length) seas = [ss.some(function (s) { return s[0] == null; }) ? null : Math.min.apply(null, ss.map(function (s) { return s[0]; })),
                             Math.max.apply(null, ss.map(function (s) { return s[1]; }))];
      var top = g.filter(function (a) { return a.near && a.seas; }).sort(function (x, y) { return y.seas[1] - x.seas[1]; })[0];
      return pre + g.map(function (a) { return a.text; }).join("...AND ") + " " + windTxt(g[0].wind) + seasTxt(seas, top && top.near);
    }).join(" ");
  }

  // the storms: each low of the draft joined to its track (a low not on a track is a storm of its own)
  function storms(doc) {
    var key = function (h, la, lo) { return h + ":" + Math.round(la) + "," + ((Math.round(lo) % 360) + 360) % 360; };
    var onTrack = {};
    (doc.tracks || []).forEach(function (t, k) { t.points.forEach(function (p) { onTrack[key(p.hour, p.lat, p.lon)] = k; }); });
    return (doc.lows || []).map(function (l, i) {
      var k = onTrack[key(l.hour, l.lat, l.lon)];
      return { i: i, low: l, storm: k === undefined ? "low" + i : "t" + k, track: k === undefined ? null : doc.tracks[k] };
    });
  }
  // where the draft itself put each area: the low named on the area's forecast-time line, or
  // "alone"; -> {areaIndex: lowIndex | "alone"}
  function draftPlacement(doc) {
    // paragraph by paragraph, line by line (a line = one forecast time); an area goes to the low
    // its line names, or, on a line with no low, to the paragraph ("p3": the storm whose low the
    // paragraph names, else a paragraph of lines with no low)
    var out = {}, lines = [];
    doc.text.split(/\n\n/).forEach(function (para, P) {
      para.replace(/\s+/g, " ").trim().split(/ (?=\.\d+ HOUR FORECAST )/).forEach(function (L) {
        var h = /^\.(\d+) HOUR FORECAST /.exec(L);
        lines.push({ P: P, hour: h ? +h[1] : 0, text: L, used: {} });
      });
    });
    doc.areas.forEach(function (a, i) {
      for (var j = 0; j < lines.length; j++) {
        var L = lines[j];
        if (L.hour !== a.hour || L.used[a.text] || L.text.indexOf(a.text + " ") < 0) continue;
        L.used[a.text] = 1;
        var m = /(\d+)N(\d+)([EW]) (\d+) MB/.exec(L.text.split(/ (?:FROM|WITHIN) /)[0]);
        if (!m) { out[i] = "p" + L.P; return; }
        var la = +m[1], lo = m[3] === "W" ? 360 - +m[2] : +m[2];
        var k = (doc.lows || []).findIndex(function (l) {
          return l.hour === a.hour && Math.round(l.lat) === la && ((Math.round(l.lon) % 360) + 360) % 360 === lo % 360;
        });
        out[i] = k < 0 ? "p" + L.P : k;
        return;
      }
    });
    return out;
  }
  function lowKey(h, la, lo) { return h + ":" + Math.round(la) + "," + ((Math.round(lo) % 360) + 360) % 360; }
  // what the draft itself says that the grids alone do not carry: each low's head as written
  // ("COMPLEX LOW WITH MAIN CENTER 56N158W 979 MB MOVING N 20 KT", "LOW W OF AREA 48N170E 980 MB")
  // and where each area's seas peak ("...HIGHEST NEAR 55N167W")
  function draftFacts(doc) {
    var flat = doc.text.replace(/\s+/g, " "), heads = {}, near = {};
    var re = /(?:^| )\.(?:(\d+) HOUR FORECAST )?((?:NEW )?(?:COMPLEX )?LOW(?: WITH MAIN CENTER)?(?: [NSEW]+ OF AREA)? (\d+)N(\d+)([EW]) (\d+) MB(?: (?:MOVING [NSEW]+ \d+ KT|NEARLY STATIONARY|STATIONARY))?)\./g, m;
    while ((m = re.exec(flat))) {
      var k = lowKey(+(m[1] || 0), +m[3], m[5] === "W" ? 360 - +m[4] : +m[4]);
      if (!heads[k]) heads[k] = m[2];
    }
    doc.areas.forEach(function (a, i) {
      var at = flat.indexOf(a.text + " "), tail = at < 0 ? "" : flat.slice(at, at + a.text.length + 400);
      var n = /^.*? WINDS [^.]*KT\. SEAS [\d.]+ TO [\d.]+ M\.\.\.HIGHEST NEAR (\d+N\d+[EW])\./.exec(tail);
      if (n && !/ KT\. SEAS [^.]*M\.(?! ?\.\.HIGHEST).* KT\. SEAS/.test(tail.slice(0, n.index + n[0].length))) near[i] = n[1];
    });
    // each paragraph's closing line ("24 HOUR FORECAST CONDITIONS DIMINISHED.", "...LOW ABSORBED BY
    // LOW 33N116W DESCRIBED ABOVE.", "...LOW DISSIPATED."), kept with the paragraph's lows and areas
    var close = { low: {}, area: {} }, paraLows = {};
    doc.text.split(/\n\n/).forEach(function (p, P) {
      var fl = p.replace(/\s+/g, " "), r3 = /(?:^| )\.(?:(\d+) HOUR FORECAST )?(?:NEW )?(?:COMPLEX )?LOW(?: WITH MAIN CENTER)?(?: [NSEW]+ OF AREA)? (\d+)N(\d+)([EW]) \d+ MB/g, m3;
      while ((m3 = r3.exec(fl))) (paraLows[P] = paraLows[P] || []).push(lowKey(+(m3[1] || 0), +m3[2], m3[4] === "W" ? 360 - +m3[3] : +m3[3]));
      var f = p.replace(/\s+/g, " ").trim(), ls = f.split(/ (?=\.\d+ HOUR FORECAST )/), last = ls[ls.length - 1];
      var c = /^\.(\d+) HOUR FORECAST (?!.* KT\.)(.*(?:DIMINISHED|ABSORBED|DISSIPATED|INLAND|MOVED|WEAKENED).*)$/.exec(last);
      if (!c || ls.length < 2) return;
      var rec = { hour: +c[1], text: last };
      var lr = /(?:^| )\.(?:(\d+) HOUR FORECAST )?(?:NEW )?(?:COMPLEX )?LOW(?: WITH MAIN CENTER)?(?: [NSEW]+ OF AREA)? (\d+)N(\d+)([EW]) \d+ MB/g, m2;
      while ((m2 = lr.exec(f))) close.low[lowKey(+(m2[1] || 0), +m2[2], m2[4] === "W" ? 360 - +m2[3] : +m2[3])] = rec;
      doc.areas.forEach(function (a, i) { if (f.indexOf(a.text + " ") >= 0) close.area[i] = rec; });
      close["p" + P] = rec;
    });
    var paraOf = {};
    Object.keys(paraLows).forEach(function (P) { paraLows[P].forEach(function (k) { if (paraOf[k] === undefined) paraOf[k] = +P; }); });
    return { heads: heads, near: near, close: close, paraLows: paraLows, paraOf: paraOf };
  }
  // an area's middle (mean of its outline's corners)
  function middle(a) {
    var r = a.rings[0], x = 0, y = 0;
    r.forEach(function (p) { x += p[0]; y += p[1]; });
    return [y / r.length, x / r.length];
  }
  function distTo(a, l) { if (!a.rings.length) return 0; var m = middle(a); return dist(m[0], m[1], l.lat, l.lon); }
  // the nearest low at the area's own time, by distance from the area's middle (skip: lows
  // the forecaster removed)
  function nearest(doc, a, skip) {
    if (!a.rings.length) return null;
    var m = middle(a), y = m[0], x = m[1];
    var best = null;
    (doc.lows || []).forEach(function (l, k) {
      if (l.hour !== a.hour || (skip && skip[k])) return;
      var d = dist(y, x, l.lat, l.lon);
      if (!best || d < best.nm) best = { k: k, nm: d };
    });
    return best;
  }

  // the draft's fog and spray paragraphs, kept as they are; heavy spray sits with the warnings
  function hazardParas(text) {
    return text.split(/\n\n/).map(function (p) { return p.replace(/\s+$/, ""); }).filter(function (p) {
      return /^(?:\.\.\.HEAVY FREEZING SPRAY WARNING\.\.\.\s*)?\.(?:\d+ HOUR FORECAST )?(?:DENSE FOG|(?:LIGHT|MODERATE|HEAVY)[A-Z ]*FREEZING SPRAY)/.test(p.replace(/\s+/g, " "));
    });
  }

  // the product from the placements {areaIndex: lowIndex | "alone"}; areas not placed are left out
  function build(doc, placed) {
    var S = storms(doc), byStorm = {}, order = [], F = draftFacts(doc);
    function add(sk, hour, low, area, close) {
      if (!byStorm[sk]) { byStorm[sk] = { key: sk, hours: {}, close: null, start: low && low.track ? low.track.points[0].hour : hour }; order.push(sk); }
      if (close && !byStorm[sk].close) byStorm[sk].close = close;
      // the draft's own paragraph order breaks ties
      var dp = low ? F.paraOf[lowKey(low.low.hour, low.low.lat, low.low.lon)] : /^grpp/.test(sk) ? +sk.slice(4) : undefined;
      if (dp !== undefined) byStorm[sk].dp = Math.min(byStorm[sk].dp === undefined ? 1e9 : byStorm[sk].dp, dp);
      var h = byStorm[sk].hours[hour] || (byStorm[sk].hours[hour] = { low: low, areas: [] });
      h.areas.push(area);
    }
    doc.areas.forEach(function (a, i) {
      var p = placed[i];
      if (p === undefined || p === null) return;
      if (F.near[i]) a = Object.assign({}, a, { near: F.near[i] });
      if (typeof p === "string" && p[0] === "p") {   // a line with no low inside a draft paragraph
        var keys = F.paraLows[p.slice(1)] || [], s_ = S.filter(function (x) { return keys.indexOf(lowKey(x.low.hour, x.low.lat, x.low.lon)) >= 0; })[0];
        if (s_) add(s_.storm, a.hour, null, a, null); else add("grp" + p, a.hour, null, a, F.close[p]);
      } else if (p === "alone") add("alone" + i, a.hour, null, a, F.close.area[i]);   // an area on its own is a paragraph of its own
      else if (S[p]) add(S[p].storm, a.hour, S[p], a, F.close.low[lowKey(S[p].low.hour, S[p].low.lat, S[p].low.lon)]);
    });
    var paras = order.map(function (sk) {
      var st = byStorm[sk], hrs = Object.keys(st.hours).map(Number).sort(function (x, y) { return x - y; }), top = 0;
      var lines = hrs.map(function (h, n) {
        var e = st.hours[h], head = h ? h + " HOUR FORECAST " : "";
        e.areas.forEach(function (a) { top = Math.max(top, a.wind[1]); });
        if (!e.low) return "." + head + body(e.areas);
        var l = e.low.low, tr = e.low.track, said = F.heads[lowKey(h, l.lat, l.lon)], lowTxt = said || lowName(l);
        if (n > 0) lowTxt = lowTxt.replace(/^NEW /, "");
        else if (tr && h > 0 && tr.points[0].hour === h && !/^NEW /.test(lowTxt)) lowTxt = "NEW " + lowTxt;
        if (!h && !said) {
          var pts = tr ? tr.points : [], at = pts.findIndex(function (p) { return p.hour === h; });
          lowTxt += " " + motion(l, at >= 0 ? pts[at + 1] : null);
        }
        return "." + head + lowTxt + ". " + body(e.areas);
      });
      // the draft's closing line for this storm, when it comes after the last time placed
      if (st.close && st.close.hour > hrs[hrs.length - 1]) lines.push(st.close.text);
      var lv = level(top), first = Math.min(st.start, hrs[0]);
      var txt = lines.map(function (x) { return wrap(x); }).join("\n");
      return { level: lv, first: first, dp: st.dp === undefined ? 1e9 : st.dp, text: lv ? HEADER[lv] + "\n" + txt : txt };
    });
    var warn = paras.filter(function (p) { return p.level; }).sort(function (x, y) { return y.level - x.level || x.first - y.first || x.dp - y.dp; });
    var syn = paras.filter(function (p) { return !p.level; }).sort(function (x, y) { return x.first - y.first || x.dp - y.dp; });
    var haz = hazardParas(doc.text), hvy = haz.filter(function (p) { return /^\.\.\.HEAVY/.test(p); });
    var head = doc.text.split(/\n\n/)[0].replace(/\s+$/, "");
    var out = [head, ".WARNINGS."].concat(warn.map(function (p) { return p.text; }), hvy);
    if (!warn.length && !hvy.length) out.push("NONE.");   // build_hsf.py's empty section
    var rest = syn.map(function (p) { return p.text; }).concat(haz.filter(function (p) { return hvy.indexOf(p) < 0; }));
    out = out.concat([".SYNOPSIS AND FORECAST."], rest.length ? rest : ["NONE."]);
    return out.join("\n\n") + "\n";
  }

  var api = { lonTxt: lonTxt, llTxt: llTxt, lowName: lowName, dist: dist, motion: motion, wrap: wrap, level: level,
              sentence: sentence, distTo: distTo, body: body, storms: storms, nearest: nearest, draftPlacement: draftPlacement,
              hazardParas: hazardParas, draftFacts: draftFacts, build: build };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.HSSentences = api;
})(typeof window !== "undefined" ? window : this);

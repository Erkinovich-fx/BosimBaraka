/* ============ Bosim Baraka: yuklanish qo'zichog'i + "baa" ovozi ============
   Lamb.html(matn)   — yugurayotgan oq qo'zichoq HTML'i
   Lamb.baa()        — "baa" ovozi (4 soniyada ko'pi bilan 1 marta)
   Lamb.hold(t0, ms) — qo'zichoq ko'rinib ulgurishi uchun minimal kutish
   Lamb.setMuted(b), Lamb.muted(), Lamb.setSoundUrl(url) — haqiqiy yozuv bo'lsa, o'shani ijro etadi */
(function () {
  "use strict";
  var KEY = "bb_sound";
  var ctx = null, last = 0, soundUrl = null, audioEl = null;

  var O = "#DDD6C6", W = "#FFFFFF";
  var wool = [[36, 52, 13], [48, 44, 15], [64, 40, 16], [80, 44, 15], [90, 54, 12], [44, 62, 12], [60, 64, 13], [76, 62, 12], [30, 60, 9], [92, 44, 10]];
  var tuft = [[98, 29, 7], [106, 27, 7], [113, 31, 5]];
  function circles(list, grow, fill) {
    return list.map(function (c) { return '<circle cx="' + c[0] + '" cy="' + c[1] + '" r="' + (c[2] + grow) + '" fill="' + fill + '"/>'; }).join("");
  }
  function leg(x, cls, color) {
    return '<g class="leg ' + cls + '"><rect x="' + x + '" y="60" width="6" height="28" rx="3" fill="' + color + '"/>' +
      '<rect x="' + (x - 0.5) + '" y="84" width="7" height="5" rx="2" fill="#262624"/></g>';
  }
  var SVG =
    '<svg class="lamb" viewBox="0 0 140 100" aria-hidden="true">' +
      '<ellipse class="shadow" cx="62" cy="95" rx="36" ry="4" fill="#000" opacity=".15"/>' +
      '<circle class="dust" cx="16" cy="88" r="4" fill="#D9D0BC"/><circle class="dust" cx="24" cy="91" r="3" fill="#D9D0BC"/>' +
      leg(38, "leg-a", "#5B5A56") + leg(84, "leg-a", "#5B5A56") +
      '<g class="bob">' +
        '<g class="tail">' + circles([[22, 50, 7]], 2.5, O) + circles([[22, 50, 7]], 0, W) + '</g>' +
        circles(wool, 2.5, O) + circles(wool, 0, W) +
        '<ellipse cx="104" cy="41" rx="14" ry="12" fill="#FFF6EA" stroke="' + O + '" stroke-width="2"/>' +
        circles(tuft, 2.5, O) + circles(tuft, 0, W) +
        '<g class="ear"><ellipse cx="93" cy="42" rx="9" ry="4.5" fill="#F5E6D6" stroke="' + O + '" stroke-width="1.5" transform="rotate(-20 93 42)"/>' +
          '<ellipse cx="92" cy="42" rx="5" ry="2.2" fill="#F3B5AE" transform="rotate(-20 92 42)"/></g>' +
        '<circle cx="110" cy="47" r="3.2" fill="#F7C1BA" opacity=".7"/>' +
        '<circle cx="108" cy="38" r="2.4" fill="#1F1F1F"/><circle cx="108.8" cy="37.2" r=".8" fill="#fff"/>' +
        '<ellipse cx="117" cy="44" rx="3" ry="2.2" fill="#EFA3A0"/>' +
        '<path d="M113.5 48.5q2 2 4.5 0" stroke="#C98585" stroke-width="1.4" fill="none" stroke-linecap="round"/>' +
      '</g>' +
      leg(48, "leg-b", "#3E3E3B") + leg(74, "leg-b", "#3E3E3B") +
    '</svg>';

  function html(text) {
    return '<div class="lamb-loader" role="status" aria-live="polite">' +
      '<div class="lamb-track"><div class="lamb-ground"></div><i class="lamb-grass"></i><i class="lamb-grass" style="animation-delay:-1.4s"></i>' +
      '<div class="lamb-runner">' + SVG + '<span class="lamb-baa">Baa!</span></div></div>' +
      '<div class="lamb-text">' + (text || "Yuklanmoqda...") + '</div></div>';
  }

  function muted() { try { return localStorage.getItem(KEY) === "off"; } catch (e) { return false; } }
  function setMuted(m) { try { localStorage.setItem(KEY, m ? "off" : "on"); } catch (e) { /* */ } }

  function getCtx() {
    if (!ctx) {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      try { ctx = new AC(); } catch (e) { return null; }
    }
    return ctx;
  }
  // Brauzerlar ovozni faqat foydalanuvchi bosgandan keyin ruxsat beradi
  function unlock() { var c = getCtx(); if (c && c.state === "suspended") c.resume(); }
  ["pointerdown", "touchstart", "keydown"].forEach(function (e) { addEventListener(e, unlock, { passive: true }); });

  /** "Baa-a-a" ni sintez qiladi: arra to'lqin + tez titroq (qo'y ovozining "a-a-a" si) + og'iz formantlari. */
  function synth(c, dest, t) {
    var dur = 0.95;
    var out = c.createGain();
    out.connect(dest);
    out.gain.setValueAtTime(0.0001, t);
    out.gain.exponentialRampToValueAtTime(0.9, t + 0.05);
    out.gain.setValueAtTime(0.85, t + 0.55);
    out.gain.exponentialRampToValueAtTime(0.0001, t + dur);

    var osc = c.createOscillator();
    osc.type = "sawtooth";
    osc.frequency.setValueAtTime(430, t);
    osc.frequency.linearRampToValueAtTime(565, t + 0.12);
    osc.frequency.linearRampToValueAtTime(525, t + 0.6);
    osc.frequency.linearRampToValueAtTime(430, t + dur);

    // titroq: amplituda va balandlik birga tebranadi
    var lfo = c.createOscillator();
    lfo.frequency.setValueAtTime(18, t);
    lfo.frequency.linearRampToValueAtTime(24, t + dur);
    var trem = c.createGain(); trem.gain.value = 0.55;
    var depth = c.createGain(); depth.gain.value = 0.45;
    var vib = c.createGain(); vib.gain.value = 14;
    lfo.connect(depth); depth.connect(trem.gain);
    lfo.connect(vib); vib.connect(osc.frequency);

    // og'iz formantlari ("a" tovushi)
    var f1 = c.createBiquadFilter(); f1.type = "bandpass"; f1.frequency.value = 950; f1.Q.value = 3.5;
    var f2 = c.createBiquadFilter(); f2.type = "bandpass"; f2.frequency.value = 2300; f2.Q.value = 5;
    var f2g = c.createGain(); f2g.gain.value = 0.55;
    var lp = c.createBiquadFilter(); lp.type = "lowpass";
    lp.frequency.setValueAtTime(320, t);                         // "b" — lablar yopiq
    lp.frequency.exponentialRampToValueAtTime(4200, t + 0.09);   // "aa" — og'iz ochiladi
    var boost = c.createGain(); boost.gain.value = 2.2;

    osc.connect(trem);
    trem.connect(f1); trem.connect(f2); f2.connect(f2g);
    f1.connect(lp); f2g.connect(lp); lp.connect(boost); boost.connect(out);

    // nafas shovqini
    var len = Math.floor(c.sampleRate * dur);
    var buf = c.createBuffer(1, len, c.sampleRate), d = buf.getChannelData(0);
    for (var i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    var noise = c.createBufferSource(); noise.buffer = buf;
    var nf = c.createBiquadFilter(); nf.type = "bandpass"; nf.frequency.value = 1800; nf.Q.value = 0.9;
    var ng = c.createGain(); ng.gain.value = 0.07;
    noise.connect(nf); nf.connect(ng); ng.connect(trem);

    [osc, lfo, noise].forEach(function (n) { n.start(t); n.stop(t + dur + 0.05); });
    return dur;
  }

  function baa(force) {
    if (muted()) return;
    var now = Date.now();
    if (!force && now - last < 4000) return;
    last = now;
    if (soundUrl) {
      try {
        audioEl = audioEl || new Audio(soundUrl);
        audioEl.currentTime = 0;
        var p = audioEl.play();
        if (p && p.catch) p.catch(function () { });
        return;
      } catch (e) { /* sintezga o'tamiz */ }
    }
    var c = getCtx();
    if (!c) return;
    if (c.state === "suspended") c.resume();
    try { synth(c, c.destination, c.currentTime + 0.02); } catch (e) { /* */ }
  }

  function hold(t0, ms) {
    var left = (ms || 650) - (performance.now() - t0);
    return left > 0 ? new Promise(function (r) { setTimeout(r, left); }) : Promise.resolve();
  }

  window.Lamb = {
    html: html, baa: baa, hold: hold, muted: muted, setMuted: setMuted, synth: synth,
    setSoundUrl: function (u) { soundUrl = u || null; audioEl = null; },
  };
})();

/* Shared lesson engine (Alpine.js components). A lesson page defines, before this file:
     window.LESSON     the lesson's JSON (content/<course>/<strand>/<slug>.json)
     window.MEDIA_BASE where the audio lives online (site.json: media_base)
     window.ROOT       relative path back to the site root ("../../")
   Audio wire: MEDIA_BASE + LESSON.aud_dir + NN + "." + LESSON.aud_ext   (01.mp3, 02.mp3 ...)
   While aud_ext is "mp3?v=pending" (or aud_dir is empty) the Play buttons are greyed out.
   Offline single-file builds define EMBED = { "<url>": dataURI } (tools/offline.py). */
(function () {
  const L = window.LESSON || {}, BASE = window.MEDIA_BASE || "", ROOT = window.ROOT || "";
  const pad = (n) => String(n).padStart(2, "0");
  const media = (u) => (typeof EMBED !== "undefined" && EMBED[u]) || u;
  /* Alternative wire: one recording for the whole text. LESSON.audio_file is its path under MEDIA_BASE,
     and each sentence has "t": [start, end] in seconds. Nothing is cut or re-encoded. */
  /* "audio_ver" is that recording's version tag (set by `audio.py upload`): a new take keeps its file name and
     gets a new tag, so browsers and the CDN fetch it instead of replaying a saved copy. It covers the glossary clips too. */
  const VER = L.audio_ver ? "?v=" + L.audio_ver : "";
  const FILE = L.audio_file ? media((/^https?:/.test(L.audio_file) ? "" : BASE) + L.audio_file + VER) : "";
  const SEG = {};
  (L.paragraphs || []).flat().forEach((s) => { if (s.t) SEG[s.n] = s.t; });
  /* Shadowing chunks taken from a longer clip: a chunk with "clip" plays clip NN = that number (not its own),
     and with "t": [start, end] only that part of it. `tools/audio.py chunks <lesson>` writes the "t" values. */
  const CH = {}, clipEls = {};
  (L.chunks || []).forEach((c) => { if (c.clip) CH[c.n] = c; });
  let fileEl = null, tick = null, wordEl = null;
  const getFile = () => fileEl || (fileEl = new Audio(FILE));
  /* glossary clips are named by word (ambre.mp3), in LESSON.glossary_dir */
  const wordUrl = (name) => media(BASE + (L.glossary_dir || "") + (name.includes(".") ? name : name + ".mp3") + VER);
  function playWord(name) { stop(); if (wordEl) { wordEl.onended = null; wordEl.pause(); } wordEl = new Audio(wordUrl(name)); wordEl.play().catch(() => {}); return wordEl; }
  const pending = !FILE && (!L.aud_dir || /pending/.test(L.aud_ext || ""));
  const clipUrl = (n) => (/^https?:/.test(L.aud_dir) ? "" : BASE) + L.aud_dir + pad(n) + "." + (L.aud_ext || "mp3");
  const imgUrl = (n) => media(ROOT + (L.img_dir || "") + n + "." + (L.img_ext || "jpg"));
  /* Pause: P.held freezes whatever is playing, and every gap between clips, until Resume. */
  let P = { held: false };
  const sleep = async (ms) => {
    await new Promise((r) => setTimeout(r, ms));
    while (P.held) await new Promise((r) => setTimeout(r, 120));
  };

  let cur = null, done = null, driven = null;   // driven: the on-page player this script started itself
  function stop() { P.held = false; driven = null; clearInterval(tick); if (cur) { cur.pause(); cur = null; } if (done) { const d = done; done = null; d(0); } }
  /* plays clip n; resolves with its length in seconds (0 if it could not play or was stopped) */
  function play(n, rate) {
    stop();
    return new Promise((res) => {
      if (pending || !n) return res(0);
      const ch = FILE ? null : CH[n];
      if (FILE || (ch && ch.t)) {       // play one sentence out of the single recording, or one chunk out of its clip
        const seg = FILE ? SEG[n] : ch.t;
        if (!seg) return res(0);
        const a = FILE ? getFile() : (clipEls[ch.clip] || (clipEls[ch.clip] = new Audio(media(clipUrl(ch.clip)))));
        a.playbackRate = rate || 1; cur = a; done = res;
        const end = (ok) => { clearInterval(tick); a.pause(); if (done === res) { done = null; cur = null; res(ok ? seg[1] - seg[0] : 0); } };
        const go = () => {
          a.currentTime = seg[0];
          a.play().then(() => { tick = setInterval(() => { if (a.currentTime >= seg[1] || a.ended) end(true); }, 25); }).catch(() => end(false));
        };
        a.onerror = () => end(false);
        if (a.readyState >= 1) go(); else a.addEventListener("loadedmetadata", go, { once: true });
        return;
      }
      /* a dialogue line has its own player on the page (<audio data-clip>): drive that one, so its slider moves */
      const own = document.querySelector('audio[data-clip="' + n + '"]');
      const a = own || new Audio(media(clipUrl(ch ? ch.clip : n)));
      if (own) { try { own.currentTime = 0; } catch (e) {} driven = own; }
      a.playbackRate = rate || 1; cur = a; done = res;
      const end = (ok) => { if (done === res) { done = null; cur = null; res(ok ? a.duration || 1 : 0); } };
      a.onended = () => end(true); a.onerror = () => end(false);
      a.play().catch(() => end(false));
    });
  }
  /* A story page read in one go (page.audio = "p01": p01.mp3 in aud_dir). page.t = { "<chunk>": [start, end] } inside it:
     onChunk(n) is called as the voice reaches each chunk. Resolves like play(). Made by `tools/audio.py pages`. */
  function playPageClip(p, rate, onChunk) {
    stop();
    return new Promise((res) => {
      if (pending) return res(0);
      const marks = Object.entries(p.t || {}).map(([n, t]) => [+n, t[0]]).sort((x, y) => x[1] - y[1]);
      const url = (/^https?:/.test(L.aud_dir) ? "" : BASE) + L.aud_dir + p.audio + "." + (L.aud_ext || "mp3");
      const a = new Audio(media(url));
      a.playbackRate = rate || 1; cur = a; done = res;
      let on = 0;
      const end = (ok) => { clearInterval(tick); if (done === res) { done = null; cur = null; res(ok ? a.duration || 1 : 0); } };
      a.onended = () => end(true); a.onerror = () => end(false);
      a.play().then(() => {
        tick = setInterval(() => {
          let n = 0;
          for (const m of marks) if (a.currentTime >= m[1] - 0.05) n = m[0]; else break;
          if (n && n !== on) { on = n; onChunk(n); }
        }, 40);
      }).catch(() => end(false));
    });
  }
  /* Slow, clear takes of a shadowing lesson, made by `tools/audio.py slow <lesson>`. LESSON.slow_dir holds two per clip
     (same numbers), both read slowly by the voice itself:
       NN.mp3        the sentence in one flow; a chunk's place in it is "ts": [start, end]
       echo/NN.mp3   the sentence read phrase by phrase, with a real pause after each, so that every phrase can be played
                     alone with silence on both sides; a chunk's place in it is "te": [start, end]
     Until they are online ("slow_ext" pending) the slow steps play the usual clips slowed down. */
  const SLOW = !!L.slow_dir && !!L.slow_ext && !/pending/.test(L.slow_ext);
  const slowEls = {}, echoEls = {};
  const slowUrl = (n, echo) => (/^https?:/.test(L.slow_dir) ? "" : BASE) + L.slow_dir + (echo ? "echo/" : "") + pad(n) + "." + L.slow_ext;
  /* Plays chunks that follow each other inside one clip as one stretch of it: no seek between them, so the sentence
     stays whole. onChunk(n) is called as the voice reaches each chunk. take: "echo" (the phrase-by-phrase take) or
     "slow" (the slow take in one flow), when every chunk has its place in it; else the usual clip at `rate`.
     The slow take asked for as "slow" plays at the lesson's "slow_rate" (default 1): for takes that came out at the
     natural pace, so that step 4 is still slower than step 5. The echo take always plays as recorded.
     Resolves with the seconds it took (0 if it could not play or was stopped). */
  function playSpan(list, rate, take, onChunk) {
    stop();
    return new Promise((res) => {
      if (pending || !list.length) return res(0);
      const key = take === "echo" && SLOW && list.every((c) => c.te) ? "te" : take && SLOW && list.every((c) => c.ts) ? "ts" : "t";
      const first = list[0], clip = first.clip || first.n, els = key === "te" ? echoEls : key === "ts" ? slowEls : clipEls;
      const a = els[clip] || (els[clip] = new Audio(media(key === "t" ? clipUrl(clip) : slowUrl(clip, key === "te"))));
      const speed = key === "t" ? rate || 1 : key === "ts" && take === "slow" ? +L.slow_rate || 1 : 1, ranged = list.every((c) => c[key]);
      const from = ranged ? first[key][0] : 0, to = ranged ? list[list.length - 1][key][1] : Infinity;
      a.playbackRate = speed; cur = a; done = res;
      let on = 0;
      const end = (ok) => {
        clearInterval(tick); a.pause(); a.onended = null;
        if (done === res) { done = null; cur = null; res(ok ? Math.max(((to === Infinity ? a.duration || 1 : to) - from) / speed, 0.1) : 0); }
      };
      const go = () => {
        try { a.currentTime = from; } catch (e) {}
        a.play().then(() => {
          tick = setInterval(() => {
            if (cur !== a) return;
            if (a.currentTime >= to || a.ended) return end(true);
            let n = first.n;
            if (ranged) for (const c of list) { if (a.currentTime >= c[key][0] - 0.05) n = c.n; else break; }
            if (n !== on) { on = n; if (onChunk) onChunk(n); }
          }, 25);
        }).catch(() => end(false));
      };
      a.onended = () => end(true); a.onerror = () => end(false);
      if (a.readyState >= 1) go(); else a.addEventListener("loadedmetadata", go, { once: true });
    });
  }
  const common = () => ({
    pending, rate: 1, playing: 0, busy: false, run: 0,
    /* every new action takes a new run number; a sequence that wakes up under an old number stops quietly */
    async say(n) { const r = ++this.run; this.busy = false; this.playing = n; await play(n, this.rate); if (r === this.run) this.playing = 0; },
    halt() { this.run++; this.busy = false; this.playing = 0; stop(); },
    P,   // shared pause state (P.held), reactive: the pages read it for the Pause / Resume button
    /* pause in the middle of a clip or between two clips; Resume carries on from the same spot */
    togglePause() {
      if (!(this.playing || this.busy)) return;
      P.held = !P.held;
      if (cur) { if (P.held) cur.pause(); else cur.play().catch(() => {}); }
    },
    slow() { this.rate = this.rate === 1 ? 0.75 : 1; },
  });

  document.addEventListener("alpine:init", () => {
    P = Alpine.reactive(P);
    /* space bar = pause / resume, when the focus is not on a button or a text box */
    document.addEventListener("keydown", (ev) => {
      if (ev.code !== "Space" || (ev.target.closest && ev.target.closest("button, input, textarea, select, summary, a, video"))) return;
      const el = document.querySelector("[x-data=lines], [x-data=shadow], [x-data=reader], [x-data=text]");
      const d = el && Alpine.$data(el);
      if (d && (d.playing || d.busy) && d.togglePause) { ev.preventDefault(); d.togglePause(); }
    });
    /* ---- reader: picture pages, tappable chunks ---- */
    Alpine.data("reader", () => ({
      ...common(), i: 0, tr: false, broken: {}, pages: L.pages || [],
      hasTr: !!L.translation && (L.pages || []).some((p) => p.tr), trLabel: (L.translation || {}).label || "Translation",
      trLang: (L.translation || {}).lang || "",
      init() {
        /* the picture stays put; the text pane follows the voice, and goes back to the top on a new page */
        this.$watch("playing", (n) => n && this.$nextTick(() => {
          const el = this.$root.querySelector(".chunk.playing");
          if (el) el.scrollIntoView({ block: "nearest", behavior: "smooth" });
        }));
        this.$watch("i", () => { if (this.$refs.pane) this.$refs.pane.scrollTop = 0; });
      },
      get page() { return this.pages[this.i] || { sentences: [] }; },
      img(p) { return p.img ? imgUrl(p.img) : ""; },
      go(d) { this.halt(); this.i = Math.max(0, Math.min(this.pages.length - 1, this.i + d)); },
      async playPage() {
        if (this.busy) return this.halt();
        const r = ++this.run; this.busy = true;
        if (this.page.audio) {   // the whole page in one take: it reads like a sentence, and each chunk lights up as it is reached
          this.playing = (this.page.sentences[0] || [[0, 0]])[0][1];
          await playPageClip(this.page, this.rate, (n) => { if (r === this.run) this.playing = n; });
          if (r !== this.run) return;
          this.playing = 0; this.busy = false;
          return;
        }
        for (const s of this.page.sentences) for (const c of s) {
          this.playing = c[1]; const d = await play(c[1], this.rate);
          if (r !== this.run) return;
          if (!d) break;
          await sleep(250); if (r !== this.run) return;
        }
        this.playing = 0; this.busy = false;
      },
    }));

    /* ---- lines: dialogues, phrase lists (speaking, listening, Japanese) ---- */
    Alpine.data("lines", () => {
      const sections = L.sections || [{ lines: L.lines || [] }];
      const all = sections.flatMap((s) => s.lines);
      const langs = L.support || [...new Set(all.flatMap((l) => Object.keys(l.tr || {})))];
      return {
        ...common(), sections, langs, speakers: L.speakers || {},
        /* "fold": true (a long dialogue in many scenes): a scene is hidden until its heading is tapped; the first one starts
           open. #4 in the address opens scene 4 and goes to it. A scene with no title has no heading to tap: never folded. */
        opened: { [sections.findIndex((s) => s.title)]: true },
        isOpen(i) { return !L.fold || !sections[i].title || !!this.opened[i]; },
        get allOpen() { return sections.every((s, i) => this.isOpen(i)); },
        foldAll() { const on = !this.allOpen; sections.forEach((s, i) => { this.opened[i] = on; }); },
        initFold() {
          const go = () => {
            const m = /^#(\d+)$/.exec(location.hash), i = m ? +m[1] - 1 : -1;
            if (!sections[i] || !sections[i].title) return;
            this.opened[i] = true;
            this.$nextTick(() => { const el = this.$root.querySelector('[data-scene="' + (i + 1) + '"]'); if (el) el.scrollIntoView({ block: "start" }); });
          };
          go();
          window.addEventListener("hashchange", go);
          /* whatever plays a line (Play all above all) unfolds its scene */
          this.$watch("playing", (n) => { const i = n ? sections.findIndex((s) => s.lines.some((l) => l.n === n)) : -1; if (i >= 0) this.opened[i] = true; });
        },
        names: { en: "English", my: "မြန်မာ", fr: "Français" },
        trLang: L.start_hidden ? "" : langs[0] || "", trOpen: {}, hasScript: all.some((l) => l.romaji || l.rom), script: all.some((l) => l.hangul) ? "both" : "romaji",   // Korean shows Hangul under the romanization from the start
        clip(n) { return media(clipUrl(n)); },
        tone(l) { const i = Object.keys(this.speakers).indexOf(l.who); return i < 0 ? "spk-none" : "spk-" + (i < 2 ? i : 2 + (i - 2) % 3); },   // the first two speakers keep their colours to themselves; the others share the other three
        hasTr(l) { return !!l.tr && langs.some((k) => l.tr[k]); },
        /* "more" on a line: a breakdown of its key expression, closed until asked for. { "Forms": [...], "Careful": "..." } */
        moreOpen: {},
        more(l) { return Object.entries(l.more || {}).map(([k, v]) => [k, [].concat(v)]); },
        /* the learner used a line's own player: stop whatever else is playing and follow that line */
        init() {
          if (L.fold) this.initFold();
          const others = (el) => document.querySelectorAll("audio[data-clip]").forEach((x) => { if (x !== el && !x.paused) x.pause(); });
          this.$root.addEventListener("play", (ev) => {
            const el = ev.target;
            if (!el.dataset || !el.dataset.clip) return;
            el.playbackRate = this.rate;
            if (el === driven) return;
            this.run++; this.busy = false; stop(); others(el);
            this.playing = +el.dataset.clip;
          }, true);
          const off = (ev) => { const el = ev.target; if (el.dataset && el.dataset.clip && el !== driven && +el.dataset.clip === this.playing && !this.busy) this.playing = 0; };
          this.$root.addEventListener("pause", off, true);
          this.$root.addEventListener("ended", off, true);
        },
        hide: !!L.start_hidden, shown: {}, role: "",   // "start_hidden": true = a listening lesson: ears first
        get roles() { return Object.keys(this.speakers); },
        /* a romanized line: Japanese has "romaji" + "kana", Korean "rom" + "hangul" */
        main(l) { const r = l.romaji || l.rom, k = l.kana || l.hangul; return r ? (this.script === "kana" ? k || r : r) : l.text; },
        sub(l) { return (l.romaji || l.rom) && this.script === "both" ? l.kana || l.hangul : ""; },
        veiled(l) { return (this.hide || (this.role && this.role === l.who)) && !this.shown[l.n]; },
        /* "Time to repeat": Play all leaves a silence after each line to say it back (as the shadowing pages' Echo:
           1.3 times the line, plus 0.4 s), so nobody has to be quick with Pause. Remembered on this device. */
        gap: (() => { try { return localStorage.getItem("repeat_gap") === "1"; } catch (e) { return false; } })(), turn: 0,
        toggleGap() { this.gap = !this.gap; try { localStorage.setItem("repeat_gap", this.gap ? "1" : "0"); } catch (e) {} },
        async playAll() {
          if (this.busy) { this.turn = 0; return this.halt(); }
          const r = ++this.run; this.busy = true; this.shown = {};
          for (const l of all) {
            this.playing = l.n;
            if (this.role && this.role === l.who) { await sleep(3500); if (r !== this.run) return; this.shown[l.n] = true; }
            const d = await play(l.n, this.rate);
            if (r !== this.run) return;
            if (!d && !pending) break;
            if (this.gap && d) { this.turn = l.n; await sleep((d / this.rate) * 1300 + 400); this.turn = 0; }
            else await sleep(pending ? 1200 : 350);
            if (r !== this.run) return;
          }
          this.playing = 0; this.busy = false;
        },
      };
    });

    /* ---- text: a reading in paragraphs; tap a sentence to hear it, tap an underlined word for its meaning ---- */
    Alpine.data("text", () => {
      const split = (s) => {            // cuts a sentence into plain parts and glossed words
        let parts = [{ t: s.text }];
        for (const key of Object.keys(s.gloss || {}).sort((a, b) => b.length - a.length)) {
          const g = s.gloss[key];
          for (let k = 0; k < parts.length; k++) {
            if (parts[k].g) continue;
            const at = parts[k].t.indexOf(key);
            if (at < 0) continue;
            const t = parts[k].t;
            parts.splice(k, 1, { t: t.slice(0, at) }, { t: key, g: { ipa: g[0], en: g[1], base: g[2] || "" } }, { t: t.slice(at + key.length) });
            break;
          }
        }
        parts = parts.filter((p) => p.t);
        /* whatever touches a glossed word goes on its line with it: "asteroid," "asteroids" "Earth’s" "l’astéroïde" "« mot »",
           so a comma always stays with the word before it. Latin letters only: Japanese has no spaces and must still wrap anywhere */
        const before = /(?:[«“‘(\[¿¡][\u00a0\u202f]?)?[A-Za-zÀ-ÖØ-öø-ÿŒœ’']*$/;
        const after = /^(?:[A-Za-zÀ-ÖØ-öø-ÿŒœ]|[’'](?=[A-Za-zÀ-ÖØ-öø-ÿŒœ]))*(?:[\u00a0\u202f]?(?:[,.;:!?…»”)\]]|[’'](?![A-Za-zÀ-ÖØ-öø-ÿŒœ])))*/;
        parts.forEach((p, k) => {
          if (!p.g) return;
          const prev = parts[k - 1], next = parts[k + 1];
          if (prev && !prev.g) { const m = prev.t.match(before)[0]; if (m) { p.pre = m; prev.t = prev.t.slice(0, -m.length); } }
          if (next && !next.g) { const m = next.t.match(after)[0]; if (m) { p.post = m; next.t = next.t.slice(m.length); } }
        });
        return parts.filter((p) => p.t || p.g);
      };
      /* which glossary clip goes with a word in the text: by its base form, else by the word minus an ending */
      const plain = (w) => w.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
      const clips = {};
      /* a glossary entry may hold several forms ("chasser / la chasse", "un os (des os)"): each form, without its article, finds the clip */
      const forms = (w) => w.replace(/\([^)]*\)/g, "").split(/\s*[\/,]\s*/).map((x) => plain(x.trim().replace(/^(un|une|le|la|les|des|se)\s+|^[ls]['’]/i, "").trim())).filter(Boolean);
      (L.glossary || []).forEach((g) => { const a = g.audio || g.word; clips[plain(g.word)] = a; forms(g.word).forEach((k) => { if (!clips[k]) clips[k] = a; }); });
      const clipFor = (t, base) => {
        const w = plain(t), b = base ? plain(base.split(" /")[0]) : "";
        for (const k of [b, w, w.replace(/s$/, ""), w.replace(/e$/, ""), w.replace(/es$/, ""), w.replace(/le$/, ""), w.replace(/x$/, ""), w.replace(/ue$/, ""), w.replace(/aux$/, "al")]) if (k && clips[k]) return clips[k];
        return "";
      };
      const paras = (L.paragraphs || []).map((p) => p.map((s) => ({ ...s, parts: split(s).map((x) => (x.g ? { ...x, g: { ...x.g, audio: clipFor(x.t, x.g.base) } } : x)) })));
      const all = paras.flat(), words = [];
      all.forEach((s) => s.parts.forEach((p) => { if (p.g && !words.some((w) => w.t.toLowerCase() === p.t.toLowerCase())) words.push({ t: p.t, ...p.g }); }));
      return {
        ...common(), paras, words, word: null, broken: false, hero: L.img ? media(ROOT + L.img) : "",
        langs: L.support || ["en"], names: { en: "English", my: "မြန်မာ" }, trLang: "",
        glossary: L.glossary || [], hasFile: !!FILE, pos: 0, dur: 0, on: false, cont: false,
        pick(part) { this.word = this.word && this.word.t === part.t ? null : { t: part.t, ...part.g }; if (this.word && this.word.audio) this.hear(this.word.audio); },
        hear(name) { this.cont = false; this.run++; this.busy = false; this.playing = 0; playWord(name); },
        /* ---- the player for a single recording: play, pause, stop, slide ---- */
        init() {
          if (!FILE) return;
          const a = getFile(); a.preload = "metadata";
          a.addEventListener("loadedmetadata", () => { this.dur = a.duration; });
          a.addEventListener("play", () => { this.on = true; });
          a.addEventListener("pause", () => { this.on = false; });
          a.addEventListener("ended", () => { this.cont = false; this.playing = 0; });
          a.addEventListener("timeupdate", () => {
            this.pos = a.currentTime;
            if (!this.cont) return;
            const s = all.find((x) => x.t && a.currentTime >= x.t[0] - 0.05 && a.currentTime < x.t[1] + 0.2);
            this.playing = s ? s.n : 0;
          });
        },
        filePlay() { this.run++; stop(); if (wordEl) wordEl.pause(); const a = getFile(); this.cont = true; a.playbackRate = this.rate; a.play().catch(() => {}); },
        filePause() { getFile().pause(); },
        fileStop() { this.halt(); const a = getFile(); a.pause(); a.currentTime = 0; this.cont = false; this.pos = 0; },
        seek(v) { const a = getFile(); a.currentTime = +v; this.pos = +v; },
        clock(s) { s = Math.floor(s || 0); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); },
        async say(n) { this.cont = false; if (wordEl) wordEl.pause(); const r = ++this.run; this.busy = false; this.playing = n; await play(n, this.rate); if (r === this.run) this.playing = 0; },
        slow() { this.rate = this.rate === 1 ? 0.75 : 1; if (FILE) getFile().playbackRate = this.rate; },
        line(p) { return p.map((s) => (s.tr || {})[this.trLang] || "").join(" "); },
        async playAll() {
          if (this.busy) return this.halt();
          const r = ++this.run; this.busy = true;
          for (const s of all) {
            this.playing = s.n; const d = await play(s.n, this.rate);
            if (r !== this.run) return;
            if (!d) break;
            await sleep(350); if (r !== this.run) return;
          }
          this.playing = 0; this.busy = false;
        },
      };
    });

    /* ---- practice: exercise blocks (true/false, choice, cloze, open questions, ordering) and video ---- */
    Alpine.data("practice", () => {
      const norm = (s) => String(s || "").trim().toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[\u2019\u2018]/g, "'");
      const loose = (s) => norm(s).replace(/[.,!?;:\u2026]/g, "").replace(/\s+/g, " ").trim();   // a typed sentence: punctuation is not marked
      const fresh = (b) => (b.kind === "slides" || b.kind === "picture" ? [] : b.kind === "order" ? (b.start || b.items.map((_, i) => i)).map((k) => ({ k, text: b.items[k] })) : b.items ? b.items.map(() => null) : []);
      return {
        blocks: (L.blocks || []).map((b) => ({ ...b, ans: fresh(b), checked: false, shown: false })),
        offline: typeof EMBED !== "undefined", pending, heard: 0,
        async hear(n) { this.heard = n; await play(n); if (this.heard === n) this.heard = 0; },
        url(src) { return media((/^https?:/.test(src) ? "" : BASE) + src); },
        pic(src) { return media(ROOT + src); },   // a slide: a picture of this site
        tracks(b) { return [].concat(b.audio || []).map((a) => (typeof a === "string" ? { src: a } : a)); },   // "audio": a recording, or several with labels
        right(b, i) {
          if (b.kind === "order") return b.ans[i].k === i;
          if (b.kind === "cloze") return [b.items[i].answer].concat(b.items[i].also || []).some((a) => loose(b.ans[i]) === loose(a));   // "also": other answers accepted
          return b.ans[i] === b.items[i].answer;
        },
        score(b) { return (b.items || []).filter((_, i) => this.right(b, i)).length; },
        total(b) { return (b.items || []).length; },
        mark(b, i) { return !b.checked ? "" : this.right(b, i) ? "is-right" : "is-wrong"; },
        set(b, i, v) { b.ans[i] = v; b.checked = false; },
        move(b, i, d) { const j = i + d; if (j < 0 || j >= b.ans.length) return; const t = b.ans[i]; b.ans[i] = b.ans[j]; b.ans[j] = t; b.ans = [...b.ans]; b.checked = false; },
        check(b) { b.checked = true; },
        reveal(b) {
          b.shown = true;
          if (b.kind === "open") return;
          b.ans = b.kind === "order" ? b.items.map((text, k) => ({ k, text })) : b.items.map((x) => x.answer);
          b.checked = true;
        },
        reset(b) { b.ans = fresh(b); b.checked = false; b.shown = false; },
      };
    });

    /* ---- words: a themed word list, in three steps. Learn: tap a word to hear it. Recall: hide one side, say the hidden
       word, tap the row to check it (the row opens and the word is played); or the Quiz. Use: the lesson's "use" task.
       "full" is the word as it is said, with its article (une maison): the list shows it, "fr" stays the bare word.
       A group with "extra": true holds words beyond the lesson's own: listed and played, but never asked in the Quiz. ---- */
    Alpine.data("words", () => ({
      ...common(), groups: L.groups || [], hideEn: false, hideFr: false, said: 0, open: {}, use: L.use || null, shown: false,
      get arts() { return this.groups.some((g) => g.words.some((w) => w.full)); },
      name(w) { return w ? w.full || w.fr : ""; },
      hide(side) { if (side === "fr") this.hideFr = !this.hideFr; else this.hideEn = !this.hideEn; this.open = {}; },
      hint() {
        if (this.hideFr && this.hideEn) return "Tap a row to hear the word and see both sides.";
        if (this.hideFr) return L.recall || (this.arts ? "Look at the meaning and say the word aloud, with its article. Then tap the row to check." : "Look at the meaning and say the word aloud. Then tap the row to check.");
        if (this.hideEn) return "Read the word and say what it means. Then tap the row to check.";
        return "";
      },
      tapRow(w) { if (this.hideFr || this.hideEn) this.open[w.n] = true; this.hear(w); },
      hero: L.img ? media(ROOT + L.img) : "", alt: L.img_alt || "",   // an optional opening picture
      /* a word with its own file ("audio", in glossary_dir) plays that; the others are numbered clips */
      hear(w) { this.said = w.n; if (w.audio) { stop(); playWord(w.audio); } else this.say(w.n); },
      hearName(name) { if (name) { stop(); playWord(name); } },   // a group heading has a clip too
      /* Quiz: a word is played; choose it among four. "listen_pick": "fr" shows the French spellings instead of the meanings. */
      quiz: false, q: null, asked: 0, total: 0, score: 0, picked: 0, todo: [], show: L.listen_pick === "fr" ? "fr" : "en",
      label(o) { return this.show === "fr" ? o.fr : (o.en || o.fr); },
      pool() { const seen = {}; return this.groups.filter((g) => !g.extra).flatMap((g) => g.words).filter((w) => w.audio && !seen[this.label(w)] && (seen[this.label(w)] = 1)); },
      mix(a) { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; },
      startQuiz() { this.quiz = true; this.todo = this.mix(this.pool()).slice(0, 10); this.total = this.todo.length; this.asked = 0; this.score = 0; this.nextQ(); },
      stopQuiz() { this.quiz = false; this.q = null; stop(); },
      nextQ() {
        this.picked = 0;
        const w = this.todo[this.asked];
        if (!w) { this.q = null; return; }
        this.asked++;
        this.q = { w, opts: this.mix([w, ...this.mix(this.pool().filter((x) => x.n !== w.n)).slice(0, 3)]) };
        this.hear(w);
      },
      choose(o) {
        if (this.picked || !this.q) return;
        this.picked = o.n;
        const right = o.n === this.q.w.n;
        if (right) this.score++;
        setTimeout(() => { if (this.quiz) this.nextQ(); }, right ? 800 : 1800);
      },
      optClass(o) { return !this.picked ? "" : o.n === this.q.w.n ? "btn-on" : o.n === this.picked ? "wl-wrong" : "opacity-40"; },
    }));

    /* ---- hotspots: pictures with dots (or unseen boxes: a spot with "w" and "h"). Explore them, or be asked a word and tap where it is.
       Spots with a "sentence" add Use it: the sentence is shown with its word missing, tap the thing that fills it ("use": false keeps a spot's
       sentence out of Use it, when more than one thing in the picture fits). Say it lights one thing up: say its word, then check.
       "sentence_audio" is the sentence's clip, a named file like the word's; "ask_audio" is the question the Quiz plays in place of the word; "gap" is the word as the sentence spells it, when it differs from "fr".
       "full" is the word as it is said, with its article (un évier, an apron). "more" lists other boxes where the same thing is in the picture: they count as right in the Quiz and in Use it.
       A word missed in a round comes back a few words later, and opens the round at the next visit (kept in this browser only). ---- */
    Alpine.data("hotspots", () => ({
      slides: L.slides || [], i: 0, mode: "explore", pick: null, t: -1, queue: [], done: [], bad: -1, first: 0, missed: false, wait: false, listen: false, last: null,
      total: 0, solved: false, run: 0, shown: false, back: [], wrong: null, flash: -1,
      get slide() { return this.slides[this.i] || { spots: [] }; },
      get target() { return this.t >= 0 ? this.slide.spots[this.t] : null; },
      get canUse() { return this.slide.spots.some((p) => p.sentence && p.use !== false); },
      get boxes() { return this.slide.spots.some((p) => p.w); },
      get arts() { return this.slide.spots.some((p) => p.full); },
      src(img) { return media(ROOT + img); },
      name(p) { return p ? p.full || p.fr : ""; },   // the word as it is said: with its article when the lesson gives one
      hear(p) { if (p && p.audio) playWord(p.audio); },
      hearS(p) { if (p && p.sentence_audio) playWord(p.sentence_audio); },
      ask(p) { if (p && (p.ask_audio || p.audio)) playWord(p.ask_audio || p.audio); },   // the Quiz question: its own clip ("Where's the fridge?"), or the word
      /* the sentence in three parts: before the word, the word, after it */
      cut(p) {
        if (!p || !p.sentence) return ["", "", ""];
        const w = p.gap || p.fr || "", k = w ? p.sentence.toLowerCase().indexOf(w.toLowerCase()) : -1;
        return k < 0 ? [p.sentence, "", ""] : [p.sentence.slice(0, k), p.sentence.slice(k, k + w.length), p.sentence.slice(k + w.length)];
      },
      /* the words missed on this picture, kept from one visit to the next */
      memo(p, miss) {
        try {
          const d = JSON.parse(localStorage.getItem("hs_miss") || "{}"), id = [L.course, L.strand, L.slug, this.i].join("/"), s = new Set(d[id] || []);
          if (p) { if (miss) s.add(p.fr); else s.delete(p.fr); if (s.size) d[id] = [...s]; else delete d[id]; localStorage.setItem("hs_miss", JSON.stringify(d)); }
          return s;
        } catch (e) { return new Set(); }
      },
      go(k) {
        this.i = Math.max(0, Math.min(this.slides.length - 1, k)); this.pick = null;
        if (this.mode === "use" && !this.canUse) this.mode = "explore";
        this.start();
      },
      setMode(m) { this.mode = m; this.pick = null; this.start(); },
      start() { if (this.mode === "quiz") this.startQuiz(); else if (this.mode === "use") this.startUse(); else if (this.mode === "say") this.startSay(); else this.run++; },
      startQuiz() { this.begin(this.slide.spots.map((_, k) => k)); },
      startUse() { this.begin(this.slide.spots.map((p, k) => (p.sentence && p.use !== false ? k : -1)).filter((k) => k >= 0)); },
      startSay() { this.begin(this.slide.spots.map((_, k) => k)); },
      begin(q) {
        for (let a = q.length - 1; a > 0; a--) { const b = Math.floor(Math.random() * (a + 1)); [q[a], q[b]] = [q[b], q[a]]; }
        const old = this.memo(), was = (k) => (old.has(this.slide.spots[k].fr) ? 0 : 1);
        q.sort((a, b) => was(a) - was(b));   // the words missed last time come first
        this.run++; this.queue = q; this.total = q.length; this.done = []; this.back = []; this.first = 0; this.last = null; this.wait = false; this.bad = -1; this.flash = -1;
        this.next();
      },
      next() {
        this.missed = false; this.solved = false; this.shown = false; this.wrong = null; this.t = this.queue.length ? this.queue.shift() : -1;
        if (this.t >= 0 && this.mode === "quiz") this.ask(this.target);
      },
      later(k) { this.back.push(k); this.queue.splice(Math.min(3, this.queue.length), 0, k); },   // a missed word is asked again three words later
      /* Say it: the answer is shown and said, then the learner says whether they had it */
      reveal() { if (this.target) { this.shown = true; this.hear(this.target); } },
      rate(ok) {
        const k = this.t, p = this.target;
        if (!p) return;
        if (ok) { if (!this.back.includes(k)) { this.first++; this.memo(p, false); } this.done.push(k); }
        else { this.memo(p, true); this.later(k); }
        this.next();
      },
      /* the spots under a tap, the nearest first. A small thing gets a box a finger can hit (36px at least), and where two
         boxes overlap the tap goes to the one whose centre is nearer. A key press on a spot has no place: it is that spot. */
      under(ev, k) {
        const st = this.$refs.stage && this.$refs.stage.getBoundingClientRect();
        if (!st || !ev || ev.detail === 0) return k >= 0 ? [k] : [];
        const x = ev.clientX - st.left, y = ev.clientY - st.top, out = [];
        this.slide.spots.forEach((p, n) => {
          let best = 2;
          [p].concat(this.mode === "explore" ? [] : p.more || []).forEach((b) => {
            const hw = Math.max((b.w || 0) * st.width / 200, 18), hh = Math.max((b.h || 0) * st.height / 200, 18);
            best = Math.min(best, Math.max(Math.abs(x - b.x * st.width / 100) / hw, Math.abs(y - b.y * st.height / 100) / hh));
          });
          if (best <= 1) out.push([best, n]);
        });
        return out.sort((a, b) => a[0] - b[0]).map((o) => o[1]);
      },
      tap(ev, k = -1) {
        if (this.mode === "say") return;
        const hits = this.under(ev, k);
        if (this.mode === "explore") {   // the word, then its sentence
          const p = this.slide.spots[hits.length ? hits[0] : k];
          if (!p) return;
          this.pick = p;
          const a = p.audio ? playWord(p.audio) : null;
          if (p.sentence_audio) { if (a) a.onended = () => { if (this.pick === p && this.mode === "explore") playWord(p.sentence_audio); }; else playWord(p.sentence_audio); }
          return;
        }
        if (this.t < 0 || this.wait) return;
        if (hits.includes(this.t)) {   // right, wherever in its boxes the tap fell
          const use = this.mode === "use", r = this.run, n = this.t, p = this.target;
          this.wrong = null; this.last = p;
          if (!this.missed && !this.back.includes(n)) { this.first++; this.memo(p, false); }
          if (this.missed && !this.back.includes(n)) { this.later(n); this.flash = n; } else this.done.push(n);
          if (use) { this.solved = true; this.hearS(p); }
          this.wait = true; setTimeout(() => { if (r !== this.run) return; this.wait = false; this.flash = -1; this.next(); }, use ? 2800 : 800);
          return;
        }
        const n = hits.find((h) => !this.done.includes(h));
        if (n === undefined) return;
        if (!this.missed) this.memo(this.target, true);
        this.missed = true; this.bad = n; this.wrong = this.slide.spots[n]; setTimeout(() => { if (this.bad === n) this.bad = -1; }, 600);   // the name of what was tapped stays, so the slip teaches a word too
      },
      dotClass(k) {
        if (this.mode === "say") return k === this.t ? "hs-on" : "";
        if (this.mode !== "explore") return this.done.includes(k) || this.flash === k ? "hs-good" : this.bad === k ? "hs-bad" : "";
        return this.pick === this.slide.spots[k] ? "hs-on" : "";
      },
    }));

    /* ---- shadow: listen, then speak along with the voice ---- */
    Alpine.data("shadow", () => ({
      ...common(), chunks: L.chunks || [], mode: 1, loop: 0,
      /* The five steps ("ladder": true in the lesson file): 1 listen, 2 read and listen, 3 echo (slow, a silence after each
         phrase), 4 shadow slowly, 5 shadow at natural speed without the text. Steps 3 and 4 use the slow, clear take. */
      step: 1, turn: 0, peek: false, finished: false, slowTake: SLOW,
      get noText() { return L.ladder ? (this.step === 1 || this.step === 5) && !this.peek : this.mode === 3; },
      get slowNow() { return this.step === 3 || this.step === 4; },
      /* the pace of the usual clip where it stands in for a slow take: step 4 at the lesson's "slow_rate" (0.8 if none);
         in step 3 only a phrase cut out of a longer line is slowed: a line of one phrase plays as recorded, since its
         slowness is the silence after it, and a take chosen by ear for its tone keeps that tone */
      line(c) { return c.clip || c.n; },
      rateFor(c) {
        if (!this.slowNow) return 1;
        if (this.step === 3 && this.chunks.filter((x) => this.line(x) === this.line(c)).length === 1) return 1;
        return +L.slow_rate || 0.8;
      },
      /* who speaks ("who" on the chunks, names in "speakers"): shown at the first phrase of each line, with the dialogue's colour */
      speakers: L.speakers || {},
      who(c) {
        const k = this.chunks.indexOf(c), prev = this.chunks[k - 1];
        return c.who && (!prev || this.line(prev) !== this.line(c)) ? this.speakers[c.who] || c.who : "";
      },
      dot(c) { const i = Object.keys(this.speakers).indexOf(c.who); return "dot-" + (i < 0 ? 0 : i < 2 ? i : 2 + (i - 2) % 3); },
      halt() { this.run++; this.busy = false; this.playing = 0; this.turn = 0; stop(); },
      setStep(k) { this.halt(); this.loop = 0; this.step = k; this.peek = false; this.finished = false; },
      /* the chunks, sentence by sentence: neighbours cut from the same clip are played as one stretch */
      spans() {
        const out = [];
        for (const c of this.chunks) {
          const last = out[out.length - 1];
          if (last && c.clip && last[0].clip === c.clip) last.push(c); else out.push([c]);
        }
        return out;
      },
      async start() {
        if (this.busy) { this.loop = 0; return this.halt(); }
        this.halt(); this.loop = 0; this.finished = false;
        const r = ++this.run, slow = this.slowNow, echo = this.step === 3;
        this.busy = true;
        for (const g of echo ? this.chunks.map((c) => [c]) : this.spans()) {
          this.playing = g[0].n;
          const d = await playSpan(g, this.rateFor(g[0]), echo ? "echo" : slow ? "slow" : "", (n) => { this.playing = n; });
          if (r !== this.run) return;
          if (!d) break;
          if (echo) { this.turn = g[0].n; await sleep(d * 1300 + 400); this.turn = 0; }   // the silence to say it back
          else await sleep(slow ? 700 : 350);                                              // a breath between sentences
          if (r !== this.run) return;
        }
        this.playing = 0; this.busy = false; this.finished = true;
      },
      /* one chunk alone: from the phrase-by-phrase take when it has one (clean silence on both sides, at every step),
         else at the pace of the step; again and again when looped, with room to say it back */
      async one(c, looped) {
        const same = looped && this.loop === c.n;
        this.halt(); this.loop = 0;
        if (same) return;
        const r = ++this.run, slow = this.slowNow;
        if (looped) { this.loop = c.n; this.busy = true; }
        for (;;) {
          this.playing = c.n;
          const d = await playSpan([c], this.rateFor(c), c.te || this.step === 3 ? "echo" : slow ? "slow" : "");   // step 3 never speeds or slows a take
          if (r !== this.run) return;
          if (!d || !looped) break;
          this.turn = c.n; await sleep(d * 1300 + 400); this.turn = 0;
          if (r !== this.run) return;
        }
        this.loop = 0; this.playing = 0; this.busy = false;
      },
      async seq(list, gap) {
        const r = ++this.run; this.busy = true;
        for (const c of list) {
          this.playing = c.n; const d = await play(c.n, this.rate);
          if (r !== this.run) return;
          if (!d) break;
          if (gap) { await sleep((d / this.rate) * 1300 + 400); if (r !== this.run) return; }   // room to repeat the chunk
        }
        this.playing = 0; this.busy = false;
      },
      playAll() { if (this.busy) return this.halt(); this.loop = 0; this.seq(this.chunks, false); },
      echo() { if (this.busy) return this.halt(); this.loop = 0; this.seq(this.chunks, true); },   // voice, gap, voice, gap
      async repeat(c) {
        if (this.loop === c.n) { this.loop = 0; return this.halt(); }
        this.loop = 0;
        this.halt(); const r = ++this.run; this.loop = c.n; this.busy = true;
        for (;;) {
          this.playing = c.n; const d = await play(c.n, this.rate);
          if (r !== this.run) return;
          if (!d) break;
          await sleep((d / this.rate) * 1300 + 400); if (r !== this.run) return;
        }
        this.loop = 0; this.playing = 0; this.busy = false;
      },
    }));

    /* ---- timeline: the tenses on one line. A slider (or a tap, or the arrow keys) moves the marker;
       the panel under it shows the chosen tense with the chosen verb. Data: LESSON.tenses, LESSON.verbs ---- */
    Alpine.data("timeline", () => ({
      tenses: L.tenses || [], verbs: L.verbs || [], verb: (L.verbs || [])[0] || "", i: 0,
      picture: L.img ? media(ROOT + L.img) : "", pictureAlt: L.img_alt || "",
      init() {
        this.pick(location.hash.slice(1) || L.start);
        this.$watch("i", () => { try { history.replaceState(null, "", "#" + this.cur.key); } catch (e) {} });
      },
      get cur() { return this.tenses[this.i] || {}; },
      get form() { return ((this.cur.forms || {})[this.verb] || [])[0] || ""; },
      get gloss() { return ((this.cur.forms || {})[this.verb] || [])[1] || ""; },
      pick(key) { const k = this.tenses.findIndex((t) => t.key === key); if (k >= 0) this.i = k; },
      go(d) { this.i = Math.min(this.tenses.length - 1, Math.max(0, this.i + d)); },
      pos(t) { return "left:" + (t.x || 0) + "%;top:calc(50% + " + (t.dy || 0) + "px)"; },
      label(t) { return "left:" + (t.x || 0) + "%;top:calc(50% + " + ((t.dy || 0) + (t.up ? -50 : 20)) + "px)"; },
      /* "span": [from, to] (percent): a tense that lasts gets a bar through its point. "stem": [from, to] (pixels from the line): a dashed line to a point that sits off the line */
      span(t) { return "left:" + t.span[0] + "%;width:" + (t.span[1] - t.span[0]) + "%;top:calc(50% + " + ((t.dy || 0) - 4) + "px)"; },
      stem(t) { return "left:" + (t.x || 0) + "%;top:calc(50% + " + t.stem[0] + "px);height:" + (t.stem[1] - t.stem[0]) + "px"; },
      fmt(s) {
        const esc = String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
        return esc.replace(/\*\*(.+?)\*\*/g, '<b class="font-bold text-accent">$1</b>');
      },
    }));

    /* ---- family: a family tree seen by whoever is "moi". Tap a person: what they are for moi; tap again: become them.
       LESSON.people: { id, name, g: "m" | "f", row, x, parents: [id, id] }; LESSON.couples: [[id, id]];
       LESSON.terms: "<link>_<m|f>" -> { fr, ipa, en, stage, audio }; LESSON.stages: what the slider names, ring by ring ---- */
    Alpine.data("family", () => {
      const people = L.people || [], T = L.terms || {}, by = {}, mate = {};
      people.forEach((p) => { by[p.id] = p; });
      (L.couples || []).forEach(([a, b]) => { mate[a] = b; mate[b] = a; });
      const par = (id) => (by[id] && by[id].parents) || [];
      const kids = (id) => people.filter((p) => (p.parents || []).includes(id)).map((p) => p.id);
      const sibs = (id) => people.filter((p) => p.id !== id && par(p.id).some((x) => par(id).includes(x))).map((p) => p.id);
      const mates = (ids) => ids.map((x) => mate[x]).filter(Boolean);
      /* what b is to a: the kind of link, or "" when French has no single word for it */
      function kind(a, b) {
        const pa = par(a), ch = kids(a), sb = sibs(a), sp = mate[a], gp = pa.flatMap(par), gc = ch.flatMap(kids);
        const psib = pa.flatMap(sibs), spsib = sp ? sibs(sp) : [], neph = sb.concat(spsib).flatMap(kids), gpsib = gp.flatMap(sibs);
        const hit = [["parent", pa], ["child", ch], ["sibling", sb], ["spouse", sp ? [sp] : []], ["grandparent", gp], ["grandchild", gc],
          ["greatgrandparent", gp.flatMap(par)], ["greatgrandchild", gc.flatMap(kids)], ["uncle", psib.concat(mates(psib))], ["cousin", psib.flatMap(kids)],
          ["nephew", neph], ["granduncle", gpsib.concat(mates(gpsib))], ["grandnephew", neph.flatMap(kids)],
          ["parent_in_law", sp ? par(sp) : []], ["child_in_law", mates(ch)], ["sibling_in_law", spsib.concat(mates(sb))]].find((t) => t[1].includes(b));
        return hit ? hit[0] : "";
      }
      /* the drawing: x runs from 0 to W across the stage (in card widths), one row per generation */
      const CARD = 88, PITCH = 150, W = Math.max(1, ...people.map((p) => p.x || 0)) + 0.5, rows = Math.max(1, ...people.map((p) => p.row || 1));
      const top = (row) => ((row || 1) - 1) * PITCH, pc = (x) => (x / W * 100).toFixed(3) + "%";
      const flat = (x1, x2, y) => "left:" + pc(Math.min(x1, x2)) + ";width:" + pc(Math.abs(x2 - x1)) + ";top:" + (y - 1) + "px;height:2px";
      const drop = (x, y1, y2) => "left:calc(" + pc(x) + " - 1px);width:2px;top:" + y1 + "px;height:" + (y2 - y1) + "px";
      const lines = (L.couples || []).filter(([a, b]) => by[a] && by[b]).map(([a, b]) => flat(by[a].x, by[b].x, top(by[a].row) + CARD / 2));
      const homes = {};
      people.forEach((p) => { const ps = par(p.id).filter((x) => by[x]); if (ps.length) (homes[ps.slice().sort().join("+")] = homes[ps.slice().sort().join("+")] || { ps, ch: [] }).ch.push(p); });
      Object.values(homes).forEach(({ ps, ch }) => {
        const x = ps.reduce((s, id) => s + by[id].x, 0) / ps.length, row = Math.max(...ps.map((id) => by[id].row));
        const y0 = top(row) + (ps.length > 1 ? CARD / 2 : CARD), bus = top(row) + CARD + (PITCH - CARD) / 2, xs = ch.map((c) => c.x).concat(x);
        lines.push(drop(x, y0, bus), flat(Math.min(...xs), Math.max(...xs), bus));
        ch.forEach((c) => lines.push(drop(c.x, bus, top(c.row))));
      });
      const vowel = (s) => /^[aàâeéèêiîoôuœ]/i.test(s);
      const mix = (a) => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
      const start = by[L.start] ? L.start : (people[0] || {}).id || "";
      return {
        people, lines, height: top(rows) + CARD, stages: L.stages || [], stage: 1, start, startName: (by[start] || {}).name || "",
        me: "", pick: "", hide: false, rels: {},
        init() { this.become(start); this.$watch("stage", () => { if (this.quiz) this.startQuiz(); }); },
        get cur() { return this.stages[this.stage - 1] || {}; },
        get meP() { return by[this.me] || {}; },
        term(p) { return (p && T[this.rels[p.id]]) || null; },   // the word for what p is to moi
        shown(p) { const t = this.term(p); return !!t && (t.stage || 1) <= this.stage; },   // is that word within the slider's reach
        poss(t, p) { return (p.g === "f" && !vowel(t.fr) ? "ma " : "mon ") + t.fr; },   // mon arrière-grand-mère: "ma" becomes "mon" before a vowel
        art(t, p) { return (vowel(t.fr) ? "l’" : p.g === "f" ? "la " : "le ") + t.fr; },
        de(name) { return (/^[aeiouyéèh]/i.test(name) ? "d’" : "de ") + name; },
        pos(p) { return "left:" + pc(p.x || 0) + ";top:" + top(p.row) + "px"; },
        word(p) {
          if (p.id === this.me) return "moi";
          if (!this.shown(p)) return "";
          if (this.quiz ? !this.done.includes(p.id) : this.hide) return "• • •";
          return this.poss(this.term(p), p);
        },
        cardClass(p) {
          if (p.id === this.me) return "ft-me";
          const c = [this.shown(p) ? "ft-" + p.g : "ft-dim"];
          if (!this.quiz && p.id === this.pick) c.push("ft-sel");
          if (this.quiz && this.done.includes(p.id)) c.push("ft-good");
          if (this.bad === p.id) c.push("ft-bad");
          return c.join(" ");
        },
        hear(t) { if (t && t.audio) playWord(t.audio); },
        tap(p) {
          if (this.quiz) return this.answer(p);
          if (p.id === this.me) { this.pick = ""; return; }
          if (p.id === this.pick) return this.become(p.id);
          this.pick = p.id;
          this.hear(this.term(p));
        },
        become(id) {
          const r = {};
          people.forEach((p) => { const k = kind(id, p.id); if (k) r[p.id] = k + "_" + p.g; });
          this.me = id; this.pick = ""; this.rels = r;
          this.$nextTick(() => {   // on a narrow screen the tree scrolls sideways: bring moi to the middle
            const s = this.$refs.scroll, el = s && s.querySelector(".ft-me");
            if (el && s.scrollWidth > s.clientWidth) s.scrollTo({ left: el.offsetLeft - s.clientWidth / 2, behavior: "smooth" });
          });
        },
        /* the picked person and moi, said both ways: "Claire est la tante de Léa." / "Léa est la nièce de Claire." */
        get info() {
          const p = by[this.pick], m = this.meP;
          if (!p || p.id === this.me) return null;
          const t = this.term(p), back = T[kind(p.id, m.id) + "_" + m.g];
          return {
            p, t, mine: t ? this.poss(t, p) : "", en: t ? "my " + t.en : "",
            fr1: t ? p.name + " est " + this.art(t, p) + " " + this.de(m.name) + "." : "", en1: t ? p.name + " is " + m.name + "’s " + t.en + "." : "",
            fr2: back ? m.name + " est " + this.art(back, m) + " " + this.de(p.name) + "." : "", en2: back ? m.name + " is " + p.name + "’s " + back.en + "." : "",
          };
        },
        /* Quiz: "Trouvez : la tante de Léa". Tap the person; anyone who is that for moi is right. */
        quiz: false, q: null, todo: [], asked: 0, total: 0, first: 0, missed: false, done: [], bad: "", last: null,
        startQuiz() {
          const keys = [...new Set(people.filter((p) => p.id !== this.me && this.shown(p)).map((p) => this.rels[p.id]))];
          this.quiz = true; this.pick = ""; this.todo = mix(keys); this.total = keys.length; this.asked = 0; this.first = 0; this.done = []; this.last = null;
          this.nextQ();
        },
        stopQuiz() { this.quiz = false; this.q = null; this.done = []; this.last = null; this.bad = ""; },
        nextQ() {
          const key = this.todo[this.asked], p = people.find((x) => this.rels[x.id] === key);
          this.missed = false; this.bad = "";
          if (!key || !p) { this.q = null; return; }
          this.asked++;
          this.q = { key, text: this.art(T[key], p) + " " + this.de(this.meP.name), en: T[key].en, open: true };
        },
        answer(p) {
          const q = this.q;
          if (!q || !q.open || p.id === this.me || this.done.includes(p.id)) return;
          if (this.rels[p.id] !== q.key) { this.missed = true; this.bad = p.id; setTimeout(() => { if (this.bad === p.id) this.bad = ""; }, 400); return; }
          q.open = false;
          if (!this.missed) this.first++;
          this.done = this.done.concat(people.filter((x) => this.rels[x.id] === q.key).map((x) => x.id));
          this.last = { name: p.name, text: q.text, en: q.en };
          this.hear(T[q.key]);
          setTimeout(() => { if (this.quiz && this.q === q) this.nextQ(); }, 900);
        },
      };
    });

    /* ---- quiz: multiple choice with the reason for each answer ---- */
    Alpine.data("quiz", () => ({
      qs: L.questions || [], i: 0, pick: null, score: 0, over: false,
      get q() { return this.qs[this.i] || {}; },
      choose(k) { if (this.pick !== null) return; this.pick = k; if (k === this.q.answer) this.score++; if (this.q.n) play(this.q.n); },
      next() { if (this.i + 1 >= this.qs.length) this.over = true; else { this.i++; this.pick = null; } },
      again() { this.i = 0; this.pick = null; this.score = 0; this.over = false; },
    }));

    /* ---- "done" ticks, kept on this device only (no account) ---- */
    Alpine.data("progress", (id) => ({
      id, on: false,
      init() { try { this.on = !!JSON.parse(localStorage.getItem("done") || "{}")[id]; } catch (e) {} },
      toggle() { this.on = !this.on; try { const d = JSON.parse(localStorage.getItem("done") || "{}"); this.on ? (d[id] = 1) : delete d[id]; localStorage.setItem("done", JSON.stringify(d)); } catch (e) {} },
    }));
  });

  /* index pages: tick the lessons already done on this device */
  document.addEventListener("DOMContentLoaded", () => {
    let d = {}; try { d = JSON.parse(localStorage.getItem("done") || "{}"); } catch (e) {}
    document.querySelectorAll("[data-lesson]").forEach((el) => { if (d[el.dataset.lesson]) el.classList.add("is-done"); });
    /* card pages (expression design): grey out the Play buttons while the audio is pending */
    if (typeof AUD_EXT !== "undefined" && /pending/.test(AUD_EXT)) document.body.classList.add("audio-pending");
  });
})();

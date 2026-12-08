import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
gsap.registerPlugin(ScrollTrigger);

const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const root = document.documentElement;
function rand(seed) { let s = seed; return () => (s = (s * 16807) % 2147483647) / 2147483647; }
const lerp = (a, b, t) => a + (b - a) * t;
const clamp01 = v => Math.max(0, Math.min(1, v));
const ramp = (v, a, b) => clamp01((v - a) / (b - a));
const easeOut = t => 1 - Math.pow(1 - t, 3);
const $ = (q, el = document) => el.querySelector(q);
const $$ = (q, el = document) => [...el.querySelectorAll(q)];
const CRUDE = '#0e0c0a';

/* ---------------- data from the page ---------------- */
const EDITIONS = $$('svg.brentline circle').map(c => {
  const t = (c.querySelector('title') || {}).textContent || '';
  const m = t.match(/^(\w+) (\d{4}) edition: Brent \$(\d+)/);
  return m ? { el: c, month: m[1].slice(0, 3), year: m[2], price: +m[3], r: +c.getAttribute('r') } : null;
}).filter(Boolean);
const LAST = EDITIONS[EDITIONS.length - 1] || { price: 84, month: 'Jul', year: '2026' };

/* ---------------- page decoration (no WebGL needed) ---------------- */
function decorate() {
  const story = $('#story');
  // dark chapters
  [story, $('#backdrop'), $('#explore')].forEach(el => el && el.classList.add('crude'));
  // ticker under the hero
  if (story && EDITIONS.length) {
    const items = EDITIONS.map((e, i) => {
      const prev = i ? EDITIONS[i - 1].price : e.price; const up = e.price > prev ? '▲' : e.price < prev ? '▼' : '•';
      return '<span>' + e.month + ' ' + e.year + ' <b>Brent $' + e.price + '</b> <i class="' + (up === '▲' ? 'up' : up === '▼' ? 'dn' : '') + '">' + up + '</i></span>';
    });
    items.splice(31, 0, '<span class="ven">Venezuela Jul 2015 <b>Big Mac $0.67</b> <i class="dn">▼</i></span>');
    items.splice(30, 0, '<span class="ven">Venezuela Jan 2015 <b>Big Mac $2.53</b></span>');
    const tk = document.createElement('div'); tk.className = 'ticker'; tk.setAttribute('aria-hidden', 'true');
    tk.innerHTML = '<div class="tk-track">' + items.join('') + items.join('') + '</div>';
    story.appendChild(tk);
  }
  // dripping bottom edges on the dark chapters
  [story, $('#backdrop'), $('#explore'), $('.conclusion')].forEach((el, k) => {
    if (!el) return;
    const r = rand(11 + k * 7); let d = 'M0 0 H1200 V8 ';
    let x = 1200;
    while (x > 0) {
      const w = 18 + r() * 60, len = r() < 0.35 ? 30 + r() * 70 : 6 + r() * 14, nx = Math.max(0, x - w);
      const mid = (x + nx) / 2, bw = Math.min(10, w / 3);
      d += 'L' + (mid + bw).toFixed(1) + ' 8 C' + (mid + bw * 0.6).toFixed(1) + ' ' + (8 + len * 0.6).toFixed(1) + ' ' + (mid + bw * 1.1).toFixed(1) + ' ' + (8 + len).toFixed(1) + ' ' + mid.toFixed(1) + ' ' + (8 + len).toFixed(1) +
        ' C' + (mid - bw * 1.1).toFixed(1) + ' ' + (8 + len).toFixed(1) + ' ' + (mid - bw * 0.6).toFixed(1) + ' ' + (8 + len * 0.6).toFixed(1) + ' ' + (mid - bw).toFixed(1) + ' 8 L' + nx.toFixed(1) + ' 8 ';
      x = nx - 4 - r() * 30;
    }
    d += 'L0 8 Z';
    const edge = document.createElement('div'); edge.className = 'oiledge'; edge.setAttribute('aria-hidden', 'true');
    edge.innerHTML = '<svg viewBox="0 0 1200 110" preserveAspectRatio="none"><path d="' + d + '"/></svg>';
    el.appendChild(edge);
    if (!reduce) gsap.fromTo(edge.querySelector('svg'), { scaleY: 0.25 }, { scaleY: 1, ease: 'none', transformOrigin: '50% 0', scrollTrigger: { trigger: edge, start: 'top bottom', end: 'top 30%', scrub: true } });
  });
  // figure steps become burger layers; interactive ones become side orders
  const names = ['Top bun', 'Patty', 'Cheese', 'Bottom bun'];
  $$('#findings .step').forEach((st, i) => {
    const no = $('.stepno', st); if (!no) return;
    no.innerHTML = '<span class="bslot"></span><span class="lyr">' + (names[i] || '') + '</span><span class="num">0' + (i + 1) + '</span>';
    const card = $('.finding', st);
    if (card && !reduce) gsap.from(card, { x: -70, rotate: -1.6, opacity: 0, duration: 0.9, ease: 'power3.out', scrollTrigger: { trigger: st, start: 'top 70%', toggleActions: 'play none none reverse' } });
  });
  $$('#explore .interhead').forEach((h, i) => {
    const t = document.createElement('span'); t.className = 'side'; t.textContent = 'Side order · 0' + (i + 5); h.prepend(t);
  });
  // explore: a drive-thru menu board that serves one side order at a time
  const ex = $('#explore'), inters = ex ? $$('.inter', ex) : [];
  if (inters.length === 2) {
    const meta = [{ tag: '55 economies', sub: 'Pick economies and follow their gaps through 2008, 2011-14 and 2022' }, { tag: 'Year by year', sub: 'Press Play and watch exporters and importers drift, bubble size = oil use' }];
    const board = document.createElement('div'); board.className = 'menuboard';
    board.innerHTML = '<div class="mb-head"><span class="mb-kicker">Drive-thru · order one, then the other</span><span class="mb-title">Side orders</span></div><div class="mb-items" role="group" aria-label="Choose an interactive figure"></div>';
    const holder = $('.mb-items', board);
    const tray = document.createElement('div'); tray.className = 'tray';
    inters.forEach((it, i) => {
      const h = $('h3', it), btn = document.createElement('button');
      btn.type = 'button'; btn.className = 'mb-item'; btn.setAttribute('aria-pressed', i === 0 ? 'true' : 'false');
      btn.innerHTML = '<span class="mb-no">0' + (i + 5) + '</span><span class="mb-name">' + (h ? h.textContent : 'Figure ' + (i + 5)) + '<small>' + meta[i].sub + '</small></span><span class="mb-tag">' + meta[i].tag + '</span>';
      btn.addEventListener('click', () => serve(i, true));
      holder.appendChild(btn); it.classList.toggle('off', i !== 0);
    });
    const chapter = $('.chapter', ex); chapter.after(board); board.after(tray); inters.forEach(it => tray.appendChild(it));
    let curI = 0;
    function serve(i, anim) {
      if (i === curI) return; curI = i;
      $$('.mb-item', holder).forEach((b, k) => b.setAttribute('aria-pressed', k === i ? 'true' : 'false'));
      inters.forEach((it, k) => it.classList.toggle('off', k !== i));
      if (anim && !reduce) gsap.fromTo(inters[i], { y: 60, rotate: -1.2, opacity: 0 }, { y: 0, rotate: 0, opacity: 1, duration: 0.7, ease: 'back.out(1.4)' });
      ScrollTrigger.refresh();
    }
    if (!reduce) gsap.from($$('.mb-item', holder), { y: 30, opacity: 0, stagger: 0.12, duration: 0.6, ease: 'power3.out', scrollTrigger: { trigger: board, start: 'top 80%' } });
  }
  // stats count up
  $$('.stat b').forEach(b => {
    const txt = b.textContent.trim(); if (!/^[\d,]+$/.test(txt) || reduce) return;
    const n = +txt.replace(/,/g, ''), o = { v: 0 }; b.textContent = '0';
    ScrollTrigger.create({ trigger: b, start: 'top 92%', once: true, onEnter: () => gsap.to(o, { v: n, duration: 1.4, ease: 'power3.out', onUpdate: () => { b.textContent = Math.round(o.v).toLocaleString('en-US'); } }) });
  });
  // a slot for the burger at the end
  const con = $('.conclusion .wrap > div');
  if (con) { const s = document.createElement('div'); s.className = 'bslot-end'; con.appendChild(s); }
  // bridges become oil puddles
  $$('#findings .bridge').forEach(b => {
    const p = document.createElement('span'); p.className = 'puddle'; p.setAttribute('aria-hidden', 'true');
    p.innerHTML = '<svg viewBox="0 0 800 200" preserveAspectRatio="none"><defs><radialGradient id="pg" cx=".38" cy=".3" r=".8"><stop offset="0" stop-color="#3b3631"/><stop offset=".35" stop-color="#14110e"/><stop offset="1" stop-color="#050403"/></radialGradient></defs><path fill="url(#pg)" d="M70 96 C40 40 170 18 290 30 C380 8 520 14 610 34 C720 30 790 70 760 112 C790 160 690 190 560 176 C470 196 330 192 240 178 C130 190 20 160 70 96Z"/><ellipse cx="300" cy="62" rx="120" ry="9" fill="#fff" opacity=".10"/><ellipse cx="560" cy="58" rx="60" ry="5" fill="#fff" opacity=".08"/></svg>';
    b.prepend(p);
  });
}

/* ---------------- fuel gauge in the oil backdrop ---------------- */
function buildGauge() {
  const host = $('#backdrop .chapter'); if (!host || !EDITIONS.length) return;
  const MAX = 140, A0 = -120, A1 = 120;
  const ang = p => A0 + (A1 - A0) * Math.min(p, MAX) / MAX;
  const pt = (a, r) => { const t = (a - 90) * Math.PI / 180; return [60 + r * Math.cos(t), 62 + r * Math.sin(t)]; };
  const arc = (a, b, r) => { const [x0, y0] = pt(a, r), [x1, y1] = pt(b, r); return 'M' + x0.toFixed(1) + ' ' + y0.toFixed(1) + ' A' + r + ' ' + r + ' 0 ' + (b - a > 180 ? 1 : 0) + ' 1 ' + x1.toFixed(1) + ' ' + y1.toFixed(1); };
  let ticks = '';
  for (let p = 0; p <= 140; p += 20) { const [x0, y0] = pt(ang(p), 44), [x1, y1] = pt(ang(p), 50), [tx, ty] = pt(ang(p), 35); ticks += '<line x1="' + x0 + '" y1="' + y0 + '" x2="' + x1 + '" y2="' + y1 + '"/>' + '<text x="' + tx + '" y="' + (ty + 3) + '">' + p + '</text>'; }
  const g = document.createElement('div'); g.className = 'gauge'; g.setAttribute('aria-live', 'polite');
  g.innerHTML = '<svg viewBox="0 0 120 92" aria-hidden="true">' +
    '<path d="' + arc(A0, A1, 50) + '" class="g-track"/>' +
    '<path d="' + arc(ang(70), ang(85), 50) + '" class="g-band"/>' +
    '<path d="' + arc(ang(90), A1, 50) + '" class="g-hot"/>' +
    '<g class="g-ticks">' + ticks + '</g>' +
    '<g class="g-needle"><path d="M58 62 L60 18 L62 62 Z"/><circle cx="60" cy="62" r="5"/></g>' +
    '<text x="12" y="88" class="g-ef">E</text><text x="102" y="88" class="g-ef">F</text></svg>' +
    '<div class="g-read"><span>Brent, 30-day avg</span><b>$' + LAST.price + '</b><span class="g-date">' + LAST.month + ' ' + LAST.year + '</span></div>';
  host.appendChild(g);
  const needle = $('.g-needle', g), val = $('b', g), date = $('.g-date', g);
  const cur = { p: LAST.price };
  const draw = () => { needle.setAttribute('transform', 'rotate(' + ang(cur.p).toFixed(2) + ' 60 62)'); val.textContent = '$' + Math.round(cur.p); g.classList.toggle('hot', cur.p >= 90); };
  draw();
  let shown = null;
  const setTo = (d, i) => {
    if (shown === d) return; shown = d;
    gsap.to(cur, { p: d.price, duration: reduce ? 0 : 0.4, ease: 'power2.out', onUpdate: draw });
    date.textContent = d.month + ' ' + d.year + (i != null ? '  ·  ' + (i + 1) + '/' + EDITIONS.length : '');
    EDITIONS.forEach(o => { o.el.setAttribute('r', o.r); o.el.classList.remove('bnow'); });
    if (i != null) { d.el.setAttribute('r', d.r + 3); d.el.classList.add('bnow'); }
  };
  const bd = $('#backdrop');
  const canPin = innerWidth >= 900;
  const fits = bd.offsetHeight < innerHeight - 70;
  ScrollTrigger.create({
    trigger: bd, start: canPin ? (fits ? 'top top+=68' : 'bottom bottom') : 'top 55%', end: canPin ? '+=1200' : 'bottom 45%', pin: canPin,
    onUpdate: self => { const i = Math.min(EDITIONS.length - 1, Math.floor(self.progress * EDITIONS.length)); setTo(EDITIONS[i], i); },
    onLeave: () => setTo(LAST, null), onLeaveBack: () => setTo(LAST, null)
  });
}

/* ---------------- the 3D layer: burger + barrel over the whole page ---------------- */
function webglOK() { try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch (e) { return false; } }

function build3D() {
  const plate = $('#story .plate'); if (!plate) return false;
  const W = () => innerWidth, H = () => innerHeight;
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 1.75));
  renderer.setSize(W(), H());
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.85;
  renderer.domElement.className = 'stage3d'; renderer.domElement.setAttribute('aria-hidden', 'true');
  document.body.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = 0.55;
  const camera = new THREE.OrthographicCamera(0, W(), 0, -H(), -3000, 3000);
  camera.position.z = 1000;
  const key = new THREE.DirectionalLight(0xfff1dc, 1.7); key.position.set(0.4, 0.8, 0.6); scene.add(key);
  const rim = new THREE.DirectionalLight(0xffc27a, 0.9); rim.position.set(-0.6, 0.3, -0.5); scene.add(rim);
  scene.add(new THREE.AmbientLight(0xffffff, 0.25));

  const R = 1.6, rnd = rand(7);
  // bun from a lathe profile; dome = top bun, flat = bottom/club bun
  function bun(h, dome, flatTop) {
    const pts = [], n = 28;
    for (let i = 0; i <= n; i++) {
      const a = (i / n) * Math.PI / 2;
      // bottom edge rounded, top domed
      if (dome) pts.push(new THREE.Vector2(R * Math.cos(a) * (1 - 0.06 * Math.sin(a * 2)), h * Math.sin(a)));
      else pts.push(new THREE.Vector2(R * (0.93 + 0.07 * Math.cos(a * 2 - Math.PI / 2 + Math.PI / 2)), h * i / n));
    }
    if (!dome) {
      // rounded cylinder: inset top and bottom edges
      pts.length = 0;
      for (let i = 0; i <= n; i++) { const t = i / n; const y = h * t; const r = R * (0.96 + 0.04 * Math.sin(Math.PI * t)); pts.push(new THREE.Vector2(r, y)); }
      pts.unshift(new THREE.Vector2(0.001, 0)); pts.push(new THREE.Vector2(0.001, h));
    } else {
      pts.unshift(new THREE.Vector2(0.001, 0)); pts.push(new THREE.Vector2(0.001, h));
    }
    const g = new THREE.LatheGeometry(pts, 96);
    // vertex colour: toasted top, pale cut side
    const col = [], c1 = new THREE.Color(dome ? '#9c4a17' : '#b9722f'), c2 = new THREE.Color('#e3b56e');
    const pos = g.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      const y = pos.getY(i) / h; const c = c2.clone().lerp(c1, dome ? Math.pow(y, 0.6) : (flatTop ? y * 0.5 : 0.35));
      col.push(c.r, c.g, c.b);
    }
    g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    g.computeVertexNormals();
    const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.55, metalness: 0 }));
    const grp = new THREE.Group(); grp.add(m); grp.userData.h = h;
    if (dome) {
      const seeds = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 8), new THREE.MeshStandardMaterial({ color: '#f4e6bf', roughness: 0.45 }), 70);
      const o = new THREE.Object3D(), up = new THREE.Vector3(0, 1, 0);
      for (let i = 0; i < 70; i++) {
        const th = rnd() * Math.PI * 2, a = Math.acos(Math.sqrt(rnd()) * 0.92); // bias towards the top
        const r = R * Math.sin(a) * 0.99, y = h * Math.cos(a) + 0.01;
        const nrm = new THREE.Vector3(Math.cos(th) * Math.sin(a) / R, Math.cos(a) / h, Math.sin(th) * Math.sin(a) / R).normalize();
        o.position.set(Math.cos(th) * r, y, Math.sin(th) * r);
        o.quaternion.setFromUnitVectors(up, nrm); o.rotateY(rnd() * Math.PI);
        o.scale.set(0.075, 0.03, 0.04); o.updateMatrix(); seeds.setMatrixAt(i, o.matrix);
      }
      grp.add(seeds);
    }
    return grp;
  }
  function patty() {
    const h = 0.34, g = new THREE.CylinderGeometry(R * 1.02, R * 1.03, h, 96, 6, false);
    const p = g.attributes.position, v = new THREE.Vector3();
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i);
      const th = Math.atan2(v.z, v.x), r = Math.hypot(v.x, v.z);
      const n = Math.sin(th * 9 + v.y * 6) * 0.025 + Math.sin(th * 23) * 0.015 + (rnd() - 0.5) * 0.03;
      if (r > 0.01) { const k = (r + n) / r; v.x *= k; v.z *= k; }
      v.y += (rnd() - 0.5) * 0.03 * (r / R);
      p.setXYZ(i, v.x, v.y + h / 2, v.z);
    }
    g.computeVertexNormals();
    const grp = new THREE.Group();
    grp.add(new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: '#3a1f12', roughness: 0.95 })));
    grp.userData.h = h; return grp;
  }
  function cheese() {
    const g = new THREE.PlaneGeometry(R * 1.8, R * 1.8, 40, 40); g.rotateX(-Math.PI / 2); g.rotateY(0.5);
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), z = p.getZ(i), d = Math.hypot(x, z), over = Math.max(0, d - R * 0.95);
      p.setY(i, 0.03 - over * 0.9 - over * over * 1.2);
    }
    g.computeVertexNormals();
    const grp = new THREE.Group();
    grp.add(new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: '#f0a21e', roughness: 0.4, side: THREE.DoubleSide })));
    grp.userData.h = 0.05; return grp;
  }
  function lettuce() {
    const g = new THREE.CircleGeometry(R * 1.12, 160, 0); // will be re-tesselated via rings
    const ring = new THREE.RingGeometry(0.01, R * 1.12, 160, 6); ring.rotateX(-Math.PI / 2);
    const p = ring.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), z = p.getZ(i), r = Math.hypot(x, z), th = Math.atan2(z, x);
      const t = r / (R * 1.12);
      p.setY(i, 0.06 + Math.sin(th * 17) * 0.07 * t * t + Math.sin(th * 5 + 1) * 0.03 * t - t * t * 0.08);
    }
    ring.computeVertexNormals(); g.dispose();
    const grp = new THREE.Group();
    grp.add(new THREE.Mesh(ring, new THREE.MeshStandardMaterial({ color: '#4f8f25', roughness: 0.55, side: THREE.DoubleSide })));
    grp.userData.h = 0.12; return grp;
  }



  /* burger */
  const burger = new THREE.Group(); scene.add(burger);
  const tiltG = new THREE.Group(); burger.add(tiltG); tiltG.rotation.x = 0.38;
  const spin = new THREE.Group(); tiltG.add(spin);
  const layers = [bun(0.42, false, true), patty(), cheese(), lettuce(), bun(0.3, false, false), patty(), lettuce(), bun(1.05, true)];
  let yy = 0; const base = [];
  layers.forEach(l => { base.push(yy); yy += l.userData.h; spin.add(l); });
  const STACK = yy;

  // oil poured over the top bun, with runs down the side
  const capH = 1.05, CAP_T = 96, CAP_S = 22;
  const capGeo = new THREE.BufferGeometry();
  const capPos = new Float32Array((CAP_T + 1) * (CAP_S + 1) * 3);
  const capIdx = [];
  for (let i = 0; i < CAP_T; i++) for (let j = 0; j < CAP_S; j++) { const a = i * (CAP_S + 1) + j, b = (i + 1) * (CAP_S + 1) + j; capIdx.push(a, b, a + 1, b, b + 1, a + 1); }
  capGeo.setIndex(capIdx); capGeo.setAttribute('position', new THREE.BufferAttribute(capPos, 3));
  const capR = rand(3), reach = [];
  for (let i = 0; i <= CAP_T; i++) { const th = i / CAP_T * Math.PI * 2; reach.push(0.62 + 0.08 * Math.sin(th * 3 + 1) + 0.04 * Math.sin(th * 5)); }
  [8, 27, 45, 61, 80].forEach(c => { const L = 0.3 + capR() * 0.5; for (let k = -4; k <= 4; k++) { const i = (c + k + CAP_T) % CAP_T; reach[i] = Math.max(reach[i], 0.62 + L * Math.pow(Math.cos(k / 4.6 * Math.PI / 2), 1.5)); } });
  reach[CAP_T] = reach[0];
  function setCap(g) {
    for (let i = 0; i <= CAP_T; i++) {
      const th = i / CAP_T * Math.PI * 2;
      for (let j = 0; j <= CAP_S; j++) {
        const a = Math.min(Math.PI / 2 + 0.25, reach[i] * g * j / CAP_S * 1.25);
        let r, y;
        if (a <= Math.PI / 2) { r = R * Math.sin(a) * (1 - 0.06 * Math.sin((Math.PI / 2 - a) * 2)); y = capH * Math.cos(a); }
        else { r = R * 0.995; y = -(a - Math.PI / 2) * 0.9; }
        const k = (r * 1.012 + 0.008);
        const o = (i * (CAP_S + 1) + j) * 3; capPos[o] = Math.cos(th) * k; capPos[o + 1] = y + 0.012; capPos[o + 2] = Math.sin(th) * k;
      }
    }
    capGeo.attributes.position.needsUpdate = true; capGeo.computeVertexNormals();
  }
  setCap(0.001);
  const oilMat = new THREE.MeshPhysicalMaterial({ color: '#070605', roughness: 0.1, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.04, envMapIntensity: 0.9, side: THREE.DoubleSide });
  const cap = new THREE.Mesh(capGeo, oilMat); layers[7].add(cap);

  // soft contact shadow under the burger
  const sc = document.createElement('canvas'); sc.width = sc.height = 128;
  { const c = sc.getContext('2d'), gr = c.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(0,0,0,.6)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = gr; c.fillRect(0, 0, 128, 128); }
  const shadow = new THREE.Mesh(new THREE.PlaneGeometry(5, 5), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(sc), transparent: true, depthWrite: false }));
  shadow.rotation.x = -Math.PI / 2; shadow.position.y = -0.05; spin.parent.add(shadow);

  /* barrel */
  const tex = document.createElement('canvas'); tex.width = 1024; tex.height = 512;
  { const c = tex.getContext('2d'); c.fillStyle = '#b8261a'; c.fillRect(0, 0, 1024, 512);
    for (let i = 0; i < 3000; i++) { c.fillStyle = 'rgba(0,0,0,' + (Math.random() * 0.06) + ')'; c.fillRect(Math.random() * 1024, Math.random() * 512, 2 + Math.random() * 6, 1 + Math.random() * 3); }
    c.fillStyle = '#e9e0cc'; c.font = 'bold 62px "Courier New", monospace'; c.textAlign = 'center'; c.textBaseline = 'middle';
    c.fillText('BRENT CRUDE', 256, 230); c.fillText('BRENT CRUDE', 768, 230);
    c.font = 'bold 34px "Courier New", monospace'; c.fillText('42 GAL · 159 L', 256, 300); c.fillText('42 GAL · 159 L', 768, 300);
    c.fillStyle = 'rgba(0,0,0,.35)'; c.fillRect(0, 0, 1024, 10); c.fillRect(0, 502, 1024, 10); }
  const btex = new THREE.CanvasTexture(tex); btex.colorSpace = THREE.SRGBColorSpace;
  const barrel = new THREE.Group(); scene.add(barrel);
  const bTilt = new THREE.Group(); barrel.add(bTilt);
  const bSpin = new THREE.Group(); bTilt.add(bSpin);
  const BR = 0.78, BH = 2.3;
  const bodyPts = []; for (let i = 0; i <= 24; i++) { const t = i / 24; bodyPts.push(new THREE.Vector2(BR * (1 + 0.05 * Math.sin(Math.PI * t)), -BH / 2 + BH * t)); }
  const body = new THREE.Mesh(new THREE.LatheGeometry(bodyPts, 64), new THREE.MeshStandardMaterial({ map: btex, metalness: 0.35, roughness: 0.45, side: THREE.DoubleSide }));
  bSpin.add(body);
  const ribMat = new THREE.MeshStandardMaterial({ color: '#7d170f', metalness: 0.5, roughness: 0.4 });
  [-0.38, 0.38].forEach(y => { const t = new THREE.Mesh(new THREE.TorusGeometry(BR * 1.045, 0.045, 10, 64), ribMat); t.rotation.x = Math.PI / 2; t.position.y = y; bSpin.add(t); });
  [-BH / 2, BH / 2].forEach(y => { const t = new THREE.Mesh(new THREE.TorusGeometry(BR * 1.0, 0.05, 10, 64), ribMat); t.rotation.x = Math.PI / 2; t.position.y = y; bSpin.add(t); });
  const bottom = new THREE.Mesh(new THREE.CircleGeometry(BR, 48), ribMat); bottom.rotation.x = Math.PI / 2; bottom.position.y = -BH / 2; bSpin.add(bottom);
  const inside = new THREE.Mesh(new THREE.CircleGeometry(BR * 0.98, 48), oilMat); inside.rotation.x = -Math.PI / 2; inside.position.y = BH / 2 - 0.25; bSpin.add(inside);
  const mouth = new THREE.Object3D(); mouth.position.set(0, BH / 2, 0); bTilt.add(mouth);

  /* stream of oil (a vertical tube we stretch every frame) */
  const stream = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 1, 16, 1, true), oilMat);
  scene.add(stream); stream.visible = false;
  const blobs = []; for (let i = 0; i < 6; i++) { const b = new THREE.Mesh(new THREE.SphereGeometry(1, 14, 10), oilMat); b.visible = false; scene.add(b); blobs.push(b); }

  /* hero labels */
  const defs = [
    { layer: 7, k: 'Local menu price', v: '132 bolívares, same menu' },
    { layer: 5, k: '÷ Exchange rate', v: '52 → 197 Bs per dollar' },
    { layer: 4, k: '= Dollar price', v: '$2.53 → $0.67' },
    { layer: 1, k: 'vs. the US Big Mac', v: '= valuation gap' },
    { layer: 0, k: '+ Oil?', v: 'That is our question', oil: true }
  ];
  const lw = document.createElement('div'); lw.className = 'burger-labels'; lw.setAttribute('aria-hidden', 'true');
  defs.forEach(d => { const el = document.createElement('div'); el.className = 'blabel' + (d.oil ? ' oil' : ''); el.innerHTML = '<i></i><span><b>' + d.k + '</b><small>' + d.v + '</small></span>'; lw.appendChild(el); d.el = el; d.line = $('i', el); });
  document.body.appendChild(lw);
  const sr = document.createElement('p'); sr.className = 'sr-only';
  sr.textContent = 'Illustration: an oil barrel pours crude over a burger. Scrolling splits the burger into layers: local menu price, divided by the exchange rate, gives the dollar price; compared with the US price this is the valuation gap. Our question is whether oil is part of that mix.';
  plate.appendChild(sr);
  const hint = document.createElement('span'); hint.className = 'plate-hint'; hint.textContent = 'Drag to turn · scroll to take it apart'; plate.appendChild(hint);

  /* state */
  const S = { p: 0, intro: 0, pourHero: 0, rotY: -0.6, velY: 0.004, scrollV: 0 };
  const bridges = $$('#findings .bridge').map(el => ({ el, t: 0, pud: $('.puddle', el) }));
  bridges.forEach(b => {
    ScrollTrigger.create({ trigger: b.el, start: 'top 92%', end: 'top 30%', scrub: 0.4, onUpdate: self => { b.t = self.progress; } });
  });
  const steps = $$('#findings .step');
  const lift = [7, 5, 2, 0];
  const cur = { x: 0, y: 0, s: 80, lifted: -1, liftK: 0, bx: 0, by: 0, bs: 40, bz: 0, init: false };

  // drag the burger in the hero
  let dragging = false, lastX = 0;
  plate.addEventListener('pointerdown', e => { dragging = true; lastX = e.clientX; plate.setPointerCapture(e.pointerId); plate.classList.add('grab'); });
  plate.addEventListener('pointermove', e => { if (!dragging) return; const dx = e.clientX - lastX; lastX = e.clientX; S.rotY += dx * 0.01; S.velY = dx * 0.001; });
  const end = () => { dragging = false; plate.classList.remove('grab'); };
  plate.addEventListener('pointerup', end); plate.addEventListener('pointercancel', end);
  let lastScroll = scrollY; addEventListener('scroll', () => { S.scrollV += scrollY - lastScroll; lastScroll = scrollY; }, { passive: true });

  const v = new THREE.Vector3();
  const toScreen = o => { o.getWorldPosition(v); return [v.x, -v.y]; };
  function rectOf(el) { const r = el.getBoundingClientRect(); return r; }

  let t0 = performance.now(), time = 0;
  function frame(now) {
    const dt = Math.min(0.05, (now - t0) / 1000); t0 = now; time += dt;
    const w = W(), h = H(), narrow = w < 900;
    if (!dragging) { S.rotY += S.velY; S.velY += (0.004 - S.velY) * 0.02; }
    S.scrollV *= 0.9;

    /* ---- where should the burger be? ---- */
    let target = null, mode = 'hero';
    const pr = rectOf(plate);
    const endSlot = $('.bslot-end'); const er = endSlot && rectOf(endSlot);
    let active = -1;
    steps.forEach((st, i) => { const r = st.getBoundingClientRect(); if (r.top < h * 0.62 && r.bottom > h * 0.25) active = i; });
    const fr = $('#findings').getBoundingClientRect();
    if (er && er.top < h * 0.85 && er.bottom > 0) { mode = 'end'; target = { x: er.left + er.width / 2, y: er.top + er.height * 0.62, s: Math.min(er.width, er.height) / (2 * R * 1.25) }; }
    else if (!narrow && fr.top < h * 0.55 && fr.bottom > h * 0.4) {
      mode = 'fig'; if (active < 0) active = cur.lastActive != null ? cur.lastActive : 0; cur.lastActive = active;
      const sl = $('.bslot', steps[active]).getBoundingClientRect();
      target = { x: sl.left + sl.width * 0.42, y: sl.top + sl.height * 0.7, s: sl.width / (2 * R * 1.75) };
    } else if (pr.bottom > -200) {
      mode = 'hero'; target = { x: pr.left + pr.width * 0.5, y: pr.top + pr.height * 0.76, s: Math.min(pr.width * 0.3, pr.height * 0.22) / R };
    } else if (fr.top >= h * 0.55) { mode = 'gone'; target = { x: pr.left + pr.width * 0.5, y: Math.min(-260, pr.top + pr.height * 0.66), s: Math.min(pr.width * 0.36, pr.height * 0.3) / R }; }
    else { mode = 'gone'; target = { x: -300, y: h * 0.5, s: 40 }; }

    const p = mode === 'hero' ? S.p : 0;
    const sp = ramp(p, 0, 0.4);
    if (mode === 'hero') { target.x += lerp(0, -(narrow ? 0.9 : 1.0) * R * target.s * 0.9, sp); target.s *= lerp(1, 0.78, sp); target.y += lerp(0, (narrow ? 1.2 : 1.6) * target.s, sp); }
    const k = !cur.init || mode === 'hero' ? 1 : 0.14; cur.init = true;
    cur.x = lerp(cur.x, target.x, k); cur.y = lerp(cur.y, target.y, k); cur.s = lerp(cur.s, target.s, k);
    burger.position.set(cur.x, -cur.y, 0); burger.scale.setScalar(cur.s);
    spin.rotation.y = S.rotY;
    const liftTarget = mode === 'fig' ? lift[active] : -1;
    if (liftTarget !== cur.lifted) { cur.liftK -= dt * 4; if (cur.liftK <= 0) { cur.liftK = 0; cur.lifted = liftTarget; } }
    else cur.liftK = Math.min(1, cur.liftK + dt * 3);
    const gap = narrow ? 0.72 : 0.5;
    layers.forEach((l, i) => {
      const introOff = (1 - ramp(S.intro, i * 0.08, i * 0.08 + 0.35)) * 7;
      const isL = i === cur.lifted ? easeOut(cur.liftK) : 0;
      l.position.set(isL * R * 0.55, base[i] + i * gap * p + introOff + isL * 0.25, isL * 0.6);
      l.rotation.z = Math.sin(i * 1.7) * 0.05 * p - isL * 0.18;
    });
    setCapIfNeeded();

    /* ---- barrel ---- */
    let bt = null; // {x,y,s,tilt,pour}
    const activeBridge = bridges.find(b => b.t > 0.001 && b.t < 0.999 && b.el.getBoundingClientRect().top < h);
    const restS = narrow ? 26 : 34;
    const rest = { x: w - (narrow ? 26 : 40), y: h - (narrow ? 60 : 80), s: restS, tilt: 0.15, pour: 0, spin: true };
    if (mode === 'hero' && pr.bottom > 0) {
      const hp = 1 - ramp(p, 0.0, 0.18);
      const hbs = target.s * 0.72;
      const bunTop = target.y - (STACK + 0.1) * target.s * Math.cos(0.38);
      const bx = target.x + 1.0 * hbs, by = bunTop - (narrow ? 2.1 : 1.65) * hbs;
      bt = { x: lerp(rest.x, bx, hp), y: lerp(rest.y, by, hp), s: lerp(rest.s, hbs, hp), tilt: lerp(0.15, 2.05, hp * easeOut(ramp(S.intro, 0.25, 0.55))), pour: hp * ramp(S.intro, 0.5, 0.6) };
      S.pourHero = bt.pour;
    } else if (activeBridge) {
      const br = activeBridge.pud.getBoundingClientRect(), t = activeBridge.t;
      const px = br.left + br.width * 0.78, py = br.top + br.height * 0.35;
      const sz = narrow ? 34 : 48;
      const tx = px + 1.35 * sz, ty = py - 3.3 * sz;
      const a = easeOut(ramp(t, 0, 0.32));
      bt = { x: lerp(w + 120, tx, a), y: lerp(ty + 120, ty, a), s: sz, tilt: lerp(-7, 0, a) + 2.05 * ramp(t, 0.3, 0.42) - 2.05 * ramp(t, 0.88, 1), pour: ramp(t, 0.4, 0.45) * (1 - ramp(t, 0.84, 0.9)), roll: true };
    }
    // puddles grow while pouring and stay
    bridges.forEach(b => { const g = ramp(b.t, 0.42, 0.62); b.pud.style.transform = 'translate(-50%,-50%) scale(' + (0.15 + 0.85 * easeOut(g)).toFixed(3) + ',' + (0.1 + 0.9 * easeOut(g)).toFixed(3) + ')'; b.pud.style.opacity = g > 0 ? 1 : 0; b.el.classList.toggle('wet', g > 0.5); });
    if (!bt) bt = rest;
    const kb = bt === rest ? 0.08 : 0.35;
    cur.bx = lerp(cur.bx || rest.x, bt.x, kb); cur.by = lerp(cur.by || rest.y, bt.y, kb); cur.bs = lerp(cur.bs || rest.s, bt.s, kb); cur.bz = lerp(cur.bz, bt.tilt, bt === rest ? 0.08 : 0.4);
    barrel.position.set(cur.bx, -cur.by, 200); barrel.scale.setScalar(cur.bs);
    bTilt.rotation.z = cur.bz; bTilt.rotation.x = 0.25;
    bSpin.rotation.y += 0.004 + S.scrollV * 0.002;

    /* ---- stream ---- */
    const pour = bt.pour || 0;
    if (pour > 0.02) {
      barrel.updateMatrixWorld(true);
      const [mx, my] = toScreen(mouth);
      let ly;
      if (mode === 'hero' && bt !== rest && bt.roll !== true) { ly = cur.y - (base[7] + capH * 0.95) * cur.s * Math.cos(0.38); }
      else { const br = activeBridge.pud.getBoundingClientRect(); ly = br.top + br.height * 0.45; }
      const top = my + cur.bs * 0.15, len = Math.max(0, ly - top);
      const wob = 1 + Math.sin(time * 18) * 0.12;
      const rad = cur.bs * 0.075 * pour * wob;
      stream.visible = len > 2; stream.position.set(mx - cur.bs * 0.1, -(top + len / 2), 150); stream.scale.set(rad, len, rad);
      blobs.forEach((b, i) => { const f = ((time * 1.6 + i / blobs.length) % 1); b.visible = true; b.position.set(mx - cur.bs * 0.1 + Math.sin(i * 7 + time * 3) * rad * 0.6, -(top + f * len), 160); b.scale.setScalar(rad * (1.3 + 0.4 * Math.sin(i))); });
    } else { stream.visible = false; blobs.forEach(b => b.visible = false); }

    /* ---- hero labels ---- */
    const showLabels = mode === 'hero';
    defs.forEach((d, i) => {
      const sh = showLabels ? ramp(p, 0.2 + i * 0.12, 0.32 + i * 0.12) : 0;
      const l = layers[d.layer];
      v.set(R * 1.05, l.userData.h * 0.5, 0); l.localToWorld(v);
      const ex = v.x, ey = -v.y;
      const lx = pr.left + pr.width * (narrow ? 0.56 : 0.58);
      d.el.style.transform = 'translate(' + lx.toFixed(1) + 'px,' + (ey - 15).toFixed(1) + 'px)';
      d.el.style.opacity = sh.toFixed(3); d.line.style.width = Math.max(0, (lx - ex - 6) * sh).toFixed(1) + 'px';
    });
    hint.style.opacity = (1 - ramp(p, 0, 0.12)) * ramp(S.intro, 0.7, 1);

    renderer.render(scene, camera);
    requestAnimationFrame(frame);
  }
  let capDone = -1;
  function setCapIfNeeded() { const g = Math.max(0.001, easeOut(ramp(S.intro, 0.55, 1.0))); if (Math.abs(g - capDone) > 0.004) { setCap(g); capDone = g; } }

  addEventListener('resize', () => { renderer.setSize(W(), H()); camera.right = W(); camera.bottom = -H(); camera.updateProjectionMatrix(); });
  gsap.to(S, { intro: 1, duration: 3.2, ease: 'power1.inOut', delay: 0.2 });
  ScrollTrigger.matchMedia({
    '(min-width: 900px)': () => { const st = ScrollTrigger.create({ trigger: '#story', start: 'top top+=68', end: '+=900', pin: true, scrub: 0.6, onUpdate: s => { S.p = s.progress; } }); return () => st.kill(); },
    '(max-width: 899px)': () => { const st = ScrollTrigger.create({ trigger: plate, start: 'top 55%', end: 'bottom 5%', scrub: 0.6, onUpdate: s => { S.p = s.progress; } }); return () => st.kill(); }
  });
  requestAnimationFrame(frame);
  return true;
}

function boot() {
  try { decorate(); } catch (e) { console.warn('decorate', e); }
  let ok = false;
  if (!reduce && webglOK()) { try { ok = build3D(); } catch (e) { console.warn('3d fallback', e); } }
  if (ok) root.classList.add('has3d');
  try { buildGauge(); } catch (e) { console.warn('gauge', e); }
  ScrollTrigger.sort(); ScrollTrigger.refresh();
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();

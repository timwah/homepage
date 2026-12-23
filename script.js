// Raw WebGL wireframe torus. No library.
// Procedural geometry, hand-written shaders, manual matrix math.

const canvas = document.getElementById('bg');
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const isCoarsePointer = window.matchMedia('(pointer: coarse)').matches;

const gl = canvas && canvas.getContext('webgl', { antialias: true, alpha: true, premultipliedAlpha: true });
if (gl) bootstrap();
// If gl is null (no WebGL or context creation failed), the canvas stays
// transparent and the html background shows through.

function bootstrap() {
  const accentHex = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#7c7cf0';
  const [aR, aG, aB] = hexToRgb(accentHex);
  const ALPHA = 0.55;
  const TORUS_R = 1, TORUS_r = 0.32;

  // ── Shaders ───────────────────────────────────────────────────
  // Lines only, no filled surface. Each wire is tinted by how the torus
  // surface beneath it faces a light fixed in view space (upper right, in
  // front), so highlights and shade slide along the wires as it turns.
  const vs = `
    attribute vec3 a_pos;
    uniform mat4 u_proj;
    uniform mat4 u_mv;
    varying vec3 v_normal;
    varying vec3 v_view;
    void main() {
      // Surface normal: away from the nearest point on the tube's center ring.
      vec3 n = a_pos - vec3(normalize(a_pos.xy) * ${TORUS_R.toFixed(3)}, 0.0);
      vec4 viewPos = u_mv * vec4(a_pos, 1.0);
      v_normal = mat3(u_mv) * n;
      v_view = -viewPos.xyz;
      gl_Position = u_proj * viewPos;
    }
  `;
  const fs = `
    precision mediump float;
    uniform vec4 u_color;
    uniform float u_near;
    varying vec3 v_normal;
    varying vec3 v_view;
    void main() {
      vec3 n = normalize(v_normal);
      vec3 l = normalize(vec3(0.45, 0.4, 0.8));
      vec3 v = normalize(v_view);
      vec3 h = normalize(l + v);
      float diffuse = dot(n, l) * 0.5 + 0.5; // wrapped, for a soft falloff
      float spec = pow(max(dot(n, h), 0.0), 16.0);
      // "burn": squaring deepens the shaded side; the 0.5 floor keeps the
      // far lines visible through the near ones
      vec3 c = u_color.rgb * mix(0.5, 1.15, diffuse * diffuse);
      c = mix(c, vec3(1.0), 0.5 * spec); // highlights lift toward white
      // Separate near from far: wires on the side facing the viewer are
      // boosted, wires seen through the torus are held back but visible.
      float a = u_color.a * mix(0.75, u_near, smoothstep(-0.2, 0.3, dot(n, v)));
      // premultiplied alpha for correct compositing with the page background
      gl_FragColor = vec4(min(c, 1.0) * a, a);
    }
  `;
  const prog = makeProgram(gl, vs, fs);
  if (!prog) return;
  gl.useProgram(prog);

  // ── Geometric form ────────────────────────────────────────────
  // To change the form, replace makeTorusWireframe with another
  // procedural generator returning {positions, indices}, and update the
  // torus-specific normal in the vertex shader.
  const { positions, indices } = makeTorusWireframe(TORUS_R, TORUS_r, 16, 80);

  const posBuf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
  gl.bufferData(gl.ARRAY_BUFFER, positions, gl.STATIC_DRAW);

  const idxBuf = gl.createBuffer();
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, idxBuf);
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, indices, gl.STATIC_DRAW);

  const aPos = gl.getAttribLocation(prog, 'a_pos');
  gl.enableVertexAttribArray(aPos);
  gl.vertexAttribPointer(aPos, 3, gl.FLOAT, false, 0, 0);

  const uProj = gl.getUniformLocation(prog, 'u_proj');
  const uMV = gl.getUniformLocation(prog, 'u_mv');
  const uColor = gl.getUniformLocation(prog, 'u_color');
  const uNear = gl.getUniformLocation(prog, 'u_near');

  gl.uniform4f(uColor, aR, aG, aB, ALPHA);

  gl.enable(gl.BLEND);
  // "Linear dodge": lines add light where they cross, so lit areas glow.
  gl.blendFunc(gl.ONE, gl.ONE);
  gl.clearColor(0, 0, 0, 0);

  // ── Scene constants ───────────────────────────────────────────
  const FOV = 30 * Math.PI / 180;
  const CAMERA_Z = 10;
  const NEAR = 0.1, FAR = 100;
  const baseRotX = 0.55;
  // Opening pose: the hole frames the text and the lit side fills the open
  // right of the page. Also the static frame for reduced motion.
  const baseRotY = 168 * Math.PI / 180;

  let basePosX = 0, basePosY = 0;
  let scale = 1;
  let projection;

  function layout() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = window.innerWidth * dpr;
    canvas.height = window.innerHeight * dpr;
    gl.viewport(0, 0, canvas.width, canvas.height);
    // Lines are always one canvas pixel wide, so on sharp screens they are
    // thinner and look dimmer. Boost the near ones to make up for it:
    // 1.45 on an ordinary screen, 2.6 on a phone or Mac.
    gl.uniform1f(uNear, 0.3 + 1.15 * dpr);

    const aspect = window.innerWidth / window.innerHeight;
    const halfH = CAMERA_Z * Math.tan(FOV / 2);
    const halfW = halfH * aspect;
    basePosX = -halfW * 0.55;
    basePosY = halfH * 0.35;

    scale = window.innerWidth < 768 ? 2.8 : 3.8;

    projection = perspective(FOV, aspect, NEAR, FAR);
    gl.uniformMatrix4fv(uProj, false, projection);
  }
  layout();

  function drawFrame(rotX, rotY, posX, posY) {
    gl.uniformMatrix4fv(uMV, false, modelView(posX, posY, 0, rotX, rotY, scale, CAMERA_Z));
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.drawElements(gl.LINES, indices.length, gl.UNSIGNED_SHORT, 0);
  }

  // ── Reduced motion: single static frame ───────────────────────
  if (reducedMotion) {
    drawFrame(baseRotX, baseRotY, basePosX, basePosY);
    window.addEventListener('resize', () => {
      layout();
      drawFrame(baseRotX, baseRotY, basePosX, basePosY);
    });
    return;
  }

  // ── Motion state — iOS-wallpaper-style position parallax ─────
  const MAX_OFFSET = 0.07; // world units
  let targetX = 0, targetY = 0;
  let currentX = 0, currentY = 0;
  // The first observed cursor position becomes the parallax origin —
  // so the torus starts at base and only shifts in response to how
  // far the cursor moves *from* that point. Avoids any first-load
  // jump from "torus at base" to "torus at parallax-offset-for-cursor".
  let originX = null, originY = null;

  if (!isCoarsePointer) {
    window.addEventListener('mousemove', (e) => {
      const nx = (e.clientX / window.innerWidth) * 2 - 1;
      const ny = (e.clientY / window.innerHeight) * 2 - 1;
      if (originX === null) {
        originX = nx;
        originY = ny;
        return; // first move just anchors the reference; no offset yet
      }
      // Delta from origin, clamped so saturation matches the
      // original mouse-anywhere-on-viewport range.
      const dx = Math.max(-1, Math.min(1, nx - originX));
      const dy = Math.max(-1, Math.min(1, ny - originY));
      targetX = -dx * MAX_OFFSET;
      targetY = dy * MAX_OFFSET;
    }, { passive: true });
  }

  // ── Resize ────────────────────────────────────────────────────
  let resizeT;
  window.addEventListener('resize', () => {
    clearTimeout(resizeT);
    resizeT = setTimeout(layout, 100);
  });

  // ── Page Visibility ───────────────────────────────────────────
  let visible = !document.hidden;
  let rafId = null;
  document.addEventListener('visibilitychange', () => {
    visible = !document.hidden;
    if (visible && rafId == null) rafId = requestAnimationFrame(loop);
  });

  // Each visit opens on baseRotY. The start time is kept per tab so a
  // reload (including the service worker's auto-reload) carries on from
  // the current angle instead of jumping back.
  let startTime = Date.now();
  try {
    startTime = Number(sessionStorage.getItem('torusStart')) || startTime;
    sessionStorage.setItem('torusStart', startTime);
  } catch { /* storage blocked: just start from the opening pose */ }

  let lastFrame = null;

  // Runs once per display refresh, uncapped. All motion is based on time,
  // not frames, so it moves at the same speed at 60 Hz and 120 Hz.
  function loop(now) {
    rafId = null;
    if (!visible) return;

    // Seconds since the last frame; capped so a stall can't cause a jump.
    const dt = lastFrame === null ? 0 : Math.min((now - lastFrame) / 1000, 0.1);
    lastFrame = now;

    const t = (Date.now() - startTime) / 1000;
    const linearAngle = (t / 420) * Math.PI * 2;
    const eased = Math.sin(t / 45 * Math.PI * 2) * 0.06;
    const rotY = baseRotY + linearAngle + eased;

    const ease = 1 - Math.exp(-3.1 * dt); // same formula as three.js damp()
    currentX += (targetX - currentX) * ease;
    currentY += (targetY - currentY) * ease;

    // preview.html sets window.torusTurn to scrub the spin; unset on the site.
    drawFrame(baseRotX, window.torusTurn ?? rotY, basePosX + currentX, basePosY + currentY);

    rafId = requestAnimationFrame(loop);
  }
  rafId = requestAnimationFrame(loop);
}

// ── WebGL helpers ───────────────────────────────────────────────

function makeProgram(gl, vsSrc, fsSrc) {
  const vs = compile(gl, gl.VERTEX_SHADER, vsSrc);
  const fs = compile(gl, gl.FRAGMENT_SHADER, fsSrc);
  if (!vs || !fs) return null;
  const p = gl.createProgram();
  gl.attachShader(p, vs);
  gl.attachShader(p, fs);
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) return null;
  return p;
}

function compile(gl, type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) return null;
  return s;
}

function hexToRgb(hex) {
  const h = hex.replace('#', '');
  return [
    parseInt(h.slice(0, 2), 16) / 255,
    parseInt(h.slice(2, 4), 16) / 255,
    parseInt(h.slice(4, 6), 16) / 255,
  ];
}

// Wireframe torus: vertices on the surface + line indices that mirror
// what three.js WireframeGeometry produces from a triangulated mesh
// (right edge, down edge, diagonal per quad).
function makeTorusWireframe(R, r, radialSegs, tubularSegs) {
  const positions = new Float32Array(radialSegs * tubularSegs * 3);
  const indices = new Uint16Array(radialSegs * tubularSegs * 6);
  let p = 0;
  for (let i = 0; i < radialSegs; i++) {
    const v = (i / radialSegs) * Math.PI * 2;
    const cv = Math.cos(v), sv = Math.sin(v);
    for (let j = 0; j < tubularSegs; j++) {
      const u = (j / tubularSegs) * Math.PI * 2;
      const cu = Math.cos(u), su = Math.sin(u);
      positions[p++] = (R + r * cv) * cu;
      positions[p++] = (R + r * cv) * su;
      positions[p++] = r * sv;
    }
  }
  let q = 0;
  for (let i = 0; i < radialSegs; i++) {
    for (let j = 0; j < tubularSegs; j++) {
      const a = i * tubularSegs + j;
      const b = i * tubularSegs + ((j + 1) % tubularSegs);
      const c = ((i + 1) % radialSegs) * tubularSegs + j;
      const d = ((i + 1) % radialSegs) * tubularSegs + ((j + 1) % tubularSegs);
      indices[q++] = a; indices[q++] = b;
      indices[q++] = a; indices[q++] = c;
      indices[q++] = a; indices[q++] = d;
    }
  }
  return { positions, indices };
}

// 4×4 perspective matrix in column-major flat form (WebGL convention).
function perspective(fov, aspect, near, far) {
  const f = 1 / Math.tan(fov / 2);
  return new Float32Array([
    f / aspect, 0, 0, 0,
    0, f, 0, 0,
    0, 0, (far + near) / (near - far), -1,
    0, 0, (2 * far * near) / (near - far), 0,
  ]);
}

// Composed view × translate × rotateY × rotateX × uniformScale matrix,
// flattened column-major. Avoids stacking generic mat4 multiplies.
function modelView(tx, ty, tz, rotX, rotY, s, cameraZ) {
  const ca = Math.cos(rotX), sa = Math.sin(rotX);
  const cb = Math.cos(rotY), sb = Math.sin(rotY);
  return new Float32Array([
    s * cb,        0,       -s * sb,            0,
    s * sa * sb,   s * ca,   s * sa * cb,       0,
    s * ca * sb,  -s * sa,   s * ca * cb,       0,
    tx,            ty,       tz - cameraZ,      1,
  ]);
}

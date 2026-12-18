async () => {
  // Passed to gr.Blocks(js=...): Gradio runs this once after the UI mounts.

  // 1. The theme is designed light-only; undo Gradio's system dark mode.
  const undoDark = () => document.querySelectorAll(".dark").forEach((el) => el.classList.remove("dark"));
  undoDark();
  new MutationObserver(undoDark).observe(document.body, {
    subtree: true, attributes: true, attributeFilter: ["class"],
  });

  // 2. 3D header: a slowly turning medical cross with a heartbeat pulse.
  //    Anything missing (WebGL, network for the CDN) leaves the static SVG cross.
  const host = document.getElementById("hero3d");
  if (!host || host.dataset.ready) return;
  host.dataset.ready = "1";

  const probe = document.createElement("canvas");
  if (!(probe.getContext("webgl2") || probe.getContext("webgl"))) return;

  let THREE;
  try {
    THREE = await import("https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js");
  } catch (err) {
    console.info("ASHA Sahayak: 3D header unavailable, using static icon.", err);
    return;
  }

  const width = () => host.clientWidth || 240;
  const height = () => host.clientHeight || 168;

  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(width(), height());
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  host.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(32, width() / height(), 0.1, 100);
  camera.position.set(0, 0, 10);

  scene.add(new THREE.HemisphereLight(0xffffff, 0x0a3a2a, 1.6));
  const keyLight = new THREE.DirectionalLight(0xffffff, 1.6);
  keyLight.position.set(3, 4, 6);
  scene.add(keyLight);
  const rimLight = new THREE.DirectionalLight(0x86efac, 1.4);
  rimLight.position.set(-4, -2, -3);
  scene.add(rimLight);

  // Plus-shaped outline, extruded with a soft bevel so the edges read as rounded.
  const arm = 0.5, reach = 1.35;
  const outline = new THREE.Shape();
  [[-arm, reach], [arm, reach], [arm, arm], [reach, arm], [reach, -arm], [arm, -arm],
   [arm, -reach], [-arm, -reach], [-arm, -arm], [-reach, -arm], [-reach, arm], [-arm, arm]]
    .forEach(([x, y], i) => (i ? outline.lineTo(x, y) : outline.moveTo(x, y)));
  outline.closePath();
  const crossGeometry = new THREE.ExtrudeGeometry(outline, {
    depth: 0.55, bevelEnabled: true, bevelThickness: 0.22, bevelSize: 0.2,
    bevelSegments: 10, curveSegments: 12,
  });
  crossGeometry.center();
  const cross = new THREE.Mesh(crossGeometry, new THREE.MeshPhysicalMaterial({
    // Mint, with a faint green glow so it reads against the dark forest hero.
    color: 0x86efac, emissive: 0x16a34a, emissiveIntensity: 0.18,
    roughness: 0.28, metalness: 0.05, clearcoat: 0.8, clearcoatRoughness: 0.2,
  }));

  const rig = new THREE.Group();
  rig.add(cross);
  rig.scale.setScalar(0.92);
  scene.add(rig);

  // Orbit ring with three beads riding on it.
  const ring = new THREE.Mesh(
    new THREE.TorusGeometry(2.45, 0.022, 12, 180),
    new THREE.MeshBasicMaterial({ color: 0xbbf7d0, transparent: true, opacity: 0.45 }),
  );
  ring.rotation.set(1.15, 0.25, 0);
  rig.add(ring);
  const beadMaterial = new THREE.MeshStandardMaterial({
    color: 0xffffff, emissive: 0xbbf7d0, emissiveIntensity: 0.6, roughness: 0.4,
  });
  const beads = [0, 1, 2].map(() => {
    const bead = new THREE.Mesh(new THREE.SphereGeometry(0.12, 24, 24), beadMaterial);
    ring.add(bead);
    return bead;
  });

  // A few translucent "cells" drifting behind.
  const cellMaterial = new THREE.MeshStandardMaterial({
    color: 0x4ade80, roughness: 0.6, transparent: true, opacity: 0.35,
  });
  const cells = Array.from({ length: 9 }, (_, i) => {
    const cell = new THREE.Mesh(new THREE.SphereGeometry(0.08 + (i % 3) * 0.05, 20, 20), cellMaterial);
    cell.userData = {
      x: (Math.random() - 0.5) * 7.5, y: (Math.random() - 0.5) * 3.6,
      z: -1.5 - Math.random() * 2, phase: Math.random() * Math.PI * 2,
    };
    scene.add(cell);
    return cell;
  });

  // Gentle tilt toward the pointer.
  const pointer = { x: 0, y: 0 };
  window.addEventListener("pointermove", (e) => {
    pointer.x = (e.clientX / window.innerWidth) * 2 - 1;
    pointer.y = (e.clientY / window.innerHeight) * 2 - 1;
  }, { passive: true });

  new ResizeObserver(() => {
    renderer.setSize(width(), height());
    camera.aspect = width() / height();
    camera.updateProjectionMatrix();
  }).observe(host);

  let visible = true;
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; }).observe(host);

  // Heartbeat: two quick beats ("lub-dub") every 1.6 s.
  const heartbeat = (t) => {
    const p = t % 1.6;
    const beat = (c) => Math.exp(-Math.pow((p - c) / 0.06, 2));
    return beat(0.1) + 0.6 * beat(0.32);
  };

  const draw = (t) => {
    // Sway rather than spin, so the cross never turns edge-on.
    cross.rotation.y = Math.sin(t * 0.6) * 0.75;
    cross.rotation.x = Math.sin(t * 0.45) * 0.12;
    cross.scale.setScalar(1 + 0.045 * heartbeat(t));
    rig.position.y = Math.sin(t * 1.1) * 0.08;
    rig.rotation.x += ((pointer.y * 0.25) - rig.rotation.x) * 0.05;
    rig.rotation.z += ((-pointer.x * 0.12) - rig.rotation.z) * 0.05;
    beads.forEach((bead, i) => {
      const a = t * 0.7 + (i * Math.PI * 2) / 3;
      bead.position.set(Math.cos(a) * 2.45, Math.sin(a) * 2.45, 0);
    });
    cells.forEach((cell) => {
      const d = cell.userData;
      cell.position.set(d.x + Math.sin(t * 0.3 + d.phase) * 0.3, d.y + Math.cos(t * 0.4 + d.phase) * 0.25, d.z);
    });
    renderer.render(scene, camera);
  };

  host.classList.add("is-live");

  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    draw(0.6);
    return;
  }
  const clock = new THREE.Clock();
  renderer.setAnimationLoop(() => {
    if (visible && !document.hidden) draw(clock.getElapsedTime());
  });
}

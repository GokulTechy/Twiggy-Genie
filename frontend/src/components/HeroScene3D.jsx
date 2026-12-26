import React, { useEffect, useRef } from "react";
import * as THREE from "three";

function normalizeCuisine(cuisine) {
  const c = String(cuisine || "").toLowerCase();
  if (c.includes("south")) return "south";
  if (c.includes("north")) return "north";
  if (c.includes("chinese")) return "chinese";
  if (c.includes("biryani")) return "biryani";
  if (c.includes("street")) return "street";
  if (c.includes("dessert")) return "desserts";
  return "all";
}

function buildDishModel(kind) {
  const group = new THREE.Group();

  const plateMat = new THREE.MeshStandardMaterial({ color: 0xf4ede2, roughness: 0.42, metalness: 0.04 });
  const addSaucer = (radius = 1.78, color = 0xf4ede2) => {
    const mat = color === 0xf4ede2 ? plateMat : new THREE.MeshStandardMaterial({ color, roughness: 0.38, metalness: 0.06 });
    const saucer = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius * 0.85, 0.12, 48), mat);
    saucer.position.y = -0.52;
    group.add(saucer);
  };

  if (kind === "south") {
    // Banana leaf platter + golden crispy Masala Dosa + 2 chutney/sambar katoris
    const leaf = new THREE.Mesh(
      new THREE.CylinderGeometry(1.9, 1.85, 0.06, 48),
      new THREE.MeshStandardMaterial({ color: 0x3b7a3d, roughness: 0.48 })
    );
    leaf.scale.set(1.18, 1, 0.82);
    leaf.position.y = -0.46;
    group.add(leaf);

    // Rolled crisp golden Masala Dosa
    const dosa = new THREE.Mesh(
      new THREE.CylinderGeometry(0.28, 0.44, 2.35, 36, 1, false),
      new THREE.MeshStandardMaterial({ color: 0xd98a2b, roughness: 0.52, metalness: 0.05 })
    );
    dosa.rotation.z = Math.PI / 2.08;
    dosa.rotation.y = 0.22;
    dosa.position.set(-0.08, -0.05, 0.15);
    group.add(dosa);

    // Subtle dark-brown roasted edge stripe
    const roast = new THREE.Mesh(
      new THREE.TorusGeometry(0.36, 0.028, 10, 28),
      new THREE.MeshStandardMaterial({ color: 0x8b4513, roughness: 0.6 })
    );
    roast.position.set(-0.55, -0.03, 0.02);
    roast.rotation.y = Math.PI / 2 + 0.22;
    group.add(roast);

    // Two stainless katoris (coconut chutney & sambar)
    const steelMat = new THREE.MeshStandardMaterial({ color: 0xd8dce0, roughness: 0.22, metalness: 0.85 });
    const katoriSpecs = [
      { pos: [0.55, -0.2, -0.62], fill: 0xf9f7f2 }, // coconut chutney
      { pos: [-0.35, -0.2, -0.66], fill: 0xd46a1f }, // sambar
    ];
    katoriSpecs.forEach((k) => {
      const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.25, 0.34, 32), steelMat);
      cup.position.set(...k.pos);
      group.add(cup);
      const fill = new THREE.Mesh(
        new THREE.CylinderGeometry(0.3, 0.3, 0.08, 32),
        new THREE.MeshStandardMaterial({ color: k.fill, roughness: 0.35 })
      );
      fill.position.set(k.pos[0], k.pos[1] + 0.14, k.pos[2]);
      group.add(fill);
    });
    return { group, hasSteam: true };
  }

  if (kind === "north") {
    // Copper kadhai with rich butter paneer + golden butter naan wedge
    addSaucer(1.85);
    const copper = new THREE.MeshStandardMaterial({ color: 0xc25b32, roughness: 0.26, metalness: 0.72 });
    const kadhai = new THREE.Mesh(new THREE.CylinderGeometry(1.18, 0.88, 0.78, 48), copper);
    kadhai.position.set(-0.22, -0.06, 0.05);
    group.add(kadhai);

    // Two brass handles
    const handleMat = new THREE.MeshStandardMaterial({ color: 0xe3b34c, roughness: 0.25, metalness: 0.85 });
    [-1, 1].forEach((side) => {
      const h = new THREE.Mesh(new THREE.TorusGeometry(0.22, 0.04, 12, 24, Math.PI), handleMat);
      h.position.set(-0.22 + side * 1.18, 0.24, 0.05);
      h.rotation.z = side === -1 ? Math.PI / 2 : -Math.PI / 2;
      group.add(h);
    });

    const gravy = new THREE.Mesh(
      new THREE.CylinderGeometry(1.06, 1.04, 0.12, 48),
      new THREE.MeshStandardMaterial({ color: 0xd94e1f, roughness: 0.28 })
    );
    gravy.position.set(-0.22, 0.29, 0.05);
    group.add(gravy);

    // Cream swirl + paneer cubes
    const swirl = new THREE.Mesh(
      new THREE.TorusGeometry(0.42, 0.032, 10, 32),
      new THREE.MeshStandardMaterial({ color: 0xfff8eb, roughness: 0.35 })
    );
    swirl.rotation.x = Math.PI / 2;
    swirl.position.set(-0.22, 0.36, 0.05);
    group.add(swirl);

    [
      [-0.5, 0.38, 0.22],
      [-0.02, 0.38, -0.15],
      [-0.25, 0.38, 0.32],
    ].forEach((p) => {
      const cube = new THREE.Mesh(
        new THREE.BoxGeometry(0.2, 0.15, 0.2),
        new THREE.MeshStandardMaterial({ color: 0xfff4de, roughness: 0.5 })
      );
      cube.position.set(...p);
      cube.rotation.y = 0.4;
      group.add(cube);
    });

    // Butter naan wedge leaning neatly beside kadhai
    const naan = new THREE.Mesh(
      new THREE.CylinderGeometry(0.7, 0.7, 0.08, 28),
      new THREE.MeshStandardMaterial({ color: 0xebb972, roughness: 0.65 })
    );
    naan.scale.set(1.25, 1, 0.72);
    naan.position.set(1.08, -0.05, 0.22);
    naan.rotation.set(0.55, -0.4, -0.95);
    group.add(naan);
    return { group, hasSteam: true };
  }

  if (kind === "chinese") {
    // Deep charcoal ramen/noodle bowl + swirling noodles + crossed chopsticks
    addSaucer(1.58, 0x2b2623);
    const bowl = new THREE.Mesh(
      new THREE.CylinderGeometry(1.32, 0.72, 0.95, 48),
      new THREE.MeshStandardMaterial({ color: 0x2d2420, roughness: 0.24, metalness: 0.18 })
    );
    bowl.position.y = -0.02;
    group.add(bowl);

    const redRim = new THREE.Mesh(
      new THREE.TorusGeometry(1.3, 0.045, 12, 48),
      new THREE.MeshStandardMaterial({ color: 0xc92a2a, roughness: 0.25 })
    );
    redRim.rotation.x = Math.PI / 2;
    redRim.position.y = 0.45;
    group.add(redRim);

    const broth = new THREE.Mesh(
      new THREE.CylinderGeometry(1.2, 1.18, 0.1, 48),
      new THREE.MeshStandardMaterial({ color: 0x9c4a1a, roughness: 0.2 })
    );
    broth.position.y = 0.34;
    group.add(broth);

    // Noodle swirls
    const noodleMat = new THREE.MeshStandardMaterial({ color: 0xf4c96b, roughness: 0.55 });
    [0.25, 0.52, 0.78].forEach((r, idx) => {
      const ring = new THREE.Mesh(new THREE.TorusGeometry(r, 0.065, 12, 36), noodleMat);
      ring.rotation.x = Math.PI / 2 + (idx % 2 === 0 ? 0.08 : -0.06);
      ring.position.y = 0.42 + (idx === 0 ? 0.04 : 0);
      group.add(ring);
    });

    // Crossed bamboo chopsticks
    const stickMat = new THREE.MeshStandardMaterial({ color: 0xd8a86a, roughness: 0.45 });
    [-0.14, 0.14].forEach((offset, i) => {
      const stick = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.022, 2.55, 12), stickMat);
      stick.rotation.z = Math.PI / 2 - 0.18;
      stick.rotation.y = i === 0 ? 0.18 : -0.05;
      stick.position.set(0.28, 0.56, offset);
      group.add(stick);
    });
    return { group, hasSteam: true };
  }

  if (kind === "biryani") {
    // Royal earthen matka / handi pot topped with saffron rice & mint
    addSaucer(1.72, 0xe8dfd2);
    const clayMat = new THREE.MeshStandardMaterial({ color: 0xb85a34, roughness: 0.65 });
    const potPts = [
      new THREE.Vector2(0.01, -0.45),
      new THREE.Vector2(0.82, -0.45),
      new THREE.Vector2(1.22, -0.05),
      new THREE.Vector2(1.18, 0.25),
      new THREE.Vector2(0.95, 0.44),
      new THREE.Vector2(1.04, 0.54),
      new THREE.Vector2(0.92, 0.54),
    ];
    const pot = new THREE.Mesh(new THREE.LatheGeometry(potPts, 48), clayMat);
    group.add(pot);

    // Fluffed saffron biryani dome
    const riceDome = new THREE.Mesh(
      new THREE.SphereGeometry(0.92, 32, 20, 0, Math.PI * 2, 0, Math.PI / 2),
      new THREE.MeshStandardMaterial({ color: 0xf7d070, roughness: 0.72 })
    );
    riceDome.scale.set(1, 0.56, 1);
    riceDome.position.y = 0.42;
    group.add(riceDome);

    // Saffron & caramelized onion dots + mint leaves
    const dots = [
      { pos: [0.25, 0.85, 0.12], color: 0xe67e22, s: 0.1 },
      { pos: [-0.28, 0.82, 0.18], color: 0xfff8eb, s: 0.09 },
      { pos: [0.02, 0.92, -0.08], color: 0x3f7a38, s: 0.12 },
      { pos: [-0.14, 0.88, -0.22], color: 0x8d4004, s: 0.08 },
      { pos: [0.16, 0.8, -0.28], color: 0x3f7a38, s: 0.1 },
    ];
    dots.forEach((d) => {
      const m = new THREE.Mesh(
        new THREE.SphereGeometry(d.s, 12, 12),
        new THREE.MeshStandardMaterial({ color: d.color, roughness: 0.45 })
      );
      m.scale.set(1.3, 0.55, 0.9);
      m.position.set(...d.pos);
      group.add(m);
    });
    return { group, hasSteam: true };
  }

  if (kind === "street") {
    // Chaat / Pani Puri platter: crisp golden puris + mint & tamarind chutney cups
    addSaucer(1.9, 0xf7f1e6);
    const puriMat = new THREE.MeshStandardMaterial({ color: 0xd99b43, roughness: 0.62 });
    const ringRadius = 0.95;
    for (let i = 0; i < 6; i += 1) {
      const a = (i / 6) * Math.PI * 2;
      const puri = new THREE.Mesh(new THREE.SphereGeometry(0.36, 20, 16), puriMat);
      puri.scale.set(1, 0.82, 1);
      puri.position.set(Math.cos(a) * ringRadius, -0.18, Math.sin(a) * ringRadius);
      group.add(puri);
    }

    // Mint green chutney cup & tamarind cup in center
    const cupMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.25 });
    [
      { x: -0.28, fill: 0x3f9142 },
      { x: 0.28, fill: 0x7c2d12 },
    ].forEach((c) => {
      const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.22, 0.36, 28), cupMat);
      cup.position.set(c.x, -0.26, 0);
      group.add(cup);
      const liquid = new THREE.Mesh(
        new THREE.CylinderGeometry(0.24, 0.24, 0.08, 28),
        new THREE.MeshStandardMaterial({ color: c.fill, roughness: 0.2 })
      );
      liquid.position.set(c.x, -0.1, 0);
      group.add(liquid);
    });
    return { group, hasSteam: false };
  }

  if (kind === "desserts") {
    // Artisanal cream cake slice/tier with glossy berry glaze & cherry on top
    addSaucer(1.72, 0xf9f4ee);
    const sponge = new THREE.Mesh(
      new THREE.CylinderGeometry(1.02, 1.05, 0.72, 48),
      new THREE.MeshStandardMaterial({ color: 0xf7e1c1, roughness: 0.58 })
    );
    sponge.position.y = -0.1;
    group.add(sponge);

    // Rich chocolate/berry glaze cap
    const glaze = new THREE.Mesh(
      new THREE.CylinderGeometry(1.04, 1.04, 0.22, 48),
      new THREE.MeshStandardMaterial({ color: 0x5c2c1d, roughness: 0.2, metalness: 0.1 })
    );
    glaze.position.y = 0.32;
    group.add(glaze);

    // Whipped cream rosette + cherry
    const cream = new THREE.Mesh(
      new THREE.SphereGeometry(0.36, 24, 16),
      new THREE.MeshStandardMaterial({ color: 0xfffaf2, roughness: 0.4 })
    );
    cream.scale.set(1.15, 0.65, 1.15);
    cream.position.y = 0.55;
    group.add(cream);

    const cherry = new THREE.Mesh(
      new THREE.SphereGeometry(0.18, 20, 20),
      new THREE.MeshStandardMaterial({ color: 0xc92a2a, roughness: 0.12, metalness: 0.15 })
    );
    cherry.position.y = 0.84;
    group.add(cherry);
    return { group, hasSteam: false };
  }

  // Default ("all"): rotating 3D tasting carousel featuring ALL 6 cuisine dishes together!
  const carousel = new THREE.Group();
  const platter = new THREE.Mesh(
    new THREE.CylinderGeometry(2.35, 2.2, 0.14, 64),
    new THREE.MeshStandardMaterial({ color: 0x3b2a22, roughness: 0.55, metalness: 0.08 })
  );
  platter.position.y = -0.62;
  carousel.add(platter);

  const rim = new THREE.Mesh(
    new THREE.TorusGeometry(2.32, 0.035, 12, 64),
    new THREE.MeshStandardMaterial({ color: 0xd9a05b, roughness: 0.35, metalness: 0.65 })
  );
  rim.rotation.x = Math.PI / 2;
  rim.position.y = -0.56;
  carousel.add(rim);

  const kinds = ["south", "north", "chinese", "biryani", "street", "desserts"];
  const orbitR = 1.48;
  kinds.forEach((k, idx) => {
    const angle = (idx / kinds.length) * Math.PI * 2;
    const { group: mini } = buildDishModel(k);
    mini.scale.setScalar(0.36);
    mini.position.set(Math.cos(angle) * orbitR, -0.34, Math.sin(angle) * orbitR);
    mini.rotation.y = -angle;
    carousel.add(mini);
  });

  // Warm centerpiece saffron bowl rising in the middle
  const centerBowlPts = [
    new THREE.Vector2(0.01, -0.3),
    new THREE.Vector2(0.45, -0.3),
    new THREE.Vector2(0.68, -0.05),
    new THREE.Vector2(0.75, 0.25),
    new THREE.Vector2(0.68, 0.28),
  ];
  const centerBowl = new THREE.Mesh(
    new THREE.LatheGeometry(centerBowlPts, 40),
    new THREE.MeshStandardMaterial({ color: 0xd94826, roughness: 0.28, metalness: 0.1 })
  );
  centerBowl.position.y = -0.25;
  carousel.add(centerBowl);

  const centerBroth = new THREE.Mesh(
    new THREE.CylinderGeometry(0.64, 0.62, 0.1, 36),
    new THREE.MeshStandardMaterial({ color: 0xea8c28, roughness: 0.22 })
  );
  centerBroth.position.y = -0.02;
  carousel.add(centerBroth);

  return { group: carousel, hasSteam: true };
}

export function HeroScene3D({ cuisine = "All", className = "" }) {
  const containerRef = useRef(null);
  const dishRootRef = useRef(null);
  const steamGroupRef = useRef(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "low-power" });
    } catch {
      return;
    }

    const width = container.clientWidth || 340;
    const height = container.clientHeight || 280;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.12;
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(34, width / height, 0.1, 50);
    camera.position.set(0, 2.5, 5.4);
    camera.lookAt(0, 0.05, 0);

    scene.add(new THREE.HemisphereLight(0xfff4e6, 0x3b261d, 1.4));
    const keyLight = new THREE.DirectionalLight(0xffe1c2, 2.1);
    keyLight.position.set(3.5, 5.5, 3.0);
    scene.add(keyLight);
    const rimLight = new THREE.PointLight(0xff6b35, 2.4, 12);
    rimLight.position.set(-3.2, 2.2, -2.5);
    scene.add(rimLight);

    const dishRoot = new THREE.Group();
    scene.add(dishRoot);
    dishRootRef.current = dishRoot;

    // Initial dish model
    const initial = buildDishModel(normalizeCuisine(cuisine));
    dishRoot.add(initial.group);

    // Orbiting spice specks
    const orbitCount = 24;
    const orbitPositions = new Float32Array(orbitCount * 3);
    const orbitMeta = [];
    for (let i = 0; i < orbitCount; i += 1) {
      const angle = (i / orbitCount) * Math.PI * 2;
      const radius = 1.65 + Math.random() * 0.65;
      const y = -0.15 + Math.random() * 1.45;
      orbitPositions[i * 3] = Math.cos(angle) * radius;
      orbitPositions[i * 3 + 1] = y;
      orbitPositions[i * 3 + 2] = Math.sin(angle) * radius;
      orbitMeta.push({ angle, radius, y, speed: 0.22 + Math.random() * 0.3 });
    }
    const orbitGeo = new THREE.BufferGeometry();
    orbitGeo.setAttribute("position", new THREE.BufferAttribute(orbitPositions, 3));
    scene.add(new THREE.Points(orbitGeo, new THREE.PointsMaterial({ color: 0xffd599, size: 0.072, transparent: true, opacity: 0.8 })));

    // Rising steam wisps
    const steamGroup = new THREE.Group();
    const steamSprites = [];
    for (let i = 0; i < 14; i += 1) {
      const puff = new THREE.Mesh(
        new THREE.SphereGeometry(0.11 + Math.random() * 0.07, 10, 10),
        new THREE.MeshBasicMaterial({ color: 0xfff8f0, transparent: true, opacity: 0.16, depthWrite: false })
      );
      puff.userData = {
        phase: Math.random(),
        speed: 0.18 + Math.random() * 0.12,
        driftX: (Math.random() - 0.5) * 0.6,
        driftZ: (Math.random() - 0.5) * 0.5,
      };
      steamGroup.add(puff);
      steamSprites.push(puff);
    }
    steamGroup.visible = initial.hasSteam;
    scene.add(steamGroup);
    steamGroupRef.current = steamGroup;

    const pointer = { x: 0, y: 0 };
    const handleMove = (e) => {
      const rect = container.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / rect.width - 0.5) * 2;
      pointer.y = ((e.clientY - rect.top) / rect.height - 0.5) * 2;
    };
    window.addEventListener("pointermove", handleMove);

    const ro = new ResizeObserver(() => {
      if (!container) return;
      const w = container.clientWidth || 340;
      const h = container.clientHeight || 280;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    });
    ro.observe(container);

    const clock = new THREE.Clock();
    let rafId = 0;
    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const t = clock.getElapsedTime();

      dishRoot.rotation.y += (t * 0.25 + pointer.x * 0.45 - dishRoot.rotation.y) * 0.04;
      dishRoot.rotation.x += (0.14 + pointer.y * 0.12 - dishRoot.rotation.x) * 0.04;
      dishRoot.position.y = Math.sin(t * 1.15) * 0.08;

      const posAttr = orbitGeo.getAttribute("position");
      for (let i = 0; i < orbitCount; i += 1) {
        const m = orbitMeta[i];
        const a = m.angle + t * m.speed;
        posAttr.setXYZ(i, Math.cos(a) * m.radius, m.y + Math.sin(t + i) * 0.08, Math.sin(a) * m.radius);
      }
      posAttr.needsUpdate = true;

      if (steamGroup.visible) {
        for (let i = 0; i < steamSprites.length; i += 1) {
          const p = steamSprites[i];
          const progress = (p.userData.phase + t * p.userData.speed) % 1;
          p.position.set(
            p.userData.driftX * progress + Math.sin(t * 1.5 + i) * 0.08,
            0.48 + progress * 1.4,
            p.userData.driftZ * progress
          );
          const s = 0.65 + progress * 1.3;
          p.scale.set(s, s * 0.85, s);
          p.material.opacity = Math.sin(progress * Math.PI) * 0.18;
        }
      }

      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener("pointermove", handleMove);
      renderer.dispose();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Swap 3D dish model instantaneously when user clicks a cuisine pill
  useEffect(() => {
    const dishRoot = dishRootRef.current;
    const steamGroup = steamGroupRef.current;
    if (!dishRoot) return;
    while (dishRoot.children.length > 0) {
      dishRoot.remove(dishRoot.children[0]);
    }
    const { group, hasSteam } = buildDishModel(normalizeCuisine(cuisine));
    dishRoot.add(group);
    if (steamGroup) steamGroup.visible = hasSteam;
  }, [cuisine]);

  return <div ref={containerRef} className={`w-full h-full select-none ${className}`} aria-hidden="true" />;
}

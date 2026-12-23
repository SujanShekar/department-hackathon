"use client";

import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import type { AvatarBodyCategory, SexType } from "../lib/mod2-api";

interface FitnessAvatar3DProps {
  category: AvatarBodyCategory;
  sex: SexType;
  bmi: number | null;
  weightKg: number | null;
  isFallback?: boolean;
  heightPx?: number;
}

interface BaseTransform {
  sx: number;
  sy: number;
  sz: number;
  px: number;
  py: number;
  pz: number;
  rz: number;
}

const PART_NAMES = [
  "Torso",
  "Abdomen",
  "Hips",
  "LeftArm",
  "RightArm",
  "LeftLeg",
  "RightLeg",
  "HeadGroup",
] as const;

type PartName = (typeof PART_NAMES)[number];

function computeMorphTargets(category: AvatarBodyCategory, sex: SexType, bmi: number | null) {
  const defaultBmiMap: Record<AvatarBodyCategory, number> = {
    Slim: 17.5,
    Fit: 21.2,
    "Built / Muscular": 24.5,
    Obese: 29.5,
  };
  const rawBmi = typeof bmi === "number" && bmi > 0 ? bmi : defaultBmiMap[category];
  const clampedBmi = Math.max(15.5, Math.min(38.5, rawBmi));
  const delta = (clampedBmi - 21.5) / 10.0;
  const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));

  let torsoX: number,
    torsoZ: number,
    abdomenX: number,
    abdomenZ: number,
    hipsX: number,
    hipsZ: number,
    armXZ: number,
    legXZ: number,
    headXZ: number;

  if (category === "Built / Muscular") {
    const pos = Math.max(0, delta);
    torsoX = clamp(1.22 + pos * 0.24, 1.14, 1.52);
    torsoZ = clamp(1.16 + pos * 0.22, 1.10, 1.44);
    abdomenX = clamp(0.95 + pos * 0.14, 0.90, 1.18);
    abdomenZ = clamp(0.95 + pos * 0.14, 0.90, 1.18);
    hipsX = clamp(1.04 + pos * 0.16, 0.98, 1.24);
    hipsZ = clamp(1.05 + pos * 0.16, 0.98, 1.26);
    armXZ = clamp(1.26 + pos * 0.22, 1.16, 1.54);
    legXZ = clamp(1.20 + pos * 0.18, 1.10, 1.44);
    headXZ = clamp(1.02 + pos * 0.06, 0.98, 1.10);
  } else {
    torsoX = clamp(1.0 + delta * 0.34, 0.78, 1.52);
    torsoZ = clamp(1.0 + delta * 0.40, 0.78, 1.60);
    abdomenX = clamp(1.0 + delta * 0.54, 0.74, 1.80);
    abdomenZ = clamp(1.0 + delta * 0.62, 0.74, 1.92);
    hipsX = clamp(1.0 + delta * 0.45, 0.80, 1.68);
    hipsZ = clamp(1.0 + delta * 0.47, 0.80, 1.72);
    armXZ = clamp(1.0 + delta * 0.38, 0.74, 1.58);
    legXZ = clamp(1.0 + delta * 0.42, 0.76, 1.64);
    headXZ = clamp(1.0 + delta * 0.14, 0.92, 1.20);
  }

  if (sex === "female") {
    torsoX *= 0.91;
    armXZ *= 0.90;
    hipsX *= 1.08;
    hipsZ *= 1.06;
    legXZ *= 1.05;
  }

  return {
    Torso: { sx: torsoX, sz: torsoZ },
    Abdomen: { sx: abdomenX, sz: abdomenZ },
    Hips: { sx: hipsX, sz: hipsZ },
    LeftArm: { sx: armXZ, sz: armXZ },
    RightArm: { sx: armXZ, sz: armXZ },
    LeftLeg: { sx: legXZ, sz: legXZ },
    RightLeg: { sx: legXZ, sz: legXZ },
    HeadGroup: { sx: headXZ, sz: headXZ },
  };
}

export default function FitnessAvatar3D({
  category,
  sex,
  bmi,
  isFallback = false,
  heightPx = 440,
}: FitnessAvatar3DProps) {
  const wrapRef = useRef<HTMLDivElement | null>(null);
  const targetRef = useRef(computeMorphTargets(category, sex, bmi));
  const sexRef = useRef<SexType>(sex);
  const femaleHairRef = useRef<THREE.Object3D | null>(null);

  const [loading, setLoading] = useState(true);
  const [errorText, setErrorText] = useState<string | null>(null);

  // Update morph targets smoothly whenever category / sex / bmi changes
  useEffect(() => {
    targetRef.current = computeMorphTargets(category, sex, bmi);
    sexRef.current = sex;
    if (femaleHairRef.current) {
      femaleHairRef.current.visible = sex === "female";
    }
  }, [category, sex, bmi]);

  useEffect(() => {
    const container = wrapRef.current;
    if (!container) return;

    let rafId = 0;
    let disposed = false;
    let renderer: THREE.WebGLRenderer | null = null;
    let controls: OrbitControls | null = null;

    try {
      const width = container.clientWidth || 400;
      const height = container.clientHeight || heightPx;

      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
      renderer.setClearColor(0xeceef1, 1);
      renderer.setSize(width, height);
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.outputColorSpace = THREE.SRGBColorSpace;
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFSoftShadowMap;
      container.innerHTML = "";
      container.appendChild(renderer.domElement);

      const scene = new THREE.Scene();
      scene.background = new THREE.Color(0xeceef1);

      const camera = new THREE.PerspectiveCamera(34, width / height, 1, 1000);
      camera.position.set(56, 62, 192);

      controls = new OrbitControls(camera, renderer.domElement);
      controls.target.set(0, 41, 0);
      controls.enableDamping = true;
      controls.dampingFactor = 0.08;
      controls.enablePan = false;
      controls.minDistance = 95;
      controls.maxDistance = 280;
      controls.minPolarAngle = 0.25;
      controls.maxPolarAngle = Math.PI / 2 + 0.06;
      controls.update();

      // Soft three-point studio lighting
      scene.add(new THREE.HemisphereLight(0xffffff, 0xd1d5db, 0.72));
      const keyLight = new THREE.DirectionalLight(0xfff9f0, 0.95);
      keyLight.position.set(110, 190, 150);
      keyLight.castShadow = true;
      keyLight.shadow.mapSize.set(1024, 1024);
      keyLight.shadow.camera.left = -70;
      keyLight.shadow.camera.right = 70;
      keyLight.shadow.camera.top = 110;
      keyLight.shadow.camera.bottom = -20;
      keyLight.shadow.camera.near = 20;
      keyLight.shadow.camera.far = 450;
      scene.add(keyLight);

      const fillLight = new THREE.DirectionalLight(0xe8f1fa, 0.45);
      fillLight.position.set(-140, 110, 100);
      scene.add(fillLight);

      const rimLight = new THREE.DirectionalLight(0xffffff, 0.48);
      rimLight.position.set(0, 130, -150);
      scene.add(rimLight);

      const loader = new GLTFLoader();
      loader.load(
        "/assets/avatar.glb",
        (gltf) => {
          if (disposed) return;
          const root = gltf.scene;
          root.traverse((obj) => {
            if ((obj as THREE.Mesh).isMesh) {
              obj.castShadow = obj.name !== "StudioPlatform";
              obj.receiveShadow = true;
            }
          });
          scene.add(root);

          const hair = root.getObjectByName("FemaleHairBack") || null;
          femaleHairRef.current = hair;
          if (hair) hair.visible = sexRef.current === "female";

          const objects: Partial<Record<PartName, THREE.Object3D>> = {};
          const base: Partial<Record<PartName, BaseTransform>> = {};
          const cur: Record<PartName, { sx: number; sz: number }> = {
            Torso: { sx: 1, sz: 1 },
            Abdomen: { sx: 1, sz: 1 },
            Hips: { sx: 1, sz: 1 },
            LeftArm: { sx: 1, sz: 1 },
            RightArm: { sx: 1, sz: 1 },
            LeftLeg: { sx: 1, sz: 1 },
            RightLeg: { sx: 1, sz: 1 },
            HeadGroup: { sx: 1, sz: 1 },
          };

          for (const name of PART_NAMES) {
            const obj = root.getObjectByName(name);
            if (obj) {
              objects[name] = obj;
              base[name] = {
                sx: obj.scale.x,
                sy: obj.scale.y,
                sz: obj.scale.z,
                px: obj.position.x,
                py: obj.position.y,
                pz: obj.position.z,
                rz: obj.rotation.z,
              };
            }
          }

          setLoading(false);
          const clock = new THREE.Clock();

          const animate = () => {
            if (disposed) return;
            rafId = requestAnimationFrame(animate);
            const t = clock.getElapsedTime();
            const breath = Math.sin(t * 2.0) * 0.016;
            const sway = Math.sin(t * 2.0) * 0.014;
            const targets = targetRef.current;

            for (const name of PART_NAMES) {
              const obj = objects[name];
              const b = base[name];
              if (!obj || !b) continue;

              const tgt = targets[name];
              cur[name].sx += (tgt.sx - cur[name].sx) * 0.09;
              cur[name].sz += (tgt.sz - cur[name].sz) * 0.09;

              let mx = cur[name].sx;
              let mz = cur[name].sz;
              if (name === "Torso") {
                mx *= 1.0 + breath * 0.7;
                mz *= 1.0 + breath;
              } else if (name === "Abdomen") {
                mz *= 1.0 + breath * 0.45;
              }

              // Scale X and Z outward while keeping Y (height) constant
              obj.scale.x = b.sx * mx;
              obj.scale.y = b.sy;
              obj.scale.z = b.sz * mz;
            }

            const torsoScaleX = cur.Torso.sx;
            const armScaleX = cur.LeftArm.sx;
            const hipScaleX = cur.Hips.sx;
            const armClearance =
              Math.max(0, torsoScaleX - 1.0) * 6.2 + Math.max(0, armScaleX - 1.0) * 1.4;
            const armAngleOut = 0.05 + Math.max(0, torsoScaleX - 1.0) * 0.14;

            if (objects.LeftArm && base.LeftArm) {
              objects.LeftArm.position.x = base.LeftArm.px - armClearance;
              objects.LeftArm.rotation.z = base.LeftArm.rz - armAngleOut - sway;
            }
            if (objects.RightArm && base.RightArm) {
              objects.RightArm.position.x = base.RightArm.px + armClearance;
              objects.RightArm.rotation.z = base.RightArm.rz + armAngleOut + sway;
            }
            const legShift = (hipScaleX - 1.0) * 4.4;
            if (objects.LeftLeg && base.LeftLeg) {
              objects.LeftLeg.position.x = base.LeftLeg.px - legShift;
            }
            if (objects.RightLeg && base.RightLeg) {
              objects.RightLeg.position.x = base.RightLeg.px + legShift;
            }

            controls?.update();
            renderer?.render(scene, camera);
          };
          animate();
        },
        undefined,
        (err) => {
          if (disposed) return;
          setLoading(false);
          setErrorText(
            err instanceof Error ? err.message : "Failed to load /assets/avatar.glb"
          );
        }
      );

      const handleResize = () => {
        if (!container || !renderer) return;
        const w = container.clientWidth || 400;
        const h = container.clientHeight || heightPx;
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        renderer.setSize(w, h);
      };
      window.addEventListener("resize", handleResize);

      return () => {
        disposed = true;
        cancelAnimationFrame(rafId);
        window.removeEventListener("resize", handleResize);
        controls?.dispose();
        renderer?.dispose();
      };
    } catch (err) {
      setLoading(false);
      setErrorText(err instanceof Error ? err.message : String(err));
    }
  }, [heightPx]);

  return (
    <div
      style={{
        position: "relative",
        width: "100%",
        height: `${heightPx}px`,
        backgroundColor: "#eceef1",
        border: "1px solid #d5dae0",
        borderRadius: "12px",
        overflow: "hidden",
      }}
    >
      <div
        style={{
          position: "absolute",
          top: 12,
          left: 12,
          right: 12,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          pointerEvents: "none",
          zIndex: 10,
        }}
      >
        <span
          style={{
            backgroundColor: isFallback ? "#6b7280" : "#174932",
            color: "#ffffff",
            padding: "5px 11px",
            borderRadius: "6px",
            fontSize: "12px",
            fontWeight: 650,
          }}
        >
          {category}
        </span>
        <span
          style={{
            backgroundColor: "#ffffff",
            border: "1px solid #d1d5db",
            color: "#374151",
            padding: "5px 11px",
            borderRadius: "6px",
            fontSize: "12px",
            fontWeight: 600,
          }}
        >
          {sex === "female" ? "Female" : "Male"} Profile
        </span>
      </div>

      {loading && !errorText && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            backgroundColor: "#eceef1",
            color: "#374151",
            fontSize: "13px",
            fontWeight: 550,
            zIndex: 20,
          }}
        >
          Loading 3D Fitness Avatar…
        </div>
      )}

      {errorText && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            padding: "20px",
            textAlign: "center",
            backgroundColor: "#eceef1",
            color: "#374151",
            fontSize: "13px",
            gap: "8px",
            zIndex: 30,
          }}
        >
          <strong>3D Avatar viewer unavailable in this browser environment.</strong>
          <pre
            style={{
              backgroundColor: "#ffffff",
              border: "1px solid #d1d5db",
              borderRadius: "6px",
              padding: "8px 10px",
              color: "#991b1b",
              fontSize: "11px",
              maxWidth: "100%",
              overflow: "auto",
              whiteSpace: "pre-wrap",
            }}
          >
            {errorText}
          </pre>
        </div>
      )}

      <div
        ref={wrapRef}
        style={{ width: "100%", height: "100%", cursor: "grab" }}
      />

      <div
        style={{
          position: "absolute",
          bottom: 10,
          left: 12,
          right: 12,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          pointerEvents: "none",
          zIndex: 10,
          fontSize: "11px",
          color: "#6b7280",
          backgroundColor: "#f9fafb",
          border: "1px solid #e5e7eb",
          padding: "5px 10px",
          borderRadius: "6px",
        }}
      >
        <span>Drag to rotate 360° · Scroll / pinch to zoom</span>
        <span>{typeof bmi === "number" ? `BMI ${bmi.toFixed(1)}` : "Illustrative 3D"}</span>
      </div>
    </div>
  );
}

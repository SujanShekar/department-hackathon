"""Reusable 3D AI Fitness Avatar component (Spline-exported GLB + Three.js GLTFLoader)."""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import streamlit.components.v1 as components

from poshanai.config import ROOT_DIR

SPLINE_SCENE_URL = "https://prod.spline.design/6reVzhCmmQkGAHLr/scene.splinecode"
LOCAL_GLB_PATH = ROOT_DIR / "assets" / "avatar.glb"
VENDOR_DIR = ROOT_DIR / "assets" / "vendor"


@dataclass(frozen=True)
class AvatarProfile:
    """Illustrative visual body-profile derived from backend assessment."""

    category: str  # "Slim" | "Fit" | "Built / Muscular" | "Obese"
    sex: str  # "male" | "female"
    explanation: str
    is_fallback: bool = False


def visual_bmi_band(bmi: float) -> str:
    """Frontend-only visual band helper for illustrative projected-weight previews."""
    if bmi < 18.5:
        return "Underweight"
    if bmi < 23.0:
        return "Normal"
    if bmi < 25.0:
        return "Overweight"
    return "Obese"


def map_assessment_to_avatar_profile(
    sex: str,
    bmi: float | None,
    bmi_category: str | None,
    activity_tier: str | None,
    workout_minutes: float = 0.0,
    workout_days_per_week: int = 0,
    workout_type: str = "walking",
) -> AvatarProfile:
    """Map backend assessment fields to an illustrative visual body-profile.

    Important:
    - This is a frontend-only *illustrative visual mapping*, separate from the
      backend's nutritional/BMI classification (`bmi_category`, `weight_class_12w`).
    - BMI alone cannot distinguish muscular, fit, and higher-adiposity bodies, so
      this mapping combines `bmi_category`, `activity_tier`, and workout routine.
    """
    sex_norm = "female" if str(sex).strip().lower() == "female" else "male"

    if bmi is None or not bmi_category:
        return AvatarProfile(
            category="Fit",
            sex=sex_norm,
            explanation=(
                "Awaiting full assessment from the backend. Showing a default balanced "
                "avatar until your profile, food log, and workout data are submitted."
            ),
            is_fallback=True,
        )

    tier = (activity_tier or "sedentary").strip().lower()
    is_strength_or_high_activity = (
        workout_type.strip().lower() in {"gym", "weights", "sports", "running", "cycling"}
        and workout_minutes >= 35
        and workout_days_per_week >= 3
    )

    if bmi_category == "Underweight":
        return AvatarProfile(
            category="Slim",
            sex=sex_norm,
            explanation=(
                f"Mapped to Slim (illustrative): backend BMI is {bmi} kg/m² "
                f"({bmi_category} by Asian-Indian cut-offs), indicating a leaner frame."
            ),
        )

    if bmi_category == "Normal":
        if tier == "heavy" or (is_strength_or_high_activity and bmi >= 21.0):
            return AvatarProfile(
                category="Built / Muscular",
                sex=sex_norm,
                explanation=(
                    f"Mapped to Built / Muscular (illustrative): backend BMI is {bmi} kg/m² "
                    f"({bmi_category}) combined with regular {workout_type} "
                    f"({workout_minutes:.0f} min, {workout_days_per_week} days/wk)."
                ),
            )
        if tier == "sedentary" and bmi < 19.8:
            return AvatarProfile(
                category="Slim",
                sex=sex_norm,
                explanation=(
                    f"Mapped to Slim (illustrative): backend BMI is {bmi} kg/m² "
                    f"({bmi_category}) with a lower activity tier ({tier})."
                ),
            )
        return AvatarProfile(
            category="Fit",
            sex=sex_norm,
            explanation=(
                f"Mapped to Fit (illustrative): backend BMI is {bmi} kg/m² "
                f"({bmi_category}) with balanced activity ({tier})."
            ),
        )

    if bmi_category == "Overweight":
        if tier in {"moderate", "heavy"} and is_strength_or_high_activity:
            return AvatarProfile(
                category="Built / Muscular",
                sex=sex_norm,
                explanation=(
                    f"Mapped to Built / Muscular (illustrative): backend BMI is {bmi} kg/m² "
                    f"({bmi_category}), but frequent {workout_type} ({workout_days_per_week} days/wk) "
                    "suggests higher lean-mass contribution rather than adiposity alone."
                ),
            )
        if tier in {"moderate", "heavy"} and bmi < 23.8:
            return AvatarProfile(
                category="Fit",
                sex=sex_norm,
                explanation=(
                    f"Mapped to Fit (illustrative): backend BMI is {bmi} kg/m² ({bmi_category}) "
                    f"with an active {tier} routine."
                ),
            )
        return AvatarProfile(
            category="Obese",
            sex=sex_norm,
            explanation=(
                f"Mapped to Obese (illustrative): backend BMI is {bmi} kg/m² ({bmi_category}) "
                f"with a {tier} activity pattern. Visual category only, not a medical diagnosis."
            ),
        )

    # bmi_category == "Obese"
    if tier == "heavy" and is_strength_or_high_activity and bmi < 27.5:
        return AvatarProfile(
            category="Built / Muscular",
            sex=sex_norm,
            explanation=(
                f"Mapped to Built / Muscular (illustrative): backend BMI is {bmi} kg/m² ({bmi_category}), "
                f"paired with heavy {workout_type} training. Visual estimate only."
            ),
        )

    return AvatarProfile(
        category="Obese",
        sex=sex_norm,
        explanation=(
            f"Mapped to Obese (illustrative): backend BMI is {bmi} kg/m² ({bmi_category} "
            "by Asian-Indian cut-offs). Visual category only, not a medical diagnosis."
        ),
    )


@lru_cache(maxsize=1)
def _load_glb_base64(path: Path = LOCAL_GLB_PATH) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Avatar GLB asset not found at {path}")
    return base64.b64encode(path.read_bytes()).decode("ascii")


@lru_cache(maxsize=1)
def _load_vendor_scripts() -> tuple[str, str, str]:
    three_js = (VENDOR_DIR / "three.min.js").read_text(encoding="utf-8")
    orbit_js = (VENDOR_DIR / "OrbitControls.js").read_text(encoding="utf-8")
    gltf_js = (VENDOR_DIR / "GLTFLoader.js").read_text(encoding="utf-8")
    return three_js, orbit_js, gltf_js


def render_3d_avatar(
    profile: AvatarProfile,
    height_px: int = 460,
    bmi: float | None = None,
    weight_kg: float | None = None,
) -> None:
    """Render the Spline-built human GLB offline via Three.js GLTFLoader inside Streamlit."""
    glb_b64 = _load_glb_base64()
    three_js, orbit_js, gltf_js = _load_vendor_scripts()

    config_json = json.dumps(
        {
            "glbBase64": glb_b64,
            "splineUrl": SPLINE_SCENE_URL,
            "category": profile.category,
            "sex": profile.sex,
            "isFallback": profile.is_fallback,
            "bmi": bmi,
            "weightKg": weight_kg,
        }
    )

    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 100%;
    height: {height_px}px;
    overflow: hidden;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background-color: #ECEEF1;
    border: 1px solid #D5DAE0;
    border-radius: 12px;
    position: relative;
    color: #111827;
  }}
  #canvas-wrap {{
    width: 100%;
    height: 100%;
    cursor: grab;
  }}
  #canvas-wrap:active {{ cursor: grabbing; }}
  .hud-top {{
    position: absolute;
    top: 12px;
    left: 12px;
    right: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    pointer-events: none;
    z-index: 10;
  }}
  .badge {{
    background-color: #FFFFFF;
    border: 1px solid #D1D5DB;
    padding: 5px 11px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.01em;
    color: #374151;
  }}
  .badge-accent {{
    background-color: #1B4332;
    border-color: #1B4332;
    color: #FFFFFF;
  }}
  .hud-bottom {{
    position: absolute;
    bottom: 10px;
    left: 12px;
    right: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    pointer-events: none;
    z-index: 10;
    font-size: 11px;
    color: #6B7280;
    background-color: #F9FAFB;
    border: 1px solid #E5E7EB;
    padding: 5px 10px;
    border-radius: 6px;
  }}
  #loading-overlay {{
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    background-color: #ECEEF1;
    color: #374151;
    font-size: 13px;
    font-weight: 500;
    gap: 10px;
    z-index: 20;
  }}
  .spinner {{
    width: 24px;
    height: 24px;
    border: 3px solid #D1D5DB;
    border-top-color: #1B4332;
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
  }}
  @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
  #fallback-msg {{
    display: none;
    position: absolute;
    inset: 0;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 20px;
    color: #374151;
    background-color: #ECEEF1;
    font-size: 13px;
    gap: 8px;
    z-index: 30;
  }}
  #error-detail {{
    background-color: #FFFFFF;
    border: 1px solid #D1D5DB;
    border-radius: 6px;
    padding: 8px 10px;
    color: #991B1B;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 11px;
    max-width: 100%;
    max-height: 150px;
    overflow: auto;
    text-align: left;
    white-space: pre-wrap;
    word-break: break-word;
  }}
</style>
</head>
<body>
  <div class="hud-top">
    <span class="badge badge-accent">{profile.category}</span>
    <span class="badge">{profile.sex.capitalize()} Profile</span>
  </div>

  <div id="loading-overlay">
    <div class="spinner"></div>
    <span>Initializing 3D Avatar…</span>
  </div>

  <div id="canvas-wrap"></div>

  <div class="hud-bottom">
    <span>Drag to rotate 360° · Scroll / pinch to zoom</span>
    <span>{f"BMI {bmi:.1f}" if isinstance(bmi, (int, float)) else "Illustrative 3D"}</span>
  </div>

  <div id="fallback-msg">
    <strong>3D Avatar viewer unavailable in this browser environment.</strong>
    <span>Nutritional assessment remains active on the dashboard.</span>
    <pre id="error-detail"></pre>
  </div>

  <script>{three_js}</script>
  <script>{orbit_js}</script>
  <script>{gltf_js}</script>
  <script>
    (function() {{
      const cfg = {config_json};
      const container = document.getElementById('canvas-wrap');
      const loaderEl = document.getElementById('loading-overlay');
      const fallbackEl = document.getElementById('fallback-msg');
      const errDetailEl = document.getElementById('error-detail');

      function showError(stage, err) {{
        loaderEl.style.display = 'none';
        fallbackEl.style.display = 'flex';
        const msg = err ? (err.stack || err.message || String(err)) : 'Unknown error';
        errDetailEl.textContent = '[' + stage + '] ' + msg;
      }}

      function computeTargets(category, sex, bmi) {{
        const defaultBmiMap = {{
          "Slim": 17.5,
          "Fit": 21.2,
          "Built / Muscular": 24.5,
          "Obese": 29.5
        }};
        const rawBmi = (typeof bmi === "number" && bmi > 0) ? bmi : (defaultBmiMap[category] || 21.2);
        const clampedBmi = Math.max(15.5, Math.min(38.5, rawBmi));
        const delta = (clampedBmi - 21.5) / 10.0;
        const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

        let torsoX, torsoZ, abdomenX, abdomenZ, hipsX, hipsZ, armXZ, legXZ, headXZ;

        if (category === "Built / Muscular") {{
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
        }} else {{
          torsoX = clamp(1.0 + delta * 0.34, 0.78, 1.52);
          torsoZ = clamp(1.0 + delta * 0.40, 0.78, 1.60);
          abdomenX = clamp(1.0 + delta * 0.54, 0.74, 1.80);
          abdomenZ = clamp(1.0 + delta * 0.62, 0.74, 1.92);
          hipsX = clamp(1.0 + delta * 0.45, 0.80, 1.68);
          hipsZ = clamp(1.0 + delta * 0.47, 0.80, 1.72);
          armXZ = clamp(1.0 + delta * 0.38, 0.74, 1.58);
          legXZ = clamp(1.0 + delta * 0.42, 0.76, 1.64);
          headXZ = clamp(1.0 + delta * 0.14, 0.92, 1.20);
        }}

        if (sex === "female") {{
          torsoX *= 0.91;
          armXZ *= 0.90;
          hipsX *= 1.08;
          hipsZ *= 1.06;
          legXZ *= 1.05;
        }}

        return {{
          Torso:     {{ sx: torsoX,   sz: torsoZ }},
          Abdomen:   {{ sx: abdomenX, sz: abdomenZ }},
          Hips:      {{ sx: hipsX,    sz: hipsZ }},
          LeftArm:   {{ sx: armXZ,    sz: armXZ }},
          RightArm:  {{ sx: armXZ,    sz: armXZ }},
          LeftLeg:   {{ sx: legXZ,    sz: legXZ }},
          RightLeg:  {{ sx: legXZ,    sz: legXZ }},
          HeadGroup: {{ sx: headXZ,   sz: headXZ }}
        }};
      }}

      try {{
        if (typeof THREE === 'undefined' || !THREE.GLTFLoader || !THREE.OrbitControls) {{
          throw new Error('Three.js or GLTFLoader/OrbitControls failed to initialize.');
        }}

        const width = container.clientWidth || 420;
        const height = container.clientHeight || {height_px};
        const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: false }});
        renderer.setClearColor(0xECEEF1, 1);
        renderer.setSize(width, height);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
        renderer.outputEncoding = THREE.sRGBEncoding;
        renderer.shadowMap.enabled = true;
        renderer.shadowMap.type = THREE.PCFSoftShadowMap;
        container.appendChild(renderer.domElement);

        const scene = new THREE.Scene();
        scene.background = new THREE.Color(0xECEEF1);

        // Model height is ~90 units (feet at y=0, crown at y=90); frame full body cleanly above bottom HUD
        const camera = new THREE.PerspectiveCamera(34, width / height, 1, 1000);
        camera.position.set(56, 62, 192);

        const controls = new THREE.OrbitControls(camera, renderer.domElement);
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

        // Decode base64 GLB into ArrayBuffer (100% offline)
        const bin = atob(cfg.glbBase64);
        const bytes = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);

        const gltfLoader = new THREE.GLTFLoader();
        gltfLoader.parse(
          bytes.buffer,
          '',
          function(gltf) {{
            const root = gltf.scene;
            root.traverse((obj) => {{
              if (obj.isMesh) {{
                obj.castShadow = obj.name !== 'StudioPlatform';
                obj.receiveShadow = true;
              }}
            }});
            scene.add(root);

            const femaleHair = root.getObjectByName('FemaleHairBack');
            if (femaleHair) {{
              femaleHair.visible = (cfg.sex === 'female');
            }}

            const names = ['Torso', 'Abdomen', 'Hips', 'LeftArm', 'RightArm', 'LeftLeg', 'RightLeg', 'HeadGroup'];
            const objects = {{}};
            const base = {{}};
            const cur = {{}};

            for (const name of names) {{
              const obj = root.getObjectByName(name);
              if (obj) {{
                objects[name] = obj;
                base[name] = {{
                  sx: obj.scale.x,
                  sy: obj.scale.y,
                  sz: obj.scale.z,
                  px: obj.position.x,
                  py: obj.position.y,
                  pz: obj.position.z,
                  rz: obj.rotation.z
                }};
                cur[name] = {{ sx: 1.0, sz: 1.0 }};
              }}
            }}

            const targets = computeTargets(cfg.category, cfg.sex, cfg.bmi);
            loaderEl.style.opacity = '0';
            loaderEl.style.display = 'none';

            const clock = new THREE.Clock();
            function animate() {{
              requestAnimationFrame(animate);
              const t = clock.getElapsedTime();
              const breath = Math.sin(t * 2.0) * 0.016;
              const sway = Math.sin(t * 2.0) * 0.014;

              for (const name of names) {{
                const obj = objects[name];
                if (!obj) continue;
                const tgt = targets[name];
                cur[name].sx += (tgt.sx - cur[name].sx) * 0.08;
                cur[name].sz += (tgt.sz - cur[name].sz) * 0.08;

                let mx = cur[name].sx;
                let mz = cur[name].sz;
                if (name === 'Torso') {{
                  mx *= (1.0 + breath * 0.7);
                  mz *= (1.0 + breath);
                }} else if (name === 'Abdomen') {{
                  mz *= (1.0 + breath * 0.45);
                }}

                // Scale X and Z outward while keeping Y (height) constant
                obj.scale.x = base[name].sx * mx;
                obj.scale.y = base[name].sy;
                obj.scale.z = base[name].sz * mz;
              }}

              const torsoScaleX = cur.Torso ? cur.Torso.sx : 1.0;
              const armScaleX = cur.LeftArm ? cur.LeftArm.sx : 1.0;
              const hipScaleX = cur.Hips ? cur.Hips.sx : 1.0;
              const armClearance = Math.max(0, torsoScaleX - 1.0) * 6.2 + Math.max(0, armScaleX - 1.0) * 1.4;
              const armAngleOut = 0.05 + Math.max(0, torsoScaleX - 1.0) * 0.14;

              if (objects.LeftArm) {{
                objects.LeftArm.position.x = base.LeftArm.px - armClearance;
                objects.LeftArm.rotation.z = base.LeftArm.rz - armAngleOut - sway;
              }}
              if (objects.RightArm) {{
                objects.RightArm.position.x = base.RightArm.px + armClearance;
                objects.RightArm.rotation.z = base.RightArm.rz + armAngleOut + sway;
              }}
              const legShift = (hipScaleX - 1.0) * 4.4;
              if (objects.LeftLeg) {{
                objects.LeftLeg.position.x = base.LeftLeg.px - legShift;
              }}
              if (objects.RightLeg) {{
                objects.RightLeg.position.x = base.RightLeg.px + legShift;
              }}

              controls.update();
              renderer.render(scene, camera);
            }}
            animate();
          }},
          function(err) {{
            showError('GLTFLoader.parse', err);
          }}
        );

        window.addEventListener('resize', () => {{
          const w = container.clientWidth || 420;
          const h = container.clientHeight || {height_px};
          camera.aspect = w / h;
          camera.updateProjectionMatrix();
          renderer.setSize(w, h);
        }});
      }} catch (err) {{
        showError('three-init', err);
      }}
    }})();
  </script>
</body>
</html>
"""
    components.html(html, height=height_px + 4, scrolling=False)

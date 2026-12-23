"""Build the sculpted Spline-matched 3D human figure as a self-contained binary glTF (.glb)."""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT_GLB = ROOT / "assets" / "avatar.glb"


def _catmull_rom_sample(pts: np.ndarray, steps_per_seg: int = 5) -> np.ndarray:
    """Interpolate a 2D/N-D polyline with Catmull-Rom splines."""
    if len(pts) < 2:
        return pts
    ext = np.vstack([pts[0:1], pts, pts[-1:]])
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        n_steps = steps_per_seg if i < len(ext) - 3 else steps_per_seg + 1
        for s in range(n_steps):
            t = s / steps_per_seg
            t2 = t * t
            t3 = t2 * t
            val = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(val)
    return np.array(out, dtype=np.float32)


def _compute_normals(verts: np.ndarray, indices: np.ndarray) -> np.ndarray:
    """Compute smooth vertex normals from indexed triangles."""
    normals = np.zeros_like(verts, dtype=np.float32)
    v0 = verts[indices[:, 0]]
    v1 = verts[indices[:, 1]]
    v2 = verts[indices[:, 2]]
    face_n = np.cross(v1 - v0, v2 - v0)
    np.add.at(normals, indices[:, 0], face_n)
    np.add.at(normals, indices[:, 1], face_n)
    np.add.at(normals, indices[:, 2], face_n)
    lens = np.linalg.norm(normals, axis=1, keepdims=True)
    lens = np.where(lens < 1e-8, 1.0, lens)
    return (normals / lens).astype(np.float32)


def make_loft_mesh(
    sections: list[tuple[float, float, float, float, float]],
    radial_segs: int = 32,
    smooth: int = 5,
    axis: str = "y",
    rounded_power: float = 2.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build a closed smooth lofted mesh from (x, y, z, width, depth_or_height) sections."""
    arr = np.array(sections, dtype=np.float32)
    sampled = _catmull_rom_sample(arr, steps_per_seg=smooth)
    n_rings = len(sampled)

    thetas = np.linspace(0, 2 * math.pi, radial_segs, endpoint=False)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)
    if rounded_power != 2.0:
        exp = 2.0 / rounded_power
        cos_t = np.sign(cos_t) * (np.abs(cos_t) ** exp)
        sin_t = np.sign(sin_t) * (np.abs(sin_t) ** exp)

    verts_list = []
    for cx, cy, cz, w, d in sampled:
        rx = w * 0.5
        rz = d * 0.5
        for c, s in zip(cos_t, sin_t):
            if axis == "y":
                verts_list.append([cx + s * rx, cy, cz + c * rz])
            else:
                # Shoe along Z axis: w = X width, d = Y height
                verts_list.append([cx + s * rx, cy + c * rz, cz])

    # Cap centers (bottom & top)
    b_idx = len(verts_list)
    verts_list.append([float(sampled[0][0]), float(sampled[0][1]), float(sampled[0][2])])
    t_idx = len(verts_list)
    verts_list.append([float(sampled[-1][0]), float(sampled[-1][1]), float(sampled[-1][2])])

    verts = np.array(verts_list, dtype=np.float32)
    tris = []
    for r in range(n_rings - 1):
        base0 = r * radial_segs
        base1 = (r + 1) * radial_segs
        for j in range(radial_segs):
            jn = (j + 1) % radial_segs
            a, b = base0 + j, base0 + jn
            c, d = base1 + j, base1 + jn
            tris.append([a, b, d])
            tris.append([a, d, c])

    # Caps
    top_base = (n_rings - 1) * radial_segs
    for j in range(radial_segs):
        jn = (j + 1) % radial_segs
        tris.append([b_idx, jn, j])
        tris.append([t_idx, top_base + j, top_base + jn])

    indices = np.array(tris, dtype=np.uint16)
    normals = _compute_normals(verts, indices)
    return verts, normals, indices


def make_head_mesh() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build sculpted head mesh with brow, cheeks, chin, and jaw contour."""
    lat_segs, lon_segs = 28, 36
    bumps = [
        ((0.0, 0.28, 0.96), 0.45, 0.38),
        ((-0.52, -0.08, 0.85), 0.42, 0.32),
        ((0.52, -0.08, 0.85), 0.42, 0.32),
        ((0.0, -0.78, 0.62), 0.55, 0.34),
        ((0.0, -0.45, 0.89), 0.25, 0.35),
        ((0.0, 0.05, 0.99), -0.35, 0.26),
    ]
    verts = []
    for i in range(lat_segs + 1):
        phi = (i / lat_segs) * math.pi
        sin_p, cos_p = math.sin(phi), math.cos(phi)
        for j in range(lon_segs + 1):
            theta = (j / lon_segs) * 2 * math.pi
            dx = sin_p * math.sin(theta)
            dy = cos_p
            dz = sin_p * math.cos(theta)
            jaw_taper = (1.0 + dy * 0.22) if dy < 0 else 1.0
            rx = 5.0 * jaw_taper
            ry = 6.2
            rz = 5.6 * (0.90 if dy < -0.2 else 1.0)
            extra = 0.0
            for (bx, by, bz), amt, spread in bumps:
                dot = max(-1.0, min(1.0, dx * bx + dy * by + dz * bz))
                ang = math.acos(dot)
                extra += amt * math.exp(-(ang * ang) / (2.0 * spread * spread))
            verts.append([dx * (rx + extra), 83.2 + dy * (ry + extra * 0.5), dz * (rz + extra)])

    tris = []
    for i in range(lat_segs):
        for j in range(lon_segs):
            a = i * (lon_segs + 1) + j
            b = a + lon_segs + 1
            tris.append([a, b, a + 1])
            tris.append([b, b + 1, a + 1])

    v_arr = np.array(verts, dtype=np.float32)
    i_arr = np.array(tris, dtype=np.uint16)
    n_arr = _compute_normals(v_arr, i_arr)
    return v_arr, n_arr, i_arr


def make_ellipsoid(
    cx: float, cy: float, cz: float, rx: float, ry: float, rz: float, segs: int = 16
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    verts = []
    for i in range(segs + 1):
        phi = (i / segs) * math.pi
        sp, cp = math.sin(phi), math.cos(phi)
        for j in range(segs + 1):
            th = (j / segs) * 2 * math.pi
            verts.append([cx + sp * math.sin(th) * rx, cy + cp * ry, cz + sp * math.cos(th) * rz])
    tris = []
    for i in range(segs):
        for j in range(segs):
            a = i * (segs + 1) + j
            b = a + segs + 1
            tris.append([a, b, a + 1])
            tris.append([b, b + 1, a + 1])
    v_arr = np.array(verts, dtype=np.float32)
    i_arr = np.array(tris, dtype=np.uint16)
    return v_arr, _compute_normals(v_arr, i_arr), i_arr


def make_box(
    cx: float, cy: float, cz: float, w: float, h: float, d: float
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    hw, hh, hd = w * 0.5, h * 0.5, d * 0.5
    corners = np.array(
        [
            [cx - hw, cy - hh, cz + hd],
            [cx + hw, cy - hh, cz + hd],
            [cx + hw, cy + hh, cz + hd],
            [cx - hw, cy + hh, cz + hd],
            [cx - hw, cy - hh, cz - hd],
            [cx + hw, cy - hh, cz - hd],
            [cx + hw, cy + hh, cz - hd],
            [cx - hw, cy + hh, cz - hd],
        ],
        dtype=np.float32,
    )
    tris = np.array(
        [
            [0, 1, 2], [0, 2, 3],
            [5, 4, 7], [5, 7, 6],
            [4, 0, 3], [4, 3, 7],
            [1, 5, 6], [1, 6, 2],
            [3, 2, 6], [3, 6, 7],
            [4, 5, 1], [4, 1, 0],
        ],
        dtype=np.uint16,
    )
    return corners, _compute_normals(corners, tris), tris


def hex_to_rgba(hex_str: str) -> list[float]:
    h = hex_str.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    # Convert sRGB to linear for glTF baseColorFactor
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return [round(lin(r), 4), round(lin(g), 4), round(lin(b), 4), 1.0]


def build_glb(out_path: Path = OUT_GLB) -> None:
    materials_spec = [
        ("Shirt", "#1b4332", 0.72, 0.02),
        ("Shorts", "#1f2937", 0.78, 0.02),
        ("Skin", "#c98d6b", 0.56, 0.02),
        ("Hair", "#1f1b18", 0.85, 0.02),
        ("Shoe", "#f8fafc", 0.52, 0.02),
        ("EyeWhite", "#f8fafc", 0.30, 0.0),
        ("Pupil", "#1f2937", 0.25, 0.0),
        ("Lip", "#9f604b", 0.65, 0.0),
        ("Platform", "#d5dae0", 0.88, 0.03),
    ]
    mat_idx = {name: i for i, (name, _, _, _) in enumerate(materials_spec)}

    # Assemble mesh parts grouped under named glTF nodes
    nodes_def: list[dict] = []
    meshes_def: list[dict] = []
    accessors: list[dict] = []
    buffer_views: list[dict] = []
    bin_chunks: list[bytes] = []
    byte_offset = 0

    def append_bytes(data: bytes) -> tuple[int, int]:
        nonlocal byte_offset
        pad = (4 - (len(data) % 4)) % 4
        padded = data + (b"\x00" * pad)
        offset = byte_offset
        bin_chunks.append(padded)
        byte_offset += len(padded)
        return offset, len(data)

    def add_primitive(verts: np.ndarray, normals: np.ndarray, indices: np.ndarray, mat_name: str) -> dict:
        v_off, v_len = append_bytes(verts.astype(np.float32).tobytes())
        n_off, n_len = append_bytes(normals.astype(np.float32).tobytes())
        i_flat = indices.reshape(-1).astype(np.uint16)
        i_off, i_len = append_bytes(i_flat.tobytes())

        bv_v = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": v_off, "byteLength": v_len, "target": 34962})
        bv_n = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": n_off, "byteLength": n_len, "target": 34962})
        bv_i = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": i_off, "byteLength": i_len, "target": 34963})

        acc_v = len(accessors)
        accessors.append(
            {
                "bufferView": bv_v,
                "componentType": 5126,
                "count": int(len(verts)),
                "type": "VEC3",
                "min": [float(x) for x in verts.min(axis=0)],
                "max": [float(x) for x in verts.max(axis=0)],
            }
        )
        acc_n = len(accessors)
        accessors.append(
            {
                "bufferView": bv_n,
                "componentType": 5126,
                "count": int(len(normals)),
                "type": "VEC3",
            }
        )
        acc_i = len(accessors)
        accessors.append(
            {
                "bufferView": bv_i,
                "componentType": 5123,
                "count": int(len(i_flat)),
                "type": "SCALAR",
            }
        )
        return {
            "attributes": {"POSITION": acc_v, "NORMAL": acc_n},
            "indices": acc_i,
            "material": mat_idx[mat_name],
        }

    def add_mesh_node(
        name: str,
        parts: list[tuple[tuple[np.ndarray, np.ndarray, np.ndarray], str]],
        translation: list[float] | None = None,
        children: list[int] | None = None,
    ) -> int:
        prims = [add_primitive(v, n, idx, mat) for (v, n, idx), mat in parts]
        m_id = len(meshes_def)
        meshes_def.append({"name": name + "Mesh", "primitives": prims})
        node: dict = {"name": name, "mesh": m_id}
        if translation is not None:
            node["translation"] = translation
        if children:
            node["children"] = children
        n_id = len(nodes_def)
        nodes_def.append(node)
        return n_id

    # 1. Hips (centered at origin so X/Z scale expands outward symmetrically)
    hips_geo = make_loft_mesh(
        [
            (0, 40.5, -0.2, 13.8, 9.8),
            (0, 43.8, -0.7, 18.4, 13.2),
            (0, 47.8, -0.3, 18.2, 12.6),
            (0, 52.0, 0.0, 16.8, 11.6),
        ],
        radial_segs=32,
        smooth=5,
    )
    hips_node = add_mesh_node("Hips", [(hips_geo, "Shorts")])

    # 2. Abdomen
    abdomen_geo = make_loft_mesh(
        [
            (0, 49.0, 0.1, 16.6, 11.4),
            (0, 52.5, 0.4, 16.0, 11.2),
            (0, 56.0, 0.5, 16.5, 11.8),
            (0, 60.0, 0.3, 17.8, 12.6),
        ],
        radial_segs=32,
        smooth=5,
    )
    abdomen_node = add_mesh_node("Abdomen", [(abdomen_geo, "Shirt")])

    # 3. Torso
    torso_geo = make_loft_mesh(
        [
            (0, 58.0, 0.3, 17.4, 12.4),
            (0, 62.0, 0.4, 19.6, 13.6),
            (0, 66.5, 0.6, 22.4, 14.2),
            (0, 70.0, 0.1, 21.8, 12.8),
            (0, 72.2, -0.2, 11.2, 8.6),
            (0, 73.5, -0.3, 7.4, 7.2),
        ],
        radial_segs=32,
        smooth=5,
    )
    torso_node = add_mesh_node("Torso", [(torso_geo, "Shirt")])

    # 4. HeadGroup (with child FemaleHairBack for toggling by sex)
    female_hair_geo = make_loft_mesh(
        [
            (0, 74.5, -3.4, 10.6, 4.6),
            (0, 79.5, -3.6, 10.8, 5.2),
            (0, 84.5, -2.8, 10.4, 6.2),
        ],
        radial_segs=24,
        smooth=4,
    )
    female_hair_node = add_mesh_node("FemaleHairBack", [(female_hair_geo, "Hair")])

    neck_geo = make_loft_mesh(
        [
            (0, 72.5, -0.3, 7.0, 7.0),
            (0, 75.5, -0.2, 6.2, 6.4),
            (0, 78.5, 0.0, 6.4, 6.6),
        ],
        radial_segs=24,
        smooth=4,
    )
    head_geo = make_head_mesh()
    hair_geo = make_loft_mesh(
        [
            (0, 84.5, -0.8, 10.3, 11.5),
            (0, 87.2, -0.6, 9.9, 11.1),
            (0, 89.4, -0.2, 7.4, 8.6),
            (0, 90.4, 0.0, 2.0, 2.5),
        ],
        radial_segs=28,
        smooth=4,
    )
    nose_geo = make_loft_mesh(
        [
            (0, 84.2, 5.2, 1.0, 1.0),
            (0, 82.2, 6.2, 1.5, 1.4),
            (0, 81.4, 5.6, 1.2, 1.0),
        ],
        radial_segs=16,
        smooth=3,
    )
    head_parts = [
        (neck_geo, "Skin"),
        (head_geo, "Skin"),
        (hair_geo, "Hair"),
        (nose_geo, "Skin"),
        (make_ellipsoid(-1.9, 83.8, 5.35, 0.58, 0.42, 0.35), "EyeWhite"),
        (make_ellipsoid(1.9, 83.8, 5.35, 0.58, 0.42, 0.35), "EyeWhite"),
        (make_ellipsoid(-1.9, 83.8, 5.58, 0.33, 0.33, 0.22), "Pupil"),
        (make_ellipsoid(1.9, 83.8, 5.58, 0.33, 0.33, 0.22), "Pupil"),
        (make_ellipsoid(-5.05, 83.0, -0.2, 0.45, 1.05, 0.65), "Skin"),
        (make_ellipsoid(5.05, 83.0, -0.2, 0.45, 1.05, 0.65), "Skin"),
        (make_box(-1.9, 84.8, 5.35, 1.6, 0.35, 0.4), "Hair"),
        (make_box(1.9, 84.8, 5.35, 1.6, 0.35, 0.4), "Hair"),
        (make_box(0.0, 80.2, 5.20, 2.0, 0.35, 0.4), "Lip"),
    ]
    head_node = add_mesh_node("HeadGroup", head_parts, children=[female_hair_node])

    # 5. LeftArm and RightArm (origin at shoulder [+-11.4, 68.4, 0])
    arm_cap = make_ellipsoid(0.0, 0.0, 0.0, 3.2, 3.1, 3.2, segs=18)
    arm_sleeve = make_loft_mesh(
        [(0, 2.0, 0, 4.8, 5.0), (0, -1.0, 0, 6.4, 6.6), (0, -7.5, 0, 5.6, 5.8)],
        radial_segs=24,
        smooth=4,
    )
    arm_skin = make_loft_mesh(
        [
            (0, -6.0, 0, 5.2, 5.4),
            (0, -11.0, 0.2, 5.0, 5.3),
            (0, -14.5, 0.0, 4.4, 4.4),
            (0, -19.5, 0.3, 4.7, 4.6),
            (0, -26.5, 0.4, 3.2, 2.9),
        ],
        radial_segs=24,
        smooth=5,
    )
    arm_hand = make_loft_mesh(
        [(0, -26.0, 0.4, 3.0, 2.6), (0, -28.8, 0.5, 2.4, 3.6), (0, -31.5, 0.4, 1.6, 2.2)],
        radial_segs=18,
        smooth=3,
        rounded_power=3.0,
    )
    arm_parts = [(arm_cap, "Shirt"), (arm_sleeve, "Shirt"), (arm_skin, "Skin"), (arm_hand, "Skin")]
    left_arm_node = add_mesh_node("LeftArm", arm_parts, translation=[-11.4, 68.4, 0.0])
    right_arm_node = add_mesh_node("RightArm", arm_parts, translation=[11.4, 68.4, 0.0])

    # 6. LeftLeg and RightLeg (origin at [+-5.1, 0, 0])
    thigh_geo = make_loft_mesh(
        [
            (0, 21.0, 0.2, 6.0, 6.2),
            (0, 29.0, 0.4, 7.8, 8.4),
            (0, 38.0, 0.2, 8.8, 9.2),
            (0, 44.5, -0.2, 8.6, 8.8),
        ],
        radial_segs=26,
        smooth=5,
    )
    calf_geo = make_loft_mesh(
        [
            (0, 3.5, 0.0, 4.0, 4.3),
            (0, 9.0, -0.2, 4.7, 5.0),
            (0, 14.5, -0.6, 5.8, 6.3),
            (0, 19.5, 0.1, 5.4, 5.7),
            (0, 22.5, 0.2, 5.6, 5.8),
        ],
        radial_segs=24,
        smooth=5,
    )
    shoe_geo = make_loft_mesh(
        [
            (0, 2.0, -2.5, 4.8, 3.6),
            (0, 1.9, 1.0, 5.0, 3.4),
            (0, 1.5, 4.8, 5.2, 2.6),
            (0, 1.0, 6.8, 3.8, 1.5),
        ],
        radial_segs=20,
        smooth=4,
        axis="z",
        rounded_power=4.0,
    )
    leg_parts = [(thigh_geo, "Shorts"), (calf_geo, "Skin"), (shoe_geo, "Shoe")]
    left_leg_node = add_mesh_node("LeftLeg", leg_parts, translation=[-5.1, 0.0, 0.0])
    right_leg_node = add_mesh_node("RightLeg", leg_parts, translation=[5.1, 0.0, 0.0])

    # 7. StudioPlatform
    platform_geo = make_loft_mesh(
        [(0, -1.6, 0, 92.0, 92.0), (0, 0.0, 0, 92.0, 92.0)],
        radial_segs=48,
        smooth=1,
    )
    platform_node = add_mesh_node("StudioPlatform", [(platform_geo, "Platform")])

    root_children = [
        hips_node,
        abdomen_node,
        torso_node,
        head_node,
        left_arm_node,
        right_arm_node,
        left_leg_node,
        right_leg_node,
        platform_node,
    ]

    gltf = {
        "asset": {"version": "2.0", "generator": "PoshanAI-Spline-Exporter"},
        "scene": 0,
        "scenes": [{"name": "PoshanAIAvatar", "nodes": root_children}],
        "nodes": nodes_def,
        "meshes": meshes_def,
        "materials": [
            {
                "name": name,
                "pbrMetallicRoughness": {
                    "baseColorFactor": hex_to_rgba(color),
                    "roughnessFactor": rough,
                    "metallicFactor": metal,
                },
            }
            for name, color, rough, metal in materials_spec
        ],
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": byte_offset}],
    }

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    json_pad = (4 - (len(json_bytes) % 4)) % 4
    json_chunk = json_bytes + (b" " * json_pad)

    bin_chunk = b"".join(bin_chunks)
    total_len = 12 + 8 + len(json_chunk) + 8 + len(bin_chunk)

    glb = (
        struct.pack("<III", 0x46546C67, 2, total_len)
        + struct.pack("<II", len(json_chunk), 0x4E4F534A)
        + json_chunk
        + struct.pack("<II", len(bin_chunk), 0x004E4942)
        + bin_chunk
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(glb)
    print(f"Wrote {out_path} ({len(glb)} bytes)")


if __name__ == "__main__":
    build_glb()

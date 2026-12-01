"""
1994 河北雨夜 · 3D Voxel Noir Cinema (12s, 3:4, 24fps = 288 frames) — V2 Polished Cinema Lighting
Pure Blender 5.2 Data API (zero bpy.ops mesh calls -> crash-proof in -b mode).
"""

import bpy
import math
import os
import random
import sys
from mathutils import Vector

OUT_DIR = r"D:\code\aimusic\voxel_1994"
BLEND_PATH = os.path.join(OUT_DIR, "scene_1994.blend")
STILLS_DIR = os.path.join(OUT_DIR, "stills")
FRAMES_DIR = os.path.join(OUT_DIR, "frames")
os.makedirs(STILLS_DIR, exist_ok=True)
os.makedirs(FRAMES_DIR, exist_ok=True)

FPS = 24
TOTAL_FRAMES = 288  # 12.0s @ 24fps
RES_X = 720
RES_Y = 960  # 3:4 vertical cinema ratio


# ---------------------------------------------------------------------------
# Blender 5.2 Safe Utilities
# ---------------------------------------------------------------------------

def get_fcurves(action):
    if action is None:
        return []
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    fcs = []
    for layer in getattr(action, "layers", []):
        for strip in getattr(layer, "strips", []):
            for cb in getattr(strip, "channelbags", []):
                fcs.extend(cb.fcurves)
    return fcs


def set_interp(obj, data_path_prefix=None, frame_ranges_const=None, default_interp="LINEAR"):
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    for fc in get_fcurves(ad.action):
        if data_path_prefix and not fc.data_path.startswith(data_path_prefix):
            continue
        for kp in fc.keyframe_points:
            f = round(kp.co.x)
            if frame_ranges_const and f in frame_ranges_const:
                kp.interpolation = "CONSTANT"
            else:
                kp.interpolation = default_interp


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def link_obj(obj, col=None):
    if col is None:
        col = bpy.context.scene.collection
    col.objects.link(obj)
    return obj


def make_collection(name, parent=None):
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def make_empty(name, loc=(0, 0, 0), rot=(0, 0, 0), col=None):
    obj = bpy.data.objects.new(name, None)
    obj.location = loc
    obj.rotation_euler = rot
    return link_obj(obj, col)


def make_mat(name, color, roughness=0.35, metallic=0.0, emission=0.0,
             emission_color=None, coat=0.0, alpha=1.0, specular=0.5):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if emission > 0.0:
        ec = emission_color if emission_color else color
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*ec, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission
    if alpha < 0.999:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "surface_render_method"):
            try:
                mat.surface_render_method = "BLENDED"
            except Exception:
                pass
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_wet_asphalt_mat():
    """Procedural glossy wet 1994 alley stone/asphalt with rich puddle mirror reflections."""
    mat = bpy.data.materials.new("WetAsphalt")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")

    noise_puddle = nt.nodes.new("ShaderNodeTexNoise")
    noise_puddle.inputs["Scale"].default_value = 0.42
    noise_puddle.inputs["Detail"].default_value = 5.0
    noise_puddle.inputs["Roughness"].default_value = 0.52

    ramp_rough = nt.nodes.new("ShaderNodeValToRGB")
    ramp_rough.color_ramp.elements[0].position = 0.34
    ramp_rough.color_ramp.elements[0].color = (0.025, 0.025, 0.025, 1.0)
    ramp_rough.color_ramp.elements[1].position = 0.68
    ramp_rough.color_ramp.elements[1].color = (0.30, 0.30, 0.30, 1.0)

    noise_grain = nt.nodes.new("ShaderNodeTexNoise")
    noise_grain.inputs["Scale"].default_value = 14.0
    noise_grain.inputs["Detail"].default_value = 6.0

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.02

    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.color_ramp.elements[0].position = 0.30
    ramp_col.color_ramp.elements[0].color = (0.022, 0.030, 0.042, 1.0)
    ramp_col.color_ramp.elements[1].position = 0.72
    ramp_col.color_ramp.elements[1].color = (0.055, 0.065, 0.078, 1.0)

    bsdf.inputs["Specular IOR Level"].default_value = 0.80
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.90
        bsdf.inputs["Coat Roughness"].default_value = 0.04

    nt.links.new(tex_coord.outputs["Object"], noise_puddle.inputs["Vector"])
    nt.links.new(tex_coord.outputs["Object"], noise_grain.inputs["Vector"])
    nt.links.new(noise_puddle.outputs["Fac"], ramp_rough.inputs["Fac"])
    nt.links.new(noise_puddle.outputs["Fac"], ramp_col.inputs["Fac"])
    nt.links.new(ramp_col.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp_rough.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(noise_grain.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_box_mesh(name, sx, sy, sz, center=(0, 0, 0), mat=None, col=None, loc=(0, 0, 0)):
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    cx, cy, cz = center
    verts = [
        (cx - hx, cy - hy, cz - hz),
        (cx + hx, cy - hy, cz - hz),
        (cx + hx, cy + hy, cz - hz),
        (cx - hx, cy + hy, cz - hz),
        (cx - hx, cy - hy, cz + hz),
        (cx + hx, cy - hy, cz + hz),
        (cx + hx, cy + hy, cz + hz),
        (cx - hx, cy + hy, cz + hz),
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (2, 3, 7, 6),
        (0, 4, 7, 3),
        (1, 2, 6, 5),
    ]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    obj = bpy.data.objects.new(name, me)
    obj.location = loc
    if mat:
        obj.data.materials.append(mat)
    return link_obj(obj, col)


class VoxelGrid:
    """Pure Data-API 3D tactile voxel builder with crisp micro-seams (matching reference image!)."""
    def __init__(self, voxel_size=0.05, origin=(0, 0, 0), inset=0.95):
        self.vs = voxel_size
        self.origin = origin
        self.inset = inset
        self.voxels = {}

    def set(self, ix, iy, iz, mat_name):
        self.voxels[(int(ix), int(iy), int(iz))] = mat_name

    def fill(self, x0, x1, y0, y1, z0, z1, mat_name):
        for ix in range(int(x0), int(x1) + 1):
            for iy in range(int(y0), int(y1) + 1):
                for iz in range(int(z0), int(z1) + 1):
                    self.voxels[(ix, iy, iz)] = mat_name

    def erase(self, x0, x1, y0, y1, z0, z1):
        for ix in range(int(x0), int(x1) + 1):
            for iy in range(int(y0), int(y1) + 1):
                for iz in range(int(z0), int(z1) + 1):
                    self.voxels.pop((ix, iy, iz), None)

    def build_object(self, name, materials_dict, col=None, loc=(0, 0, 0)):
        occ = self.voxels
        surface = []
        neighbors = ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))
        for coord, mname in occ.items():
            ix, iy, iz = coord
            for dx, dy, dz in neighbors:
                if (ix + dx, iy + dy, iz + dz) not in occ:
                    surface.append((ix, iy, iz, mname))
                    break

        mat_names = sorted(set(m for _, _, _, m in surface))
        mat_idx_map = {m: i for i, m in enumerate(mat_names)}
        verts, faces, face_mats = [], [], []
        vs = self.vs
        ox, oy, oz = self.origin
        h = vs * 0.5 * self.inset

        for ix, iy, iz, mname in surface:
            cx = ox + ix * vs
            cy = oy + iy * vs
            cz = oz + iz * vs
            base = len(verts)
            verts.extend([
                (cx - h, cy - h, cz - h), (cx + h, cy - h, cz - h),
                (cx + h, cy + h, cz - h), (cx - h, cy + h, cz - h),
                (cx - h, cy - h, cz + h), (cx + h, cy - h, cz + h),
                (cx + h, cy + h, cz + h), (cx - h, cy + h, cz + h),
            ])
            mi = mat_idx_map[mname]
            faces.extend([
                (base+0, base+3, base+2, base+1), (base+4, base+5, base+6, base+7),
                (base+0, base+1, base+5, base+4), (base+2, base+3, base+7, base+6),
                (base+0, base+4, base+7, base+3), (base+1, base+2, base+6, base+5),
            ])
            face_mats.extend([mi] * 6)

        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        for mname in mat_names:
            me.materials.append(materials_dict[mname])
        for poly, mi in zip(me.polygons, face_mats):
            poly.material_index = mi
        me.update()

        obj = bpy.data.objects.new(name, me)
        obj.location = loc
        return link_obj(obj, col)


# ---------------------------------------------------------------------------
# Palette (Satin Tactile Voxel Finish + 1994 Hebei Film Noir)
# ---------------------------------------------------------------------------

def build_materials():
    M = {}
    M["skin_boss"]     = make_mat("SkinBoss",     (0.92, 0.74, 0.64), roughness=0.32, coat=0.15)
    M["skin_blush"]    = make_mat("SkinBlush",    (0.88, 0.54, 0.48), roughness=0.34)
    M["skin_driver"]   = make_mat("SkinDriver",   (0.78, 0.58, 0.46), roughness=0.38)
    M["hair_black"]    = make_mat("HairBlack",    (0.05, 0.05, 0.065), roughness=0.28, coat=0.35)
    M["hair_hi"]       = make_mat("HairHi",       (0.12, 0.12, 0.16), roughness=0.24, coat=0.4)
    M["eye_black"]     = make_mat("EyeBlack",     (0.01, 0.01, 0.015), roughness=0.08, coat=0.9)
    M["eye_white"]     = make_mat("EyeWhite",     (0.98, 0.98, 1.0), roughness=0.10, emission=0.85)
    M["lips_red"]      = make_mat("LipsRed",      (0.68, 0.11, 0.14), roughness=0.20, coat=0.6)
    M["coat_burgundy"] = make_mat("CoatBurgundy", (0.48, 0.075, 0.10), roughness=0.42, coat=0.15)
    M["coat_dark"]     = make_mat("CoatDark",     (0.28, 0.04, 0.055), roughness=0.46)
    M["shirt_silk"]    = make_mat("ShirtSilk",    (0.92, 0.86, 0.78), roughness=0.24, coat=0.25)
    M["gold_earring"]  = make_mat("GoldEarring",  (0.96, 0.74, 0.24), roughness=0.16, metallic=0.95, emission=0.35)
    M["sunglass_lens"] = make_mat("SunglassLens", (0.02, 0.025, 0.035), roughness=0.04, metallic=0.25, coat=1.0)
    M["sunglass_rim"]  = make_mat("SunglassRim",  (0.14, 0.14, 0.16), roughness=0.20, metallic=0.55)

    # Driver & Pedestrian (readable wet teal raincoat!)
    M["driver_jacket"] = make_mat("DriverJacket", (0.10, 0.15, 0.24), roughness=0.48)
    M["driver_collar"] = make_mat("DriverCollar", (0.20, 0.25, 0.34), roughness=0.42)
    M["raincoat_teal"] = make_mat("RaincoatTeal", (0.12, 0.36, 0.40), roughness=0.18, coat=0.95)
    M["raincoat_hi"]   = make_mat("RaincoatHi",   (0.18, 0.48, 0.52), roughness=0.16, coat=0.95)
    M["pants_dark"]    = make_mat("PantsDark",    (0.08, 0.10, 0.14), roughness=0.55)
    M["umbrella_blk"]  = make_mat("UmbrellaBlk",  (0.06, 0.075, 0.095), roughness=0.20, coat=0.85)
    M["umbrella_wood"] = make_mat("UmbrellaWood", (0.44, 0.24, 0.10), roughness=0.38)

    # 1994 Toyota Crown S133 Black Executive Sedan
    M["car_black"]     = make_mat("CarBlack",     (0.028, 0.032, 0.042), roughness=0.10, metallic=0.32, coat=1.0)
    M["car_trim"]      = make_mat("CarTrim",      (0.78, 0.82, 0.86), roughness=0.14, metallic=0.94)
    M["car_rubber"]    = make_mat("CarRubber",    (0.04, 0.04, 0.048), roughness=0.68)
    M["car_interior"]  = make_mat("CarInterior",  (0.12, 0.10, 0.095), roughness=0.72)
    M["seat_lace"]     = make_mat("SeatLace",     (0.84, 0.82, 0.78), roughness=0.60)
    M["car_glass"]     = make_mat("CarGlass",     (0.22, 0.32, 0.40), roughness=0.05, coat=1.0, alpha=0.14)
    M["headlight_on"]  = make_mat("HeadlightOn",  (1.0, 0.88, 0.56), roughness=0.10, emission=26.0, emission_color=(1.0, 0.84, 0.46))
    M["taillight_on"]  = make_mat("TaillightOn",  (0.95, 0.10, 0.07), roughness=0.14, emission=8.0, emission_color=(1.0, 0.14, 0.08))
    M["dash_green"]    = make_mat("DashGreen",    (0.16, 0.98, 0.54), roughness=0.18, emission=11.0, emission_color=(0.18, 1.0, 0.58))
    M["plate_blue"]    = make_mat("PlateBlue",    (0.05, 0.26, 0.72), roughness=0.22, coat=0.55, emission=0.25)
    M["plate_white"]   = make_mat("PlateWhite",   (0.96, 0.97, 1.0), roughness=0.20, emission=0.65)

    # 1994 Hebei Alley
    M["brick_grey"]    = make_mat("BrickGrey",    (0.16, 0.18, 0.21), roughness=0.62, coat=0.40)
    M["brick_red"]     = make_mat("BrickRed",     (0.28, 0.13, 0.11), roughness=0.60, coat=0.40)
    M["tile_cream"]    = make_mat("TileCream",    (0.36, 0.34, 0.30), roughness=0.35, coat=0.55)
    M["roof_slate"]    = make_mat("RoofSlate",    (0.08, 0.10, 0.12), roughness=0.52, coat=0.45)
    M["wood_door"]     = make_mat("WoodDoor",     (0.18, 0.10, 0.07), roughness=0.58, coat=0.25)
    M["metal_pole"]    = make_mat("MetalPole",    (0.16, 0.17, 0.20), roughness=0.42, metallic=0.62)
    M["lamp_amber"]    = make_mat("LampAmber",    (1.0, 0.70, 0.26), roughness=0.10, emission=28.0, emission_color=(1.0, 0.66, 0.22))
    M["sign_red"]      = make_mat("SignRed",      (0.85, 0.16, 0.10), roughness=0.30, emission=3.0, emission_color=(1.0, 0.24, 0.12))
    M["sign_yellow"]   = make_mat("SignYellow",   (0.98, 0.82, 0.32), roughness=0.26, emission=3.5, emission_color=(1.0, 0.84, 0.34))
    M["sign_bg"]       = make_mat("SignBg",       (0.06, 0.09, 0.12), roughness=0.38, coat=0.45)
    M["bike_metal"]    = make_mat("BikeMetal",    (0.07, 0.08, 0.10), roughness=0.24, metallic=0.85)

    # Subtle misty rain & splash (NO glowing spaghetti sticks!)
    M["rain_drop"]     = make_mat("RainDrop",     (0.68, 0.82, 0.96), roughness=0.10, emission=0.45, emission_color=(0.72, 0.86, 1.0), alpha=0.24)
    M["splash_water"]  = make_mat("SplashWater",  (0.76, 0.90, 1.0), roughness=0.06, emission=1.2, emission_color=(0.82, 0.94, 1.0), alpha=0.58)
    M["wet_asphalt"]   = make_wet_asphalt_mat()
    return M


# ---------------------------------------------------------------------------
# Hero Voxel Characters & 1994 Toyota Crown S133
# ---------------------------------------------------------------------------

def build_boss_voxel(M, parent_car, col):
    """
    1994 Hebei Female Boss seated in rear-right window seat (-0.64, -0.34, 0.44),
    angled gracefully toward right-front (-32 deg) so interior & exterior shots both show
    her sculpted voxel face, expressive eyes, burgundy padded-shoulder coat, and sunglasses removal!
    """
    boss_root = make_empty("Boss_Root", loc=(-0.64, -0.30, 0.44), rot=(0, 0, -math.radians(34)), col=col)
    boss_root.parent = parent_car

    vg = VoxelGrid(voxel_size=0.032, origin=(0, 0, 0), inset=0.95)
    vg.fill(-3, 3, -7, 7, 0, 9, "coat_burgundy")
    vg.fill(-3, 3, -8, -6, 7, 10, "coat_burgundy")  # 90s power shoulder pads
    vg.fill(-3, 3, 6, 8, 7, 10, "coat_burgundy")
    vg.fill(3, 3, -4, -2, 2, 9, "coat_dark")
    vg.fill(3, 3, 2, 4, 2, 9, "coat_dark")
    vg.fill(2, 3, -2, 2, 3, 10, "shirt_silk")
    vg.fill(-1, 1, -1, 1, 10, 12, "skin_boss")
    vg.build_object("Boss_Torso", M, col=col).parent = boss_root

    head_piv = make_empty("Boss_HeadPivot", loc=(0.0, 0.0, 0.39), col=col)
    head_piv.parent = boss_root

    hg = VoxelGrid(voxel_size=0.028, origin=(0, 0, 0), inset=0.95)
    hg.fill(-4, 4, -5, 5, 0, 9, "skin_boss")
    hg.set(4, -4, 3, "skin_blush")
    hg.set(4, 4, 3, "skin_blush")
    # Expressive pixel eyes (reference cat style: 2x2 black + bright white specular pixel!)
    for ey in (-3, 2):
        hg.fill(4, 4, ey, ey + 1, 4, 5, "eye_black")
        hg.set(4, ey, 5, "eye_white")
    hg.fill(4, 4, -4, -2, 7, 7, "hair_black")
    hg.fill(4, 4, 2, 4, 7, 7, "hair_black")
    hg.fill(4, 4, -1, 1, 1, 1, "lips_red")
    # Voluminous 1994 HK wavy long black hair
    hg.fill(-6, 4, -6, 6, 9, 12, "hair_black")
    hg.fill(-5, 3, -5, 5, 12, 13, "hair_hi")
    hg.fill(-6, 5, -6, 6, 8, 9, "hair_black")
    hg.erase(4, 5, -3, 3, 8, 8)
    hg.fill(-6, 2, -6, -5, -7, 10, "hair_black")
    hg.fill(-6, 2, 5, 6, -7, 10, "hair_black")
    hg.fill(-6, -4, -6, 6, -8, 10, "hair_black")
    for wy in (-6, -5, 5, 6):
        hg.set(3, wy, 2, "hair_hi")
        hg.set(3, wy, -2, "hair_black")
    hg.fill(0, 1, -6, -6, 2, 3, "gold_earring")
    hg.fill(0, 1, 6, 6, 2, 3, "gold_earring")
    hg.build_object("Boss_Head", M, col=col).parent = head_piv

    # Oversized 1994 Black Sunglasses (removed during Shot 1, kept off in Shot 3!)
    sg = VoxelGrid(voxel_size=0.028, origin=(0, 0, 0), inset=0.96)
    sg.fill(5, 5, -5, -1, 3, 6, "sunglass_lens")
    sg.fill(5, 5, 1, 5, 3, 6, "sunglass_lens")
    sg.set(5, 0, 5, "sunglass_rim")
    sg.fill(5, 5, -5, 5, 6, 6, "sunglass_rim")
    sg.fill(0, 5, -6, -6, 5, 5, "sunglass_rim")
    sg.fill(0, 5, 6, 6, 5, 5, "sunglass_rim")
    sunglasses = sg.build_object("Boss_Sunglasses", M, col=col)
    sunglasses.parent = head_piv

    # Movable Right Arm lifting to take off sunglasses
    arm_piv = make_empty("Boss_RightArmPivot", loc=(0.04, -0.22, 0.28), col=col)
    arm_piv.parent = boss_root
    ag = VoxelGrid(voxel_size=0.028, origin=(0, 0, 0), inset=0.95)
    ag.fill(-1, 6, -1, 1, -1, 1, "coat_burgundy")
    ag.fill(7, 9, -1, 1, -1, 1, "skin_boss")
    ag.build_object("Boss_RightArm", M, col=col).parent = arm_piv

    return boss_root, head_piv, sunglasses, arm_piv


def build_driver_voxel(M, parent_car, col):
    drv_root = make_empty("Driver_Root", loc=(0.30, 0.34, 0.44), col=col)
    drv_root.parent = parent_car

    tg = VoxelGrid(voxel_size=0.032, origin=(0, 0, 0), inset=0.95)
    tg.fill(-3, 3, -6, 6, 0, 9, "driver_jacket")
    tg.fill(-2, 3, -3, 3, 9, 10, "driver_collar")
    tg.fill(-1, 1, -1, 1, 10, 12, "skin_driver")
    tg.fill(3, 9, -5, -4, 5, 7, "driver_jacket")
    tg.fill(3, 9, 4, 5, 5, 7, "driver_jacket")
    tg.fill(9, 10, -5, -4, 5, 7, "skin_driver")
    tg.fill(9, 10, 4, 5, 5, 7, "skin_driver")
    tg.build_object("Driver_Torso", M, col=col).parent = drv_root

    hg = VoxelGrid(voxel_size=0.028, origin=(0, 0, 0), inset=0.95)
    hg.fill(-4, 4, -5, 5, 0, 9, "skin_driver")
    # Sculpted voxel nose & brow ridge + ears so 3/4 profile reads with dramatic noir contour!
    hg.fill(5, 5, -1, 0, 3, 5, "skin_driver")   # voxel nose bridge
    hg.fill(-1, 0, -6, -6, 3, 5, "skin_driver") # right ear
    hg.fill(-1, 0, 6, 6, 3, 5, "skin_driver")   # left ear
    for ey in (-3, 2):
        hg.fill(4, 4, ey, ey + 1, 5, 6, "eye_black")
        hg.set(4, ey, 6, "eye_white")
    hg.fill(4, 4, -4, -1, 7, 7, "hair_black")
    hg.fill(4, 4, 1, 4, 7, 7, "hair_black")
    hg.fill(4, 4, -1, 1, 1, 1, "hair_black")   # stern thin mouth line
    hg.fill(-5, 4, -5, 5, 9, 11, "hair_black")
    hg.fill(-5, -3, -5, 5, 4, 9, "hair_black")
    hg.fill(-4, 0, -5, -5, 5, 9, "hair_black")
    hg.fill(-4, 0, 5, 5, 5, 9, "hair_black")
    head_obj = hg.build_object("Driver_Head", M, col=col, loc=(0.0, 0.0, 0.38))
    head_obj.parent = drv_root

    wg = VoxelGrid(voxel_size=0.026, origin=(0, 0, 0), inset=0.95)
    for ang in range(0, 360, 20):
        rad = math.radians(ang)
        wg.set(0, round(math.cos(rad) * 5), round(math.sin(rad) * 5), "car_rubber")
    wg.fill(0, 0, -4, 4, 0, 0, "car_rubber")
    wheel = wg.build_object("Steering_Wheel", M, col=col, loc=(0.35, 0.0, 0.24))
    wheel.rotation_euler = (0, math.radians(-22), 0)
    wheel.parent = drv_root
    return drv_root, wheel


def build_crown_s133_voxel(M, col):
    """
    1994 Black Toyota Crown S133 with open-view cinema cabin & tailored noir interior lighting!
    """
    car_root = make_empty("Car_Crown133", loc=(0, 0, 0), col=col)
    vs = 0.08
    cg = VoxelGrid(voxel_size=vs, origin=(0, 0, 0), inset=0.96)

    # Hood & Front
    cg.fill(11, 28, -10, 10, 3, 9, "car_black")
    cg.fill(12, 27, -8, 8, 10, 10, "car_black")
    cg.fill(29, 29, -5, 5, 5, 8, "car_trim")
    cg.fill(29, 29, -9, -6, 6, 8, "headlight_on")
    cg.fill(29, 29, 6, 9, 6, 8, "headlight_on")
    cg.fill(29, 30, -10, 10, 3, 4, "car_black")
    cg.fill(30, 30, -3, 3, 3, 4, "plate_blue")
    for px in (-2, 0, 2):
        cg.set(30, px, 4, "plate_white")

    # Trunk & Rear
    cg.fill(-28, -13, -10, 10, 3, 10, "car_black")
    cg.fill(-29, -29, -9, -5, 6, 8, "taillight_on")
    cg.fill(-29, -29, 5, 9, 6, 8, "taillight_on")
    cg.fill(-29, -29, -4, 4, 6, 7, "car_trim")
    cg.fill(-29, -30, -10, 10, 3, 4, "car_black")

    # Cabin floor & lower doors
    cg.fill(-12, 10, -10, 10, 3, 4, "car_interior")
    cg.fill(-12, 10, -10, -10, 4, 9, "car_black")
    cg.fill(-12, 10, 10, 10, 4, 9, "car_black")
    cg.fill(-27, 27, -11, -11, 6, 6, "car_trim")
    cg.fill(-27, 27, 11, 11, 6, 6, "car_trim")

    # Slimmer A, B, C pillars (keep B-pillar clean at x=-1 so interior shots never get blocked!)
    for py in (-10, 10):
        cg.fill(10, 11, py, py, 10, 11, "car_black")
        cg.fill(9, 10, py, py, 12, 13, "car_black")
        cg.fill(8, 9, py, py, 14, 16, "car_black")
        cg.fill(-1, -1, py, py, 10, 16, "car_black")
        cg.fill(-14, -12, py, py, 10, 16, "car_black")
    cg.fill(-13, 8, -10, 10, 16, 17, "car_black")

    # Interior seats + 90s white lace headrest cover (front-passenger low so Shot 1 & 3 are 100% unobstructed!)
    cg.fill(-11, -8, -8, 8, 5, 11, "car_interior")
    cg.fill(-8, -8, -7, 7, 10, 11, "seat_lace")
    cg.fill(0, 2, 1, 8, 5, 11, "car_interior")
    cg.fill(0, 2, -8, -1, 5, 6, "car_interior")
    cg.fill(8, 10, -9, 9, 5, 9, "car_interior")
    cg.fill(8, 8, 2, 7, 8, 9, "dash_green")

    for wx in (-19, 19):
        cg.erase(wx - 4, wx + 4, -11, -8, 3, 6)
        cg.erase(wx - 4, wx + 4, 8, 11, 3, 6)

    body_obj = cg.build_object("Crown133_Body", M, col=col)
    body_obj.parent = car_root

    # Subtle glass sheet on rear window only (with specular rain catch!)
    win_r = create_box_mesh("Car_Window_Right", 0.90, 0.015, 0.44,
                            mat=M["car_glass"], col=col, loc=(-0.62, -0.84, 1.02))
    win_r.parent = car_root

    # 4 Spinning Voxel Wheels
    wheels = []
    for wi, (wx, wy, wz) in enumerate([(1.52, -0.84, 0.34), (1.52, 0.84, 0.34), (-1.52, -0.84, 0.34), (-1.52, 0.84, 0.34)]):
        wp = make_empty(f"Wheel_Pivot_{wi}", loc=(wx, wy, wz), col=col)
        wp.parent = car_root
        wg = VoxelGrid(voxel_size=0.065, origin=(0, 0, 0), inset=0.95)
        for ix in range(-4, 5):
            for iz in range(-4, 5):
                d2 = ix*ix + iz*iz
                if 6 <= d2 <= 20:
                    wg.fill(ix, ix, -1, 1, iz, iz, "car_rubber")
                elif d2 < 6:
                    wg.fill(ix, ix, -1, 1, iz, iz, "car_trim")
        wg.build_object(f"Wheel_Mesh_{wi}", M, col=col).parent = wp
        wheels.append(wp)

    # Oscillating Windshield Wipers
    wipers = []
    for idx, wy in enumerate((-0.36, 0.32)):
        piv = make_empty(f"Wiper_Pivot_{idx}", loc=(0.94, wy, 0.86), rot=(0, math.radians(-38), 0), col=col)
        piv.parent = car_root
        blade = create_box_mesh(f"Wiper_Blade_{idx}", 0.025, 0.46, 0.025, center=(0, 0.22, 0),
                                mat=M["car_rubber"], col=col)
        blade.parent = piv
        wipers.append(piv)

    # Real High-Power Volumetric Headlight SpotLights (silky EEVEE volumetrics, zero dither cone!)
    for side, ly in (("L", 0.58), ("R", -0.58)):
        ld = bpy.data.lights.new(f"Headlight_Spot_{side}", type="SPOT")
        ld.energy = 14000.0
        ld.color = (1.0, 0.84, 0.48)
        ld.spot_size = math.radians(56)
        ld.spot_blend = 0.58
        ld.shadow_soft_size = 0.14
        lo = bpy.data.objects.new(f"Headlight_Spot_{side}", ld)
        lo.location = (2.46, ly, 0.62)
        lo.rotation_euler = (0, math.radians(93), 0)
        link_obj(lo, col)
        lo.parent = car_root

    # --- CINEMA NOIR INTERIOR LIGHTING RIG (Zero specular white-ball artifacts, shadow-pool safe!) ---
    def tune_helper_light(ld, spec=0.05, shadow=False):
        if hasattr(ld, "specular_factor"):
            ld.specular_factor = spec
        if hasattr(ld, "use_shadow"):
            ld.use_shadow = shadow

    # 1. Warm Amber Sodium Key Light sweeping gently on Boss's face
    bkey_d = bpy.data.lights.new("Boss_AmberKey", type="AREA")
    bkey_d.energy = 42.0
    bkey_d.color = (1.0, 0.68, 0.28)
    bkey_d.size = 0.40
    tune_helper_light(bkey_d, spec=0.06, shadow=False)
    bkey_o = bpy.data.objects.new("Boss_AmberKey", bkey_d)
    bkey_o.location = (-0.10, -0.95, 1.08)
    bkey_o.rotation_euler = (math.radians(-82), 0, math.radians(38))
    link_obj(bkey_o, col)
    bkey_o.parent = car_root

    # 2. Cool Teal-Blue Rim Fill on Boss's shadow cheek & glossy hair
    brim_d = bpy.data.lights.new("Boss_CoolRim", type="POINT")
    brim_d.energy = 16.0
    brim_d.color = (0.34, 0.68, 1.0)
    brim_d.shadow_soft_size = 0.05
    tune_helper_light(brim_d, spec=0.0, shadow=False)
    brim_o = bpy.data.objects.new("Boss_CoolRim", brim_d)
    brim_o.location = (-0.52, 0.38, 1.15)
    link_obj(brim_o, col)
    brim_o.parent = car_root

    # 3. Cold Emerald Dashboard Up-Light on Driver's Profile (classic 90s crime noir!)
    dl = bpy.data.lights.new("Dash_GreenLight", type="POINT")
    dl.energy = 38.0
    dl.color = (0.20, 1.0, 0.58)
    dl.shadow_soft_size = 0.06
    tune_helper_light(dl, spec=0.04, shadow=False)
    dlo = bpy.data.objects.new("Dash_GreenLight", dl)
    dlo.location = (0.76, 0.30, 0.84)
    link_obj(dlo, col)
    dlo.parent = car_root

    # 4. Warm Passing Streetlight Rim on Driver's right temple
    dkey_d = bpy.data.lights.new("Driver_AmberRim", type="POINT")
    dkey_d.energy = 34.0
    dkey_d.color = (1.0, 0.68, 0.26)
    dkey_d.shadow_soft_size = 0.06
    tune_helper_light(dkey_d, spec=0.04, shadow=False)
    dkey_o = bpy.data.objects.new("Driver_AmberRim", dkey_d)
    dkey_o.location = (0.68, -0.38, 1.10)
    link_obj(dkey_o, col)
    dkey_o.parent = car_root

    return car_root, wheels, wipers, bkey_d, dkey_d


def build_pedestrian_voxel(M, col):
    ped_root = make_empty("Pedestrian_Root", loc=(0, 0, 0), col=col)
    vs = 0.042
    pg = VoxelGrid(voxel_size=vs, origin=(0, 0, 0), inset=0.95)
    pg.fill(-2, 2, -4, -1, 0, 16, "pants_dark")
    pg.fill(-2, 2, 1, 4, 0, 16, "pants_dark")
    pg.fill(-4, 4, -5, 5, 13, 30, "raincoat_teal")
    pg.fill(-3, 4, -6, 6, 20, 31, "raincoat_hi")
    pg.fill(-3, 3, -3, 3, 32, 39, "skin_driver")
    pg.fill(-4, 2, -4, 4, 32, 41, "raincoat_teal")
    pg.set(3, -2, 36, "eye_black")
    pg.set(3, 2, 36, "eye_black")
    pg.set(3, -2, 37, "eye_white")
    pg.set(3, 2, 37, "eye_white")
    pg.fill(3, 7, -5, -4, 24, 26, "raincoat_teal")
    pg.fill(2, 5, 4, 5, 22, 25, "raincoat_teal")
    pg.build_object("Pedestrian_Body", M, col=col).parent = ped_root

    # Subtle diffuse-only rim light on pedestrian (NO white circle reflection on wet road!)
    pl = bpy.data.lights.new("Ped_RimLight", type="POINT")
    pl.energy = 32.0
    pl.color = (0.72, 0.90, 1.0)
    pl.shadow_soft_size = 0.05
    if hasattr(pl, "specular_factor"):
        pl.specular_factor = 0.0
    if hasattr(pl, "use_shadow"):
        pl.use_shadow = False
    plo = bpy.data.objects.new("Ped_RimLight", pl)
    plo.location = (0.0, -1.1, 1.1)
    link_obj(plo, col)
    plo.parent = ped_root

    umb_root = make_empty("Pedestrian_Umbrella", loc=(0, 0, 0), col=col)
    ug = VoxelGrid(voxel_size=0.048, origin=(0, 0, 0), inset=0.95)
    ug.fill(0, 0, 0, 0, 0, 16, "umbrella_wood")
    for ix in range(-9, 10):
        for iy in range(-9, 10):
            r2 = ix*ix + iy*iy
            if r2 <= 82:
                ug.set(ix, iy, 18 - int(r2 / 24), "umbrella_blk")
    ug.build_object("Umbrella_Mesh", M, col=col).parent = umb_root
    return ped_root, umb_root


# ---------------------------------------------------------------------------
# 1994 Hebei Alley (Wide Enough for All Side-Tracking Cameras! Walls at y=±4.1m!)
# ---------------------------------------------------------------------------

def build_1994_hebei_alley(M, col):
    create_box_mesh("Alley_Road", 100.0, 14.0, 0.20, mat=M["wet_asphalt"], col=col, loc=(30.0, 0.0, -0.10))
    rng = random.Random(1994)

    WALL_FACE_Y = 4.10  # Plenty of room for side-tracking cameras at y=-3.2 without EVER clipping walls!

    for side_idx, sy in enumerate((-1, 1)):
        x = -12.0
        while x < 70.0:
            # Blind alley corner mouth on right curb (-Y) around x = 40.5 .. 43.4
            if sy == -1 and 39.2 <= x <= 43.2:
                x = 43.6
                continue
            bw = rng.choice([4.4, 5.2, 6.0])
            if sy == -1 and x < 39.5 and x + bw > 39.5:
                bw = 39.5 - x
                if bw < 1.8:
                    x = 43.6
                    continue
            bh = rng.choice([3.8, 4.6, 5.8, 6.6])
            bd = 3.2
            wall_mat = rng.choice([M["brick_grey"], M["brick_red"], M["tile_cream"]])
            wy = sy * (WALL_FACE_Y + bd * 0.5)
            create_box_mesh(f"House_{side_idx}_{int(x*10)}", bw - 0.08, bd, bh,
                            mat=wall_mat, col=col, loc=(x + bw * 0.5, wy, bh * 0.5))
            create_box_mesh(f"Roof_{side_idx}_{int(x*10)}", bw + 0.16, bd + 0.55, 0.36,
                            mat=M["roof_slate"], col=col, loc=(x + bw * 0.5, wy - sy * 0.15, bh + 0.18))
            create_box_mesh(f"Door_{side_idx}_{int(x*10)}", 1.05, 0.12, 2.05,
                            mat=M["wood_door"], col=col, loc=(x + bw * 0.5, sy * (WALL_FACE_Y - 0.02), 1.02))

            if rng.random() < 0.58:
                sign_y = sy * (WALL_FACE_Y - 0.10)
                create_box_mesh(f"SignBoard_{side_idx}_{int(x*10)}", 2.1, 0.14, 0.58,
                                mat=M["sign_bg"], col=col, loc=(x + bw * 0.5, sign_y, 2.85))
                smat = rng.choice([M["sign_red"], M["sign_yellow"]])
                for ci in range(4):
                    create_box_mesh(f"SignChar_{side_idx}_{int(x*10)}_{ci}", 0.28, 0.18, 0.28,
                                    mat=smat, col=col, loc=(x + bw * 0.5 - 0.66 + ci * 0.44, sign_y - sy * 0.02, 2.85))

            if rng.random() < 0.40:
                bx = x + bw * 0.28
                by = sy * (WALL_FACE_Y - 0.34)
                create_box_mesh(f"Bike_F_{side_idx}_{int(x*10)}", 1.45, 0.10, 0.08, mat=M["bike_metal"], col=col, loc=(bx, by, 0.68))
                create_box_mesh(f"Bike_W1_{side_idx}_{int(x*10)}", 0.54, 0.08, 0.54, mat=M["bike_metal"], col=col, loc=(bx - 0.52, by, 0.30))
                create_box_mesh(f"Bike_W2_{side_idx}_{int(x*10)}", 0.54, 0.08, 0.54, mat=M["bike_metal"], col=col, loc=(bx + 0.52, by, 0.30))
            x += bw

    # Curved-arm 1994 High-Pressure Sodium Streetlights every 8m
    for idx, lx in enumerate(range(-6, 68, 8)):
        sy = -1 if idx % 2 == 0 else 1
        py = sy * (WALL_FACE_Y - 0.25)
        create_box_mesh(f"Pole_{idx}", 0.18, 0.18, 5.5, mat=M["metal_pole"], col=col, loc=(lx, py, 2.75))
        create_box_mesh(f"Arm_{idx}", 0.10, 1.55, 0.10, mat=M["metal_pole"], col=col, loc=(lx, py - sy * 0.72, 5.45))
        bulb_y = py - sy * 1.42
        create_box_mesh(f"Hood_{idx}", 0.42, 0.34, 0.14, mat=M["metal_pole"], col=col, loc=(lx, bulb_y, 5.36))
        create_box_mesh(f"Bulb_{idx}", 0.30, 0.22, 0.10, mat=M["lamp_amber"], col=col, loc=(lx, bulb_y, 5.28))

        ld = bpy.data.lights.new(f"SodiumLight_{idx}", type="SPOT")
        ld.energy = 3800.0
        ld.color = (1.0, 0.65, 0.22)
        ld.spot_size = math.radians(114)
        ld.spot_blend = 0.72
        ld.shadow_soft_size = 0.35
        # Keep shadows on every 2nd streetlight so EEVEE shadow buffer stays under 100% & fast!
        if hasattr(ld, "use_shadow"):
            ld.use_shadow = (idx % 2 == 0)
        lo = bpy.data.objects.new(f"SodiumLight_{idx}", ld)
        lo.location = (lx, bulb_y, 5.18)
        link_obj(lo, col)

    # Overhead crisscrossed utility wires
    for wi, wx in enumerate(range(-4, 66, 7)):
        create_box_mesh(f"Wire_{wi}", 0.025, 8.4, 0.025, mat=M["car_rubber"], col=col, loc=(wx, 0.0, 4.85))
        create_box_mesh(f"Wire2_{wi}", 0.022, 8.6, 0.022, mat=M["car_rubber"], col=col, loc=(wx + 1.8, 0.0, 4.65))


def build_rain_and_splash_system(M, col):
    """Delicate, razor-thin cinema rain streaks + timed splash burst that clears cleanly!"""
    rain_layers = []
    rng = random.Random(9407)
    for li in range(3):
        verts, faces = [], []
        for _ in range(360):
            rx = rng.uniform(-6.0, 62.0)
            ry = rng.uniform(-3.6, 3.6)
            rz = rng.uniform(0.0, 7.2)
            w = 0.0042  # razor-thin silver rain!
            h = rng.uniform(0.24, 0.48)
            slant = -0.07
            b = len(verts)
            verts.extend([
                (rx - w, ry - w, rz), (rx + w, ry + w, rz),
                (rx + w + slant, ry + w, rz + h), (rx - w + slant, ry - w, rz + h),
            ])
            faces.append((b, b+1, b+2, b+3))
        me = bpy.data.meshes.new(f"RainCurtain_{li}")
        me.from_pydata(verts, [], faces)
        me.materials.append(M["rain_drop"])
        me.update()
        obj = bpy.data.objects.new(f"RainCurtain_{li}", me)
        if hasattr(obj, "visible_shadow"):
            obj.visible_shadow = False
        link_obj(obj, col)
        rain_layers.append(obj)

    splash_root = make_empty("Landing_Splash_Root", loc=(49.3, 0.1, 0.04), col=col)
    splash_drops = []
    for si in range(32):
        ang = rng.uniform(0, 2 * math.pi)
        spd = rng.uniform(1.0, 3.0)
        vz = rng.uniform(1.5, 3.4)
        sz = rng.uniform(0.038, 0.075)
        d = create_box_mesh(f"SplashDrop_{si}", sz, sz, sz, mat=M["splash_water"], col=col, loc=(0, 0, -2.0))
        d.parent = splash_root
        splash_drops.append((d, math.cos(ang) * spd, math.sin(ang) * spd, vz))

    return rain_layers, splash_root, splash_drops


# ---------------------------------------------------------------------------
# Animation & 6-Shot Cinema Camera Choreography (12.0s @ 24fps)
# ---------------------------------------------------------------------------

def animate_all(car_root, wheels, wipers, boss_key_d, driver_key_d,
                boss_head, sunglasses, boss_arm, driver_wheel,
                ped_root, umb_root, rain_layers, splash_drops, col):
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    scene.render.fps = FPS

    car_keys = [
        (1,   0.0),
        (48,  8.6),
        (96,  17.2),
        (132, 23.8),
        (180, 32.8),
        (214, 39.6),  # IMPACT! bumper hits x=42.0
        (232, 42.1),
        (246, 42.8),  # dead stop
        (288, 42.8),
    ]
    for f, cx in car_keys:
        car_root.location = (cx, 0.0, 0.0)
        car_root.rotation_euler = (0.0, 0.0, 0.0)
        car_root.keyframe_insert("location", frame=f)
        car_root.keyframe_insert("rotation_euler", frame=f)
    car_root.rotation_euler = (0.0, math.radians(3.2), 0.0)
    car_root.keyframe_insert("rotation_euler", frame=226)
    car_root.rotation_euler = (0.0, 0.0, 0.0)
    car_root.keyframe_insert("rotation_euler", frame=248)
    set_interp(car_root, default_interp="LINEAR")

    # Pulsing amber key light simulating passing streetlights sweeping across Boss & Driver faces!
    for f in range(1, 145, 6):
        pulse = 0.55 + 0.45 * math.sin(f * 0.24)
        boss_key_d.energy = 32.0 + 48.0 * pulse
        boss_key_d.keyframe_insert("energy", frame=f)
        driver_key_d.energy = 24.0 + 36.0 * (1.0 - pulse)
        driver_key_d.keyframe_insert("energy", frame=f)

    for wp in wheels:
        for f, cx in car_keys:
            wp.rotation_euler = (0.0, cx / 0.34, 0.0)
            wp.keyframe_insert("rotation_euler", frame=f)
        set_interp(wp, default_interp="LINEAR")

    for piv in wipers:
        for f in range(1, TOTAL_FRAMES + 1, 10):
            ang = math.radians(52) if ((f // 10) % 2 == 0) else math.radians(-12)
            piv.rotation_euler = (ang, math.radians(-38), 0.0)
            piv.keyframe_insert("rotation_euler", frame=f)
        set_interp(piv, default_interp="BEZIER")

    # Boss arm & sunglasses removal (arm stays cleanly on temple edge so face is never blocked!)
    for f, l, r in [
        (1,   (0.02, -0.26, 0.20), (0, math.radians(52), math.radians(10))),
        (14,  (0.05, -0.24, 0.36), (0, math.radians(-8), math.radians(14))),
        (24,  (0.08, -0.24, 0.38), (0, math.radians(-10), math.radians(16))),
        (42,  (0.02, -0.26, 0.18), (0, math.radians(50), math.radians(10))),
        (288, (0.02, -0.26, 0.18), (0, math.radians(50), math.radians(10))),
    ]:
        boss_arm.location = l
        boss_arm.rotation_euler = r
        boss_arm.keyframe_insert("location", frame=f)
        boss_arm.keyframe_insert("rotation_euler", frame=f)

    for f, l, r in [
        (1,   (0.0, 0.0, 0.0),      (0, 0, 0)),
        (16,  (0.0, 0.0, 0.0),      (0, 0, 0)),
        (26,  (0.10, -0.04, -0.04), (0, math.radians(12), math.radians(-10))),
        (40,  (0.12, -0.16, -0.32), (math.radians(15), math.radians(40), math.radians(-28))),
        (288, (0.12, -0.16, -0.32), (math.radians(15), math.radians(40), math.radians(-28))),
    ]:
        sunglasses.location = l
        sunglasses.rotation_euler = r
        sunglasses.keyframe_insert("location", frame=f)
        sunglasses.keyframe_insert("rotation_euler", frame=f)

    for f, r in [
        (1,   (0, 0, math.radians(4))),
        (48,  (0, 0, math.radians(-4))),
        (96,  (0, 0, math.radians(-28))),
        (132, (0, 0, math.radians(-38))),
        (288, (0, 0, math.radians(-38))),
    ]:
        boss_head.rotation_euler = r
        boss_head.keyframe_insert("rotation_euler", frame=f)

    for f, rz in [(48, 0.0), (66, 0.16), (82, -0.12), (96, 0.05), (212, -0.45)]:
        driver_wheel.rotation_euler = (rz, math.radians(-22), 0.0)
        driver_wheel.keyframe_insert("rotation_euler", frame=f)

    # Pedestrian: slow unsuspecting blind-corner walk -> accidental strike -> 7m+ horizontal airborne flight!
    ped_frames = [
        (1,   (42.0, -3.60, 0.00), (0, math.radians(10),  math.radians(90))),
        (178, (42.0, -2.55, 0.00), (0, math.radians(12),  math.radians(90))),
        (196, (42.0, -1.25, 0.03), (0, math.radians(12),  math.radians(90))),
        (206, (42.0, -0.60, 0.00), (0, math.radians(8),   math.radians(120))),
        (213, (42.0, -0.22, 0.00), (0, math.radians(2),   math.radians(148))),
        # IMPACT f214 -> LAUNCHED HORIZONTALLY PARALLEL TO GROUND!
        (218, (43.1, -0.12, 0.56), (math.radians(12), math.radians(70), math.radians(168))),
        (225, (44.6, -0.02, 0.96), (math.radians(16), math.radians(88), math.radians(176))),
        (234, (46.4,  0.04, 1.06), (math.radians(18), math.radians(90), math.radians(180))),
        (244, (48.0,  0.08, 0.78), (math.radians(20), math.radians(92), math.radians(182))),
        (253, (49.3,  0.10, 0.22), (math.radians(24), math.radians(90), math.radians(185))),
        (262, (50.3,  0.12, 0.28), (math.radians(105),math.radians(90), math.radians(196))),
        (274, (51.2,  0.15, 0.16), (math.radians(178),math.radians(90), math.radians(206))),
        (288, (51.2,  0.15, 0.16), (math.radians(178),math.radians(90), math.radians(206))),
    ]
    for f, l, r in ped_frames:
        ped_root.location = l
        ped_root.rotation_euler = r
        ped_root.keyframe_insert("location", frame=f)
        ped_root.keyframe_insert("rotation_euler", frame=f)
    set_interp(ped_root, default_interp="LINEAR")

    umb_frames = [
        (1,   (42.0, -3.55, 1.08), (math.radians(22), math.radians(-16), 0)),
        (178, (42.0, -2.50, 1.08), (math.radians(22), math.radians(-16), 0)),
        (196, (42.0, -1.20, 1.11), (math.radians(22), math.radians(-16), 0)),
        (206, (42.0, -0.56, 1.12), (math.radians(14), math.radians(-10), math.radians(20))),
        (213, (42.0, -0.20, 1.15), (math.radians(5),  math.radians(-5),  math.radians(40))),
        (222, (43.5, -0.80, 2.35), (math.radians(85),  math.radians(110), math.radians(140))),
        (238, (45.8, -1.20, 2.15), (math.radians(190), math.radians(240), math.radians(280))),
        (256, (47.8, -1.10, 0.28), (math.radians(265), math.radians(320), math.radians(390))),
        (274, (48.4, -1.15, 0.22), (math.radians(270), math.radians(335), math.radians(410))),
        (288, (48.4, -1.15, 0.22), (math.radians(270), math.radians(335), math.radians(410))),
    ]
    for f, l, r in umb_frames:
        umb_root.location = l
        umb_root.rotation_euler = r
        umb_root.keyframe_insert("location", frame=f)
        umb_root.keyframe_insert("rotation_euler", frame=f)
    set_interp(umb_root, default_interp="LINEAR")

    # Rain fall & cleanly disappearing puddle splash droplets
    for li, r_obj in enumerate(rain_layers):
        for f in range(1, TOTAL_FRAMES + 1, 8):
            phase = ((f + li * 3) % 8) / 8.0
            r_obj.location = (-phase * 0.45, 0.0, 1.2 - phase * 2.4)
            r_obj.keyframe_insert("location", frame=f)
        set_interp(r_obj, default_interp="LINEAR")

    for d, vx, vy, vz in splash_drops:
        d.location = (0, 0, -2.0)
        d.keyframe_insert("location", frame=1)
        d.keyframe_insert("location", frame=251)
        d.location = (0, 0, 0.04)
        d.keyframe_insert("location", frame=253)
        for df in (257, 263, 270):
            dt = (df - 253) / float(FPS)
            z = max(-0.25, 0.04 + vz * dt - 5.4 * dt * dt)
            d.location = (vx * dt, vy * dt, z)
            d.keyframe_insert("location", frame=df)
        d.location = (vx * 0.8, vy * 0.8, -2.0)  # sink cleanly below road after splash!
        d.keyframe_insert("location", frame=274)
        set_interp(d, default_interp="LINEAR")

    # --- SINGLE CINEMA CAMERA WITH ALL 6 SHOTS UNOBSTRUCTED & RAZOR-FRAMED ---
    cam_data = bpy.data.cameras.new("MainCam")
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.04
    cam_data.clip_end = 150.0
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = 2.4

    cam_obj = bpy.data.objects.new("MainCam", cam_data)
    link_obj(cam_obj, col)
    scene.camera = cam_obj

    def cam_pose(frame, pos, target, lens=50.0, focus_dist=None, fstop=2.4, roll_deg=0.0):
        pos_v = Vector(pos)
        tgt_v = Vector(target)
        direction = tgt_v - pos_v
        euler = direction.to_track_quat("-Z", "Y").to_euler()
        if abs(roll_deg) > 1e-4:
            euler.rotate_axis("Z", math.radians(roll_deg))
        cam_obj.location = pos_v
        cam_obj.rotation_euler = euler
        cam_data.lens = lens
        cam_data.dof.focus_distance = focus_dist if focus_dist else direction.length
        cam_data.dof.aperture_fstop = fstop
        cam_obj.keyframe_insert("location", frame=frame)
        cam_obj.keyframe_insert("rotation_euler", frame=frame)
        cam_data.keyframe_insert("lens", frame=frame)
        cam_data.dof.keyframe_insert("focus_distance", frame=frame)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=frame)

    def get_car_x(frame):
        for i in range(len(car_keys) - 1):
            f0, x0 = car_keys[i]
            f1, x1 = car_keys[i + 1]
            if f0 <= frame <= f1:
                return x0 + (x1 - x0) * ((frame - f0) / float(f1 - f0))
        return car_keys[-1][1]

    # SHOT 1 (f1..48): Clear Interior Portrait Close-Up of Boss Removing Sunglasses!
    for f in (1, 24, 48):
        cx = get_car_x(f)
        cam_pose(f,
                 pos=(cx + 0.08, -0.76, 0.99),
                 target=(cx - 0.64, -0.30, 0.91),
                 lens=34.0, fstop=2.2)

    # SHOT 2 (f49..96): Unobstructed 2.0s Driver 3/4 Profile Tracking Follow!
    for f in (49, 72, 96):
        cx = get_car_x(f)
        cam_pose(f,
                 pos=(cx + 0.84, -0.32, 0.96),
                 target=(cx + 0.30, 0.34, 0.91),
                 lens=38.0, fstop=2.2)

    # SHOT 3 (f97..132): Exterior Window Looking In at Boss (Sunglasses OFF!)
    for f in (97, 115, 132):
        cx = get_car_x(f)
        cam_pose(f,
                 pos=(cx - 0.26, -1.68, 1.04),
                 target=(cx - 0.64, -0.30, 0.92),
                 lens=48.0, fstop=2.2)

    # SHOT 4 (f133..180): Smooth Pull-Out Side Tracking Shot — FULL Black Toyota Racing Left->Right (2.0s)!
    for f, dist, lens_v in ((133, 2.75, 32.0), (156, 3.65, 21.0), (180, 3.80, 20.0)):
        cx = get_car_x(f)
        cam_pose(f,
                 pos=(cx + 0.15, -dist, 0.92),
                 target=(cx + 0.25, 0.0, 0.66),
                 lens=lens_v, fstop=2.8)

    # SHOT 5 (f181..216): Low Front-Angle Car Racing + Unsuspecting Pedestrian Stepping Out -> IMPACT!
    cam_pose(181, pos=(46.2, -1.25, 0.78), target=(38.8, -0.55, 0.78), lens=32.0, fstop=2.8)
    cam_pose(198, pos=(46.4, -1.05, 0.76), target=(40.8, -0.42, 0.80), lens=34.0, fstop=2.8)
    cam_pose(214, pos=(46.8, -0.95, 0.74), target=(42.0, -0.20, 0.84), lens=35.0, fstop=2.8)
    cam_pose(216, pos=(46.9, -0.95, 0.76), target=(42.2, -0.18, 0.85), lens=35.0, fstop=2.8)

    # SHOT 6 (f217..288): 3.0s HIGH-SPEED LATERAL TRACKING SHOT (y=-3.25 strictly INSIDE alley!)
    cam_pose(217, pos=(43.1, -3.20, 0.88), target=(43.1, -0.10, 0.62), lens=30.0, fstop=2.8, roll_deg=-2.0)
    cam_pose(226, pos=(44.8, -3.30, 0.96), target=(44.6, -0.02, 0.92), lens=30.0, fstop=2.8, roll_deg=-2.8)
    cam_pose(235, pos=(46.6, -3.30, 0.98), target=(46.4,  0.04, 1.00), lens=30.0, fstop=2.8, roll_deg=-2.0)
    cam_pose(245, pos=(48.4, -3.25, 0.86), target=(48.0,  0.08, 0.74), lens=30.0, fstop=2.8, roll_deg=-1.0)
    cam_pose(254, pos=(49.9, -3.15, 0.70), target=(49.3,  0.10, 0.30), lens=30.0, fstop=2.8, roll_deg=1.5)
    cam_pose(266, pos=(52.1, -2.55, 0.68), target=(50.4,  0.12, 0.30), lens=28.0, fstop=2.8, roll_deg=0.0)
    # Final chilling wide composition (f278..288): fallen pedestrian dead-center foreground (x=51.2),
    # stopped black Crown S133 twin headlights blazing 8.4m behind in the pouring dark rain!
    cam_pose(278, pos=(54.6, -0.95, 0.86), target=(48.2,  0.08, 0.48), lens=28.0, fstop=3.2, roll_deg=0.0)
    cam_pose(288, pos=(54.9, -0.88, 0.88), target=(48.0,  0.08, 0.50), lens=28.0, fstop=3.2, roll_deg=0.0)

    cut_frames = {48, 96, 132, 180, 216}
    set_interp(cam_obj, frame_ranges_const=cut_frames, default_interp="LINEAR")
    set_interp(cam_data, frame_ranges_const=cut_frames, default_interp="LINEAR")
    return cam_obj


def configure_cinema_render():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    eevee = scene.eevee
    for attr, val in [
        ("taa_render_samples", 24),
        ("use_raytracing", True),
        ("use_shadows", True),
        ("use_volumetric_shadows", False),
        ("volumetric_tile_size", "4"),
        ("volumetric_samples", 32),
        ("volumetric_end", 48.0),
        ("use_gtao", True),
    ]:
        if hasattr(eevee, attr):
            try:
                setattr(eevee, attr, val)
            except Exception:
                pass

    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.42

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.35

    world = bpy.data.worlds.new("RainyNoir1994")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.012, 0.024, 0.040, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Clean, silky volumetric mist (density 0.010 -> buttery smooth God-rays, zero grain!)
    vol = nt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.58, 0.74, 0.90, 1.0)
    vol.inputs["Density"].default_value = 0.010
    vol.inputs["Anisotropy"].default_value = 0.65
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    # Cold moonlight rim directional light
    sun = bpy.data.lights.new("Noir_MoonRim", type="SUN")
    sun.energy = 0.95
    sun.color = (0.38, 0.60, 0.94)
    sun_o = bpy.data.objects.new("Noir_MoonRim", sun)
    sun_o.rotation_euler = (math.radians(48), math.radians(-22), math.radians(32))
    scene.collection.objects.link(sun_o)


def build_full_scene():
    clear_scene()
    M = build_materials()

    col_set = make_collection("Alley_1994")
    col_car = make_collection("Vehicle_And_Chars")
    col_fx  = make_collection("Rain_FX")
    col_cam = make_collection("Camera")

    build_1994_hebei_alley(M, col_set)
    car_root, wheels, wipers, bkey_d, dkey_d = build_crown_s133_voxel(M, col_car)
    boss_root, boss_head, sunglasses, boss_arm = build_boss_voxel(M, car_root, col_car)
    drv_root, driver_wheel = build_driver_voxel(M, car_root, col_car)
    ped_root, umb_root = build_pedestrian_voxel(M, col_car)
    rain_layers, splash_root, splash_drops = build_rain_and_splash_system(M, col_fx)

    animate_all(car_root, wheels, wipers, bkey_d, dkey_d,
                boss_head, sunglasses, boss_arm, driver_wheel,
                ped_root, umb_root, rain_layers, splash_drops, col_cam)
    configure_cinema_render()

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"SAVED BLEND: {BLEND_PATH}")


def render_stills():
    scene = bpy.context.scene
    test_frames = [20, 72, 114, 156, 206, 234, 255, 282]
    for f in test_frames:
        scene.frame_set(f)
        out_p = os.path.join(STILLS_DIR, f"still_{f:03d}.png")
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"RENDERED STILL: {out_p}")


def render_animation():
    scene = bpy.context.scene
    scene.render.filepath = os.path.join(FRAMES_DIR, "frame_")
    bpy.ops.render.render(animation=True)
    print("RENDERED FULL ANIMATION!")


if __name__ == "__main__":
    argv = sys.argv
    mode = "stills"
    if "--" in argv:
        extra = argv[argv.index("--") + 1:]
        if extra:
            mode = extra[0]

    if mode == "stills":
        build_full_scene()
        render_stills()
    elif mode == "render":
        if not os.path.exists(BLEND_PATH):
            build_full_scene()
        else:
            bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
        render_animation()
    elif mode == "build_and_render":
        build_full_scene()
        render_animation()

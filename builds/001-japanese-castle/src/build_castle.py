"""Kasumijō • a spring evening, in four movements. Blender 5.3.1."""

import bpy
import math
import random
import json
from pathlib import Path
from math import *
from mathutils import Vector

random.seed(1527)
if bpy.app.background:
    bpy.ops.wm.read_factory_settings(use_empty=True)
else:
    if bpy.data.filepath or bpy.data.is_dirty:
        raise RuntimeError("Start from a fresh Blender session to build the castle")
    for item in list(bpy.data.objects):
        bpy.data.objects.remove(item, do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)
scene = bpy.context.scene
scene.timeline_markers.clear()
scene.frame_start, scene.frame_end = 1, 240
scene.render.fps = 24
for marker, frame in zip(
    ("Sketch", "Massing", "Detail", "Built", "Dusk"), (1, 49, 89, 133, 191)
):
    scene.timeline_markers.new(marker, frame=frame)
scene.render.engine = "CYCLES"
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 100
scene.cycles.samples = 64
scene.cycles.max_bounces = 4
scene.cycles.diffuse_bounces = 2
scene.cycles.use_denoising = True
scene.view_settings.look = "AgX - Medium High Contrast"


def gpu():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ["OPTIX", "CUDA"]:
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            devices = [d.name for d in prefs.devices if d.type == backend]
            if devices:
                for d in prefs.devices:
                    d.use = d.type == backend
                scene.cycles.device = "GPU"
                return [backend, devices]
        except (TypeError, RuntimeError):
            continue
    return ["CPU"]


device = gpu()


def group(name):
    global collection
    collection = bpy.data.collections.new(name)
    scene.collection.children.link(collection)


def obj(name, data, pos):
    o = bpy.data.objects.new(name, data)
    collection.objects.link(o)
    o.location = pos
    return o


def keys(target, prop, *frames):
    for f, val in frames:
        setattr(target, prop, val)
        target.keyframe_insert(data_path=prop, frame=f)


def show(o, start, stop=None):
    for prop in ("hide_render", "hide_viewport"):
        seq = [(start - 1, True), (start, False)]
        if stop:
            seq.extend([(stop - 1, False), (stop, True)])
        keys(o, prop, *seq)


component_ranges = []


class Batch:
    """Combine small architectural parts into one editable mesh per motion."""

    def __init__(self):
        self.v, self.f, self.ids, self.slots = [], [], [], {}
        self.starts = []

    def poly(self, points, faces, mat):
        off = len(self.v)
        self.starts.append(off)
        # Millimetric hand-set variation keeps adjacent trim faces distinct.
        if mat in (
            "trim",
            "red",
            "wood",
            "tile",
            "tile2",
            "stone",
            "stone2",
            "stone3",
            "gold",
            "plaster",
            "mortar",
            "bark",
            "pine",
            "pine2",
            "moss",
            "grass",
            "window",
            "paper",
        ):
            drift = Vector(tuple(random.uniform(-0.002, 0.002) for _ in range(3)))
            points = [Vector(p) + drift for p in points]
        self.v.extend(points)
        idx = self.slots.setdefault(mat, len(self.slots))
        for face in faces:
            self.f.append(tuple(i + off for i in face))
            self.ids.append(idx)

    def box(self, center, size, mat, angle=0):
        x, y, z = center
        c, s = cos(angle), sin(angle)
        a, b, h = [i * 0.5 for i in size]
        self.poly(
            [
                (x + u * c - v * s, y + u * s + v * c, z + k)
                for k in (-h, h)
                for u, v in ((-a, -b), (a, -b), (a, b), (-a, b))
            ],
            [
                (3, 2, 1, 0),
                (4, 5, 6, 7),
                (0, 1, 5, 4),
                (1, 2, 6, 5),
                (2, 3, 7, 6),
                (3, 0, 4, 7),
            ],
            mat,
        )

    def rod(self, p, q, r1, r2, mat, n=8):
        p, q = Vector(p), Vector(q)
        axis = (q - p).normalized()
        if not axis.length:
            return
        a = axis.orthogonal().normalized()
        b = axis.cross(a)
        rim = [a * cos(t * tau / n) + b * sin(t * tau / n) for t in range(n)]
        self.poly(
            [pt + max(0.0001, r) * v for pt, r in ((p, r1), (q, r2)) for v in rim],
            [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
            + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)],
            mat,
        )

    def ball(self, center, radii, mat, n=8, rings=5):
        x, y, z = center
        a, b, c = radii
        verts = [(x, y, z - c)]
        faces = []
        for j in range(1, rings):
            t = pi * j / rings
            for i in range(n):
                u = tau * i / n
                verts.append(
                    (x + a * cos(u) * sin(t), y + b * sin(u) * sin(t), z - c * cos(t))
                )
                k, l = 1 + (j - 1) * n + i, 1 + (j - 1) * n + (i + 1) % n
                faces.append((0, l, k) if j == 1 else (k - n, l - n, l, k))
                if j == rings - 1:
                    faces.append((k, l, 1 + n * j))
        verts.append((x, y, z + c))
        self.poly(verts, faces, mat)

    def finish(self, name, origin=(0, 0, 0), start=70, end=92, mode="rise"):
        me = bpy.data.meshes.new(name)
        pivot = Vector(origin)
        me.from_pydata([Vector(p) - pivot for p in self.v], [], self.f)
        for m in self.slots:
            me.materials.append(materials[m])
        me.polygons.foreach_set("material_index", self.ids)
        me.update()
        o = obj(name, me, origin)
        component_ranges.append((o, self.starts + [len(self.v)]))
        if mode != "none":
            show(o, start)
            keys(
                o,
                "scale",
                (start, (1, 1, 0.001) if mode == "rise" else (0.001,) * 3),
                (end, (1,) * 3),
            )
        return o


def ink(points, start, end, width=0.028):
    cu = bpy.data.curves.new("Sumi", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = width * 1.32
    cu.bevel_resolution = 0
    cu.use_fill_caps = True
    cu.materials.append(materials["ink"])
    line = cu.splines.new("POLY")
    line.points.add(len(points) - 1)
    for v, p in zip(line.points, points):
        v.co = (*p, 1)
    keys(cu, "bevel_factor_end", (start, 0), (end, 1))
    o = obj("Brushstroke", cu, (0, 0, 0))
    show(o, start, 55)
    return o


palette = dict(
    bank="66834f",
    plaster="fff4dc",
    stone="827e78",
    stone2="9b9585",
    stone3="645f5c",
    mortar="463f43",
    tile="203346",
    tile2="40586a",
    trim="341f21",
    wood="a7542d",
    red="c33118",
    gold="ffbb29",
    window="533324",
    paper="ff7736",
    bark="41252a",
    pine="194a40",
    pine2="417452",
    pink="f976a0",
    pink2="ffb3c7",
    pink3="ffe1dd",
    grass="779455",
    moss="516e39",
    sand="d7b888",
    water="167985",
    ink="201923",
    washi="f1ddba",
)


def rgb(code):
    return tuple((c / 255) ** 2.2 for c in bytes.fromhex(code)) + (1,)


def finish_material(name, code):
    m = bpy.data.materials.new(name)
    m.diffuse_color = rgb(code)
    m.use_nodes = True
    nt = m.node_tree
    link = nt.links.new

    def node(kind, x, y):
        n = nt.nodes.new("ShaderNode" + kind)
        n.location = (x, y)
        return n

    nt.nodes.clear()
    bs = node("BsdfPrincipled", 300, 200)
    link(bs.outputs[0], node("OutputMaterial", 630, 200).inputs[0])
    inp = bs.inputs
    inp["Roughness"].default_value = 0.68
    inp["Base Color"].default_value = rgb(code)
    if name in ("ink", "washi"):
        return m
    # A shared world-space front reveals all surfaces, including the moat.
    pos = node("NewGeometry", -1440, 0).outputs["Position"]
    sep = node("SeparateXYZ", -1240, 0)
    link(pos, sep.inputs[0])

    def op(kind, a, b, x, y, clamp=False):
        n = node("Math", x, y)
        n.operation = kind
        n.use_clamp = clamp
        for i, v in enumerate([a, b]):
            if isinstance(v, (float, int)):
                n.inputs[i].default_value = v
            else:
                link(v, n.inputs[i])
        return n.outputs[0]

    wave = node("Value", -1240, 200).outputs[0]
    keys(wave, "default_value", (130, -60), (133, -16), (174, 16), (178, 60))
    for f in (
        wave.id_data.animation_data.action.layers[0].strips[0].channelbags[0].fcurves
    ):
        for k in f.keyframe_points:
            k.interpolation = "LINEAR"
    delta = op("SUBTRACT", wave, sep.outputs[0], -1040, 100)
    reveal = op("ADD", delta, 0.5, -820, 250, True)
    mix = node("MixRGB", -310, 240)
    mix.inputs[1].default_value = (0.89, 0.86, 0.80, 1)
    mix.inputs[2].default_value = rgb(code)
    if name in ("bank", "grass", "water"):
        mix.inputs[1].default_value = {
            "bank": (0.46, 0.425, 0.38, 1),
            "grass": (0.68, 0.65, 0.6, 1),
            "water": (0.48, 0.54, 0.6, 1),
        }[name]
    if name == "bank":
        grain = node("TexNoise", -1110, 710)
        link(pos, grain.inputs[0])
        grain.inputs["Scale"].default_value = 0.38
        grain.inputs["Detail"].default_value = 4
        ramp = node("ValToRGB", -790, 710)
        ramp.color_ramp.elements[0].position = 0.24
        ramp.color_ramp.elements[0].color = rgb("3c6550")
        ramp.color_ramp.elements[1].position = 0.78
        ramp.color_ramp.elements[1].color = rgb("a2ac64")
        link(grain.outputs[0], ramp.inputs[0])
        link(ramp.outputs[0], mix.inputs[2])
    link(reveal, mix.inputs[0])
    link(mix.outputs[0], inp["Base Color"])
    band = op("ABSOLUTE", delta, 0, -820, -80)
    glow = op("SUBTRACT", 1, op("MULTIPLY", band, 2, -610, -80), -400, -80, True)
    power = op("MULTIPLY", glow, 5, -190, -80)
    if name in ("paper", "window"):
        lamp = node("Value", -190, -310).outputs[0]
        keys(
            lamp,
            "default_value",
            (188, 0),
            (210, 5 if name == "paper" else 2.8),
            (240, 8 if name == "paper" else 4),
        )
        power = op("ADD", power, lamp, 20, -80)
    inp["Emission Color"].default_value = (
        1,
        0.32 if name in ("paper", "window") else 0.59,
        0.10,
        1,
    )
    link(power, inp["Emission Strength"])
    if name in ("water", "tile", "tile2", "gold"):
        rough = {"water": 0.12, "gold": 0.26}.get(name, 0.39)
        link(
            op("ADD", 0.68, op("MULTIPLY", reveal, rough - 0.68, -570, 520), -300, 520),
            inp["Roughness"],
        )
        if name == "gold":
            link(reveal, inp["Metallic"])
        if name == "water":
            inp["IOR"].default_value = 1.333
            noise = node("TexNoise", -800, -400)
            link(pos, noise.inputs[0])
            noise.inputs["Scale"].default_value = 3
            bump = node("Bump", 0, -500)
            bump.inputs["Distance"].default_value = 0.024
            link(noise.outputs[0], bump.inputs["Height"])
            link(reveal, bump.inputs["Strength"])
            link(bump.outputs[0], inp["Normal"])
    return m


materials = {k: finish_material(k, v) for k, v in palette.items()}
group("01 • Paper")
b = Batch()
b.box((0, 0, -0.23), (160, 160, 0.1), "washi")
show(b.finish("Drawing board", mode="none"), 1, 59)

group("02 Grounds")


def build_grounds():
    """A dressed-stone moat and the approach across the drum bridge."""
    rng = random.Random(29878)
    stone = lambda: rng.choice(("stone", "stone2", "stone3"))
    for i, (x, y) in enumerate(((14, 12), (10, 8))):
        ink(
            [
                (-x, -y, 0.04),
                (x, -y, 0.04),
                (x, y, 0.04),
                (-x, y, 0.04),
                (-x, -y, 0.04),
            ],
            1 + i * 3,
            9 + i * 3,
            0.04,
        )
        ink(
            [(-x, -y, 1), (x, -y, 1), (x, y, 1), (-x, y, 1), (-x, -y, 1)],
            6 + i * 2,
            12 + i * 2,
        )
        for j, k in ((-1, -1), (1, -1), (1, 1)):
            ink([(j * x, k * y, 0.04), (j * x, k * y, 1)], 7 + i * 3, 10 + i * 3)
    for side in (-1, 1):
        ink([(side * 1.45, -17, 1), (side * 1.45, -12, 1)], 6, 11)
        for z in (1, 1.75):
            ink(
                [
                    (side * 1.45, y, z + 0.63 * (1 - ((y + 10) / 2) ** 2))
                    for y in [-12 + i * 0.25 for i in range(17)]
                ],
                11,
                16,
            )
    b = Batch()
    b.box((0, 0, -0.1), (29, 25, 0.2), "water")
    b.finish("Moat • mirror", start=49, end=54)
    b = Batch()
    b.box((0, 0, 0.47), (20, 16, 1.06), "grass")
    b.finish("Inner island", start=49, end=59)
    b = Batch()
    for s in (-1, 1):
        b.box((0, s * 31, 0.435), (100, 38, 1.11), "bank")
        b.box((s * 32, 0, 0.435), (36, 24, 1.11), "bank")
    b.finish("Outer gardens", start=49, end=57)

    # Interlocking courses with an irregular batter and dressing stones at the lip.
    b = Batch()
    for outer in (0, 1):
        for cross in (0, 1):
            half = 10 + 4 * outer - 2 * cross
            bank = 8 + 4 * outer + 2 * cross
            for side in (-1, 1):
                for course in range(4):
                    count = half * 2 + course % 2
                    edge = -half
                    for i in range(count):
                        end = (
                            half
                            if i == count - 1
                            else -half
                            + (2 * half) * (i + 1) / count
                            + rng.uniform(-0.2, 0.2)
                        )
                        depth = 0.35 - 0.066 * course + rng.uniform(0, 0.08)
                        along = (end + edge) * 0.5
                        across = side * (bank + (0.5 * depth - 0.055) * (1 - 2 * outer))
                        x, y = (across, along) if cross else (along, across)
                        b.box(
                            (x, y, 0.091 + 0.264 * course),
                            (
                                end - edge - 0.023,
                                depth + 0.11,
                                0.25 + rng.uniform(-0.01, 0.01),
                            ),
                            stone(),
                            pi * 0.5 * cross,
                        )
                        edge = end
    b.finish("Moat • granite courses", start=89, end=102)
    b = Batch()
    for i in range(30):
        y = -12.25 - i * 0.5
        cuts = (
            -1.45,
            -0.45 + rng.uniform(-0.25, 0.25),
            0.45 + rng.uniform(-0.25, 0.25),
            1.45,
        )
        for l, r in zip(cuts, cuts[1:]):
            b.box(
                ((l + r) / 2, y, 0.975),
                (r - l - 0.024, 0.479, 0.1 + rng.uniform(0, 0.018)),
                "sand",
            )
        for s in (-1, 1):
            b.box((s * 1.53, y, 1.017), (0.13, 0.488, 0.112), stone())
    b.finish("Sandstone road", origin=(0, 0, 0.98), start=89, end=99)

    # Drum bridge: each board and each lacquer rail follows the arch.
    def deck(t):
        return -12 + 4 * t, 1.048 + 2.52 * t * (1 - t)

    def span(x, width, height, offset, count, material, gap=0):
        for i in range(count):
            v = []
            for t in ((i + gap) / count, (i + 1 - gap) / count):
                y, z = deck(t)
                for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    v.append((x + dx * width / 2, y, z + offset + dz * height / 2))
            b.poly(
                v,
                [
                    (0, 1, 2, 3),
                    (7, 6, 5, 4),
                    (0, 4, 5, 1),
                    (1, 5, 6, 2),
                    (2, 6, 7, 3),
                    (3, 7, 4, 0),
                ],
                material,
            )

    b = Batch()
    span(0, 3.04, 0.146, -0.073, 23, "wood", 0.085)
    for side in (-1, 1):
        span(side * 1.31, 0.22, 0.32, -0.26, 12, "red")
        span(side * 0.57, 0.17, 0.27, -0.25, 12, "trim")
        for i in (1, 3):
            y, z = deck(i / 4)
            x = side * 1.31
            b.rod((x, y, -0.09), (x, y, z - 0.33), 0.104, 0.102, "trim")
            b.rod((x, y, 0.04), (x, y, 0.37), 0.135, 0.119, "stone")
    b.finish("Taikobashi • deck", origin=(0, -10, 0), start=60, end=74)
    b = Batch()
    for side in (-1, 1):
        x = side * 1.415
        for offset, h, w, m in (
            (0.135, 0.106, 0.106, "red"),
            (0.402, 0.057, 0.069, "red"),
            (0.73, 0.107, 0.145, "red"),
            (0.8, 0.043, 0.157, "trim"),
        ):
            span(x, w, h, offset, 16, m)
        for i in range(13):
            y, z = deck(i / 12)
            main = i % 3 == 0
            w = 0.142 if main else 0.056
            b.box((x, y, z + 0.382), (w, w, 1.07 if main else 0.76), "red")
            if main:
                b.box((x, y, z + 0.876), (0.19, 0.19, 0.074), "trim")
                b.rod((x, y, z + 0.906), (x, y, z + 0.962), 0.094, 0.068, "gold")
                b.ball((x, y, z + 0.997), (0.073, 0.073, 0.093), "gold")
    b.finish("Taikobashi • lacquer and brass", origin=(0, -10, 1), start=94, end=106)
    # Chochin with bent bamboo ribs and silk tassels.
    for i, y in enumerate((-12.5, -14.6, -16.7)):
        b = Batch()
        for side in (-1, 1):
            x = side * 1.84
            u = side * 2.21
            b.box((u, y, 1.125), (0.345, 0.345, 0.28), "stone2")
            b.box((u, y, 2.262), (0.112, 0.115, 2.22), "trim")
            b.box((u - side * 0.22, y, 3.16), (0.79, 0.106, 0.096), "trim")
            b.rod((u, y, 2.88), (u - side * 0.257, y, 3.16), 0.033, 0.033, "wood")
            b.rod((u, y, 3.3), (u, y, 3.4), 0.096, 0.052, "gold")
            b.rod((x, y, 2.91), (x, y, 3.16), 0.019, 0.019, "trim")
            b.rod((x, y, 1.95), (x, y, 2.17), 0.043, 0.015, "red")
            b.ball((x, y, 2.55), (0.254, 0.254, 0.406), "paper", 16, 12)
            for k in range(-4, 5):
                r = 0.252 * sqrt(1 - (k * 0.075 / 0.406) ** 2)
                z = 2.55 + k * 0.075
                b.rod(
                    (x, y, z - 0.006),
                    (x, y, z + 0.006),
                    r + 0.004,
                    r + 0.004,
                    "red",
                    16,
                )
            for z in (2.18, 2.92):
                b.rod((x, y, z - 0.036), (x, y, z + 0.036), 0.143, 0.143, "trim", 16)
        b.finish(
            "Procession • chochin %02d" % (i + 1),
            origin=(0, y, 0.99),
            start=101 + i * 3,
            end=114 + i * 3,
        )
    b = Batch()
    for side in (-1, 1):
        for x, y in ((3.7, -12.65), (3.2, -7.5), (9.4, -2.2)):
            x *= side
            for z, z2, r, r2, m in (
                (0.973, 1.09, 0.359, 0.344, "stone"),
                (1.09, 1.21, 0.317, 0.176, "stone2"),
                (1.21, 1.64, 0.14, 0.125, "stone"),
                (1.64, 1.76, 0.128, 0.345, "stone"),
                (1.76, 1.84, 0.345, 0.341, "stone2"),
                (1.84, 2.22, 0.2, 0.2, "window"),
                (2.22, 2.293, 0.432, 0.457, "stone2"),
                (2.293, 2.35, 0.457, 0.284, "stone"),
                (2.35, 2.497, 0.284, 0.105, "stone"),
                (2.497, 2.536, 0.118, 0.1, "stone2"),
                (2.536, 2.613, 0.065, 0.107, "stone"),
                (2.613, 2.753, 0.107, 0.012, "stone"),
            ):
                b.rod((x, y, z), (x, y, z2), r, r2, m, 6)
            for k in range(6):
                a = k * pi / 3
                b.box(
                    (x + 0.213 * cos(a), y + 0.213 * sin(a), 2.03),
                    (0.08, 0.072, 0.384),
                    "stone",
                    a,
                )
    b.finish("Garden • carved tōrō", origin=(0, 0, 0.99), start=105, end=120)

    b = Batch()
    for cx, cy in (
        (-7, -8.83),
        (6, -11.2),
        (10.9, -3),
        (13.2, 1),
        (-10.9, -2),
        (-13.2, 2),
        (10.7, 5),
        (-4, 8.8),
    ):
        for i in range(14):
            x, y = cx + rng.uniform(-1.1, 1.1), cy + rng.uniform(-0.61, 0.61)
            r = rng.uniform(0.08, 0.219)
            z = 0.012 + 0.002 * i
            b.rod((x, y, z - 0.049), (x, y, z), r, r, "moss" if i % 3 else "pine2", 10)
            if i in (3, 7, 10):
                for k in range(6):
                    a = k * pi / 3
                    b.rod(
                        (x, y, z),
                        (x + 0.086 * cos(a), y + 0.086 * sin(a), z + 0.084),
                        0.044,
                        0.009,
                        "pink2",
                        5,
                    )
                b.ball((x, y, z + 0.07), (0.045, 0.045, 0.045), "gold")
    b.finish("Waterlilies", start=113, end=125)
    b = Batch()
    for cx, cy in (
        (-8.6, -8.57),
        (-6.6, -8.58),
        (4.8, -8.6),
        (8.8, -11.42),
        (-4.9, -11.36),
        (10.5, -5.8),
        (10.62, -0.4),
        (13.42, 2.7),
        (13.43, -6.6),
        (-10.6, 4),
        (-13.46, -7),
        (4.4, 8.59),
    ):
        for i in range(rng.randint(4, 8)):
            x = cx + rng.uniform(-0.18, 0.18)
            y = cy + rng.uniform(-0.16, 0.16)
            h = rng.uniform(0.44, 0.98)
            for k in range(6):
                a = k * pi / 3 + rng.uniform(0, 0.88)
                d = rng.uniform(0.19, 0.48)
                z = h * rng.uniform(0.52, 0.93)
                m = rng.choice(("moss", "pine2", "grass"))
                elbow = (x + d * 0.31 * cos(a), y + d * 0.31 * sin(a), z * 0.68)
                root = (x + 0.042 * cos(a), y + 0.042 * sin(a), -0.012 - 0.008 * k)
                b.rod(root, elbow, 0.032, 0.022, m, 4)
                b.rod(elbow, (x + d * cos(a), y + d * sin(a), z), 0.022, 0.004, m, 4)
            if i % 2 == 0:
                b.rod((x, y, -0.034), (x + 0.084, y, h + 0.04), 0.016, 0.013, "moss", 5)
                b.rod(
                    (x + 0.08, y, h), (x + 0.099, y, h + 0.18), 0.035, 0.025, "wood", 5
                )
    b.finish("Moat • reed beds", start=104, end=120)


build_grounds()


group("03 Ramparts")


def build_ramparts():
    """Concave stone revetments, tiled curtains and the vermilion gate."""
    rng = random.Random(5179)
    rocks = ["stone", "stone2", "stone3", "stone"]

    # Both loops counterclockwise seen from above.
    def loft(b, lo, hi, mat):
        n = len(lo)
        faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, j + n, i + n))
        b.poly(lo + hi, faces, mat)

    def pedestal(name, x, y, a, b, flare, h, rows, when):
        def ext(t):
            return flare * (1 - t) ** 2.25

        def perimeter(t):
            return [
                (x + i * (a + ext(t)), y + j * (b + ext(t)), 1 + t * h)
                for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            ]

        core, facing = Batch(), Batch()
        for row in range(rows):
            bottom, top = row / rows, (row + 1) / rows
            loft(core, perimeter(bottom), perimeter(top), "mortar")
            # Each course follows the wall's changing batter. Adjacent faces
            # meet at mitered corners, with a small reveal between stones.
            for k in range(4):
                w, d = (a, b) if k % 2 == 0 else (b, a)
                u, v = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]
                count = round((w + ext(bottom)) * 2 / 0.78) + row % 2
                seams = (
                    [-1]
                    + [
                        -1 + 2 * (j + rng.uniform(-0.24, 0.24)) / count
                        for j in range(1, count)
                    ]
                    + [1]
                )
                for left, right in zip(seams, seams[1:]):
                    reach = rng.uniform(0.06, 0.115)

                    def border(t):
                        pts = []
                        for s, inset in [
                            (left, reach),
                            (right, reach),
                            (right, -0.07),
                            (left, -0.07),
                        ]:
                            along = s * (w + ext(t) + inset) + (
                                0.014 if s == left else -0.014
                            )
                            radial = d + ext(t) + inset
                            pts.append(
                                (
                                    x + u * along + v * radial,
                                    y + v * along - u * radial,
                                    1 + t * h,
                                )
                            )
                        return pts

                    loft(
                        facing,
                        border(bottom + 0.014 / h),
                        border(top - 0.014 / h),
                        rng.choice(rocks),
                    )
        core.finish(name + " • batter", (x, y, 1), when, when + 11)
        facing.finish(name + " • cut blocks", (x, y, 1), 89, 103)
        lower, upper = perimeter(0), perimeter(1)
        ink(lower[:3], 11, 17)
        ink(upper[:3], 14, 20)
        for j in range(3):
            ink([perimeter(i / 6)[j] for i in range(7)], 13 + j, 18 + j, 0.021)

    pedestal("Tenshu foundation", 0, 1, 4, 3, 1, 3.5, 8, 53)
    for x in (-8, 8):
        for y in (-6, 6):
            pedestal(f"Corner {x:+d} {y:+d}", x, y, 1.5, 1.5, 0.3, 1.5, 4, 55)

    def wall(name, x, y, length, angle):
        body, surface = Batch(), Batch()

        def point(i, j, k):
            return (
                x + i * cos(angle) - j * sin(angle),
                y + i * sin(angle) + j * cos(angle),
                k,
            )

        def rect(b, i, j, k, w, d, h, mat):
            b.box(point(i, j, k), (w, d, h), mat, angle)

        L = length
        rect(body, 0, 0, 1.405, L, 0.91, 0.83, "mortar")
        rect(body, 0, 0, 2.48, L, 0.55, 1.36, "plaster")
        for h in range(2):
            n = round(L / 0.78) + h
            for i in range(n):
                rect(
                    surface,
                    (i + 0.5) * L / n - L / 2,
                    0,
                    1.20 + 0.401 * h,
                    L / n - 0.028,
                    rng.uniform(1.00, 1.07),
                    0.375,
                    rng.choice(rocks),
                )
        for z, w, t in [(1.85, 0.68, 0.10), (3.11, 0.7, 0.13), (3.23, 0.92, 0.09)]:
            rect(surface, 0, 0, z, L, w, t, "trim")
        n = round(L / 0.86)
        for i in range(n):
            u = (i + 0.5) * L / n - L / 2
            rect(surface, u, 0, 2.51, 0.125, 0.575, 0.36, "trim")
        for side in (-1, 1):
            for i in range(5):
                rect(
                    surface,
                    0,
                    side * (i + 0.5) * 0.113,
                    3.47 - 0.045 * i,
                    L,
                    0.125,
                    0.095,
                    "tile",
                )
            n = round(L / 0.23)
            for i in range(n):
                u = (i + 0.5) * L / n - L / 2
                surface.rod(
                    point(u, 0, 3.55),
                    point(u, side * 0.6, 3.315),
                    0.048,
                    0.061,
                    "tile2",
                    6,
                )
        rect(surface, 0, 0, 3.57, L, 0.18, 0.14, "tile")
        body.finish(name + " • plaster", (x, y, 1), 59, 73)
        surface.finish(name + " • coping", (x, y, 1), 93, 107)
        for z in (1, 3.23, 3.55):
            ink([point(-L / 2, -0.32, z), point(L / 2, -0.32, z)], 7, 14, 0.023)

    wall("North curtain", 0, 6, 13.14, pi)
    for s in (-1, 1):
        wall(f"Side curtain {s}", 8 * s, 0, 9.14, s * pi / 2)
        wall(f"South curtain {s}", 4.265 * s, -6, 4.57, 0)

    gate, stairs, finish, roof = Batch(), Batch(), Batch(), Batch()
    gate.box((0, -6, 1.743), (4.14, 1.15, 1.51), "stone")
    gate.box((0, -6, 4.74), (4.48, 1.54, 0.52), "trim")
    for side in (-1, 1):
        gate.box((side * 1.875, -6, 3.47), (0.75, 1.14, 2.01), "red")
        for y in (-6.58, -5.42):
            for w in (1.59, 2.16):
                x = w * side
                finish.box((x, y, 3.49), (0.245, 0.24, 2.08), "red")
                for z, h, mat in [
                    (2.54, 0.18, "trim"),
                    (2.66, 0.06, "gold"),
                    (4.26, 0.07, "gold"),
                    (4.43, 0.25, "trim"),
                ]:
                    finish.box((x, y, z), (0.29, 0.29, h), mat)
                for i in range(3):
                    finish.box(
                        (x, y, 4.64 + 0.14 * i),
                        (0.32 + 0.17 * i, 0.76 + 0.12 * i, 0.12),
                        ["red", "gold", "red"][i],
                    )
        finish.box((side * 1.89, -6.594, 3.46), (0.46, 0.065, 1.61), "wood")
        x = side * 1.90
        finish.rod((x, -7, 5.24), (x, -7, 4.08), 0.023, 0.023, "trim")
        finish.ball((x, -7, 3.93), (0.212, 0.212, 0.334), "paper", 12, 8)
        for z in (3.61, 4.25):
            finish.rod((x, -7, z - 0.035), (x, -7, z + 0.035), 0.115, 0.115, "trim")
        ink(
            [
                (side * 1.5, -6.62, 2.5),
                (side * 1.5, -6.62, 4.5),
                (side * 2.25, -6.62, 4.5),
                (side * 2.25, -6.62, 1),
            ],
            15,
            21,
        )
        # Steps run continuously from the bridge, through the gate, down inside.
        length = 1.46 if side < 0 else 2.15
        for i in range(8):
            height = 1.5 * (8 - i) / 8
            y = -6 + side * (0.55 + (i + 0.5) * length / 8)
            stairs.box(
                (0, y, 1 + height / 2), (3.09, length / 8 + 0.005, height), rocks[i % 4]
            )
            stairs.box(
                (0, y, 1 + height - 0.023), (3.16, length / 8 + 0.028, 0.055), "stone2"
            )
            if side < 0:
                ink([(-1.58, y, 1 + height), (1.58, y, 1 + height)], 18, 23, 0.017)
        for x in (-1.67, 1.67):

            def rake(u, z):
                return (x, -6 + side * (0.55 + u * length), 2.50 - 1.5 * u + z)

            for i in range(5):
                u = i / 4
                finish.rod((x, rake(u, 0)[1], 0.96), rake(u, 0.49), 0.077, 0.077, "red")
                finish.ball(rake(u, 0.55), (0.093, 0.093, 0.115), "gold")
            for z, r in [(0.14, 0.038), (0.42, 0.061)]:
                finish.rod(rake(0, z), rake(1, z), r, r, "red")
    finish.box((0, -6.83, 4.49), (4.93, 0.18, 0.16), "red")
    finish.box((0, -6.935, 4.73), (1.07, 0.105, 0.53), "gold")
    finish.box((0, -6.997, 4.73), (0.97, 0.062, 0.44), "trim")
    for i in range(5):
        p = (sin(i * tau / 5) * 0.115, -7.04, 4.73 + cos(i * tau / 5) * 0.115)
        finish.ball(p, (0.072, 0.035, 0.072), "gold")
    for j in range(8):
        t = (j + 0.5) / 8
        gate.box(
            (0, -6, 4.94 + 0.113 * j),
            (4.4, 2.81 * (1 - t**0.606), 0.145),
            "red" if j % 2 else "trim",
        )
    gate.finish("Gate • lintel and piers", (0, -6, 1), 61, 78)
    stairs.finish("Gate • two stone flights", (0, -6, 1), 68, 81)
    finish.finish("Gate • brackets and lamps", (0, -6, 1), 95, 110)

    def tile(x, t, dz=0):
        return (
            x,
            -6 + t * 1.41,
            5.00 + 0.97 * (1 - abs(t)) ** 1.65 + 0.32 * (x / 2.82) ** 4 + dz,
        )

    for side in (-1, 1):
        for j in range(6):
            t0, t1 = sorted([side * j / 6, side * (j + 1) / 6])
            for i in range(16):
                x = -2.82 + i * 5.64 / 16
                p = [(x, t0), (x + 5.64 / 16, t0), (x + 5.64 / 16, t1), (x, t1)]
                loft(
                    roof,
                    [tile(u, v, -0.15) for u, v in p],
                    [tile(u, v) for u, v in p],
                    "tile",
                )
            for i in range(27):
                x = -2.82 + i * 5.64 / 26
                roof.rod(tile(x, t0, 0.02), tile(x, t1, 0.02), 0.059, 0.059, "tile2")
        ink([tile(i * 2.82 / 12, side) for i in range(-12, 13)], 17, 23, 0.038)
    for i in range(-10, 10):
        for t, z, r, mat in [
            (0, 0.07, 0.113, "tile"),
            (-1, -0.11, 0.053, "gold"),
            (1, -0.11, 0.053, "gold"),
        ]:
            roof.rod(tile(i * 0.282, t, z), tile((i + 1) * 0.282, t, z), r, r, mat)
    ink([tile(i * 0.282, 0, 0.12) for i in range(-10, 11)], 19, 25, 0.041)
    for side in (-1, 1):
        ink([tile(side * 2.82, i / 6) for i in range(-6, 7)], 21, 26)
        roof.ball(tile(side * 2.82, 0, 0.09), (0.15, 0.15, 0.15), "gold")
    roof.finish("Gate • upswept tile canopy", (0, -6, 4.92), 101, 116)


build_ramparts()


group("04 Tenshu")


def build_tenshu():
    """Stack battered tiers with separate timber, tile, and metalwork lifts."""

    def chain(b, pts, radius, mat, sides=6):
        for i, (p, q) in enumerate(zip(pts, pts[1:])):
            # Give each joint a small lap, separating end caps and facets.
            tangent = (Vector(q) - Vector(p)).normalized()
            thickness = radius + 0.0025 * (i % 2)
            b.rod(
                Vector(p) - tangent * 0.002,
                Vector(q) + tangent * 0.002,
                thickness,
                thickness,
                mat,
                sides,
            )

    def shachi(b, x, y, z, sign):
        def p(u, h, d=0):
            return (x + u * sign, y + d, z + h)

        pts = [
            p(u, h)
            for u, h in [
                (0.25, 0.18),
                (0.09, 0.21),
                (-0.12, 0.29),
                (-0.2, 0.49),
                (-0.16, 0.68),
                (-0.05, 0.79),
            ]
        ]
        sizes = [0.11, 0.19, 0.17, 0.13, 0.07, 0.045]
        for i in range(len(pts) - 1):
            b.rod(pts[i], pts[i + 1], sizes[i], sizes[i + 1], "gold", 10)
        b.ball(p(0.16, 0.24), (0.22, 0.185, 0.17), "gold", 12, 7)
        b.ball(p(0.32, 0.17), (0.135, 0.14, 0.075), "gold")
        for k in (-1, 1):
            b.ball(p(0.24, 0.29, k * 0.16), (0.047, 0.035, 0.047), "trim")
            b.rod(
                p(0.1, 0.25, k * 0.12), p(-0.12, 0.09, k * 0.36), 0.098, 0.015, "gold"
            )
            b.rod(
                p(0.12, 0.33, k * 0.07), p(0.02, 0.56, k * 0.12), 0.066, 0.008, "gold"
            )
            b.rod(pts[-1], p(-0.035 + 0.18 * k, 1.02 - 0.08 * k), 0.085, 0.009, "gold")
        for i in range(4):
            b.rod(
                p(-0.15, 0.29 + i * 0.096),
                p(-0.38, 0.34 + i * 0.118),
                0.073,
                0.009,
                "gold",
            )

    for name, x, y in [
        ("Tenshu", 0, 1),
        ("SW", -8, -6),
        ("SE", 8, -6),
        ("NW", -8, 6),
        ("NE", 8, 6),
    ]:
        main = name == "Tenshu"
        count = 5 if main else 2
        for tier in range(count):
            label = f"{name} | {tier + 1}"
            top = tier == count - 1
            z = (4.5 + 2.06 * tier) if main else (2.5 + 1.58 * tier)
            a, b = (
                (3.86 - 0.49 * tier, 2.91 - 0.38 * tier)
                if main
                else (1.46 - 0.32 * tier, 1.46 - 0.32 * tier)
            )
            over = (1.03 if not top else 0.88) if main else 0.57
            A, B = a + over, b + over
            U, V = (
                ((1.83 if main else 0.88), 0)
                if top
                else (a - 0.56, b - 0.42)
                if main
                else (a - 0.35, b - 0.35)
            )
            wall = (1.62 if top else 1.42) if main else 1.12
            h = (1.45 if main else 0.97) if top else (0.81 if main else 0.64)
            lift = 0.39 if main else 0.24
            e = z + wall
            onset = 64 + 5 * tier if main else 66 + 7 * tier
            pen = 17 + 4 * tier if main else 12 + 4 * tier
            detail = 89 + 5 * tier if main else 92 + 5 * tier
            mass = Batch()
            timber = Batch()
            roof = Batch()
            tiles = Batch()
            mass.box(
                (x, y, z + (wall + 0.22) / 2), (2 * a, 2 * b, wall + 0.22), "plaster"
            )
            if not top:
                mass.box((x, y, z + wall + 0.36), (2 * U, 2 * V, 0.69), "plaster")
            if main and top:
                timber.box((x, y, z + 0.21), (2 * a + 0.91, 2 * b + 0.91, 0.13), "trim")
            for side in range(4):
                c, s = round(cos(side * pi / 2)), round(sin(side * pi / 2))

                def P(u, r, Z):
                    return (x + c * u + s * r, y + s * u - c * r, Z)

                def box(u, r, Z, w, d, t, material):
                    # Stagger corner rail joins by a few millimetres.
                    timber.box(
                        P(u, r, z + Z + (0.004 if side % 2 else 0)),
                        (w, d, t),
                        material,
                        side * pi / 2,
                    )

                w, r = (a, b) if side % 2 == 0 else (b, a)
                W, R = (A, B) if side % 2 == 0 else (B, A)
                L, D = (U, V) if side % 2 == 0 else (V, U)
                box(0, r, 0.18, 2 * w + 0.09, 0.125, 0.14, "trim")
                box(0, r, wall - 0.1, 2 * w + 0.21, 0.24, 0.17, "trim")
                for k in (-1, 1):
                    box(k * (w - 0.04), r, wall / 2, 0.13, 0.137, wall, "trim")
                bays = max(2, round(2 * w / 1.24))
                pitch = (2 * w - 0.32) / bays
                for j in range(bays):
                    u = (j - (bays - 1) / 2) * pitch
                    ww = pitch * (0.78 if top else 0.61)
                    ht = 0.51 * wall
                    zz = 0.54 * wall
                    box(u, r + 0.02, zz, ww + 0.1, 0.066, ht + 0.12, "trim")
                    box(u, r + 0.062, zz, ww, 0.038, ht, "window")
                    for v in (-0.25, 0, 0.25):
                        box(u + v * ww, r + 0.093, zz, 0.037, 0.041, ht + 0.018, "trim")
                    box(u, r + 0.09, zz + 0.1 * ht, ww + 0.02, 0.04, 0.033, "trim")
                    box(
                        u,
                        r + 0.08,
                        zz - ht / 2 - 0.035,
                        min(ww + 0.18, pitch - 0.018),
                        0.19,
                        0.069,
                        "wood",
                    )
                    for v in (-0.31, 0.31):
                        box(
                            u + v * pitch,
                            r + 0.16,
                            wall - 0.012,
                            0.105,
                            0.5,
                            0.11,
                            "wood",
                        )
                if main and top:
                    for H in (0.4, 0.69):
                        box(0, r + 0.39, H, 2 * w + 0.92, 0.082, 0.074, "red")
                    m = ceil((w + 0.39) * 5)
                    for j in range(m):
                        u = (2 * j / m - 1) * (w + 0.39)
                        box(u, r + 0.39, 0.51, 0.068, 0.068, 0.53, "red")
                        if j % 3 == 0:
                            timber.ball(P(u, r + 0.39, z + 0.8), (0.059,) * 3, "gold")
                if side < 2:
                    ink([P(-w, r, z), P(w, r, z), P(w, r, e)], pen, pen + 2, 0.023)
                    if side == 0:
                        ink([P(-w, r, z), P(-w, r, e)], pen, pen + 2, 0.022)

                # Each slope is a closed shell with a swept eave and radial hip.
                def surf(u, t, dz=0):
                    return P(
                        u,
                        R + (D - R) * t,
                        e
                        + h * (0.35 * t + 0.65 * t * t)
                        + lift * (abs(u) / W) ** 5 * (1 - t)
                        + dz,
                    )

                def shell(point, nu, nv, thickness):
                    verts = [
                        point(2 * i / nu - 1, j / nv, dz)
                        for dz in (0, -thickness)
                        for j in range(nv + 1)
                        for i in range(nu + 1)
                    ]
                    stride = nu + 1
                    cnt = stride * (nv + 1)
                    fs = []
                    for i in range(nu):
                        for j in range(nv):
                            k = j * stride + i
                            face = (k, k + 1, k + stride + 1, k + stride)
                            fs.extend([face, tuple(v + cnt for v in reversed(face))])
                    rim = (
                        list(range(nu))
                        + [nu + j * stride for j in range(nv)]
                        + [cnt - 1 - i for i in range(nu)]
                        + [(nv - j) * stride for j in range(nv)]
                    )
                    fs.extend(
                        (i, i + cnt, j + cnt, j) for i, j in zip(rim, rim[1:] + rim[:1])
                    )
                    return verts, fs

                def panel(q, t, dz):
                    return surf(q * (W + (max(0.015, L) - W) * t), t, dz)

                roof.poly(*shell(panel, 16, 5, 0.15 if main else 0.115), "tile")

                def rim(dz):
                    return [panel(i / 8, 0, dz) for i in range(-8, 9)]

                chain(tiles, rim(-0.128), 0.053, "plaster")
                chain(tiles, rim(-0.06), 0.047, "trim")
                hip = [panel(1, i / 6, 0.057) for i in range(7)]
                chain(tiles, hip, 0.086 if main else 0.067, "tile2", 8)
                tiles.ball(hip[0], (0.109,) * 3, "gold")
                if side < 2:
                    ink(rim(0.01), pen + 1, pen + 4, 0.039)
                    ink(rim(-0.14), pen + 2, pen + 4, 0.017)
                    ink(hip, pen + 2, pen + 4, 0.024)
                    if side == 0:
                        ink(
                            [panel(-1, i / 6, 0.05) for i in range(7)],
                            pen + 2,
                            pen + 4,
                            0.024,
                        )
                num = ceil(2 * W / 0.186)
                for i in range(num):
                    u = (2 * (i + 0.5) / num - 1) * W
                    reach = min(1, (W - abs(u)) / (W - L))
                    n = max(1, ceil(5 * reach))
                    pts = [surf(u, reach * j / n, 0.021) for j in range(n + 1)]
                    chain(tiles, pts, 0.038 if main else 0.032, "tile2", 5)
                # Projecting triangular chidori-hafu.
                if main and (
                    tier in (0, 2) and side in (0, 2) or tier == 1 and side in (1, 3)
                ):
                    g = 1.56 if tier == 0 else 1.22

                    def ped(q, t, dz):
                        return P(
                            q * g,
                            R + 0.12 - t * (R - D + 0.23),
                            e + 0.14 + g * 0.65 * (1 - abs(q)) ** 1.5 + 0.19 * t + dz,
                        )

                    tiles.poly(*shell(ped, 16, 1, 0.14), "tile")
                    pts = [ped(i / 8, 0, -0.095) for i in range(-8, 9)]
                    chain(tiles, pts, 0.065, "plaster")
                    chain(
                        tiles,
                        [ped(i / 8, 0, 0.015) for i in range(-8, 9)],
                        0.048,
                        "tile2",
                    )
                    for j in range(-7, 8):
                        ht = g * 0.65 * (1 - abs(j / 8)) ** 1.5
                        box(
                            j * g / 8,
                            R - 0.02,
                            wall + ht * 0.5,
                            g / 8 - 0.001,
                            0.11,
                            ht + 0.05,
                            "plaster",
                        )
                    box(0, R + 0.054, wall + 0.38, 0.108, 0.09, 0.78, "trim")
                    tiles.ball(P(0, R + 0.16, e + 0.58), (0.142, 0.065, 0.142), "gold")
                    chain(tiles, [ped(0, 0, 0.055), ped(0, 1, 0.055)], 0.091, "tile2")
                    if side < 2:
                        ink(pts, pen + 2, pen + 4, 0.026)
            if top:
                apex = e + h
                tiles.box((x, y, apex + 0.076), (U * 2 + 0.32, 0.26, 0.23), "tile")
                chain(
                    tiles,
                    [(x - U - 0.2, y, apex + 0.195), (x + U + 0.2, y, apex + 0.195)],
                    0.079,
                    "tile2",
                )
                ink(
                    [(x - U - 0.2, y, apex + 0.185), (x + U + 0.2, y, apex + 0.185)],
                    pen + 3,
                    pen + 5,
                    0.035,
                )
                for k in (-1, 1):
                    tiles.ball(
                        (x + k * (U + 0.12), y, apex + 0.14), (0.126,) * 3, "gold"
                    )
                    if main:
                        fish = Batch()
                        shachi(fish, x + k * U, y, apex + 0.227, k)
                        fish.finish(
                            f"Shachi | {k}",
                            (x + k * U, y, apex + 0.227),
                            116,
                            126,
                            "grow",
                        )
            mass.finish(label + " • hall", (x, y, z), onset, onset + 3)
            roof.finish(label + " • hip", (x, y, e - 0.15), onset + 3, onset + 5)
            timber.finish(label + " • lattice", (x, y, z), detail, detail + 11)
            tiles.finish(label + " • kawara", (x, y, e - 0.15), detail + 3, detail + 15)


build_tenshu()

group("05 Sakura")


def spring_garden():
    # The scale of each grove is chosen to frame a different section of the moat.
    rng = random.Random(3377)
    rand, pick = rng.uniform, rng.choice

    def polar(a, r, h):
        return Vector((cos(a) * r, sin(a) * r, h))

    cherries = [
        (-12.6, -13.0, 1.30),
        (-6.6, -13.3, 0.96),
        (6.6, -13.2, 1.02),
        (12.2, -13.4, 1.34),
        (-15.3, -5.4, 1.20),
        (-15, 1.3, 1.46),
        (-15.6, 8.8, 1.25),
        (15.2, -6.1, 1.37),
        (15.3, 0.8, 1.24),
        (15, 7.5, 1.4),
        (-6.32, -1.7, 0.87),
        (6.4, -1.3, 0.89),
        (-9.5, 13.6, 1.25),
        (8.5, 13.2, 1.13),
    ]
    ground = Batch()

    def bank(p, s):
        for i in range(13):
            a = rand(0, tau)
            q = p + polar(a, s * rand(0.42, 1.12), -0.045)
            if abs(p.x) > 14:
                q.x = copysign(max(14.54, abs(q.x)), p.x)
            elif abs(p.y) > 12:
                q.y = copysign(max(12.54, abs(q.y)), p.y)
            v = s * rand(0.13, 0.53)
            ground.ball(
                q,
                (v, v * 0.88, v * rand(0.42, 0.91)),
                pick(["moss", "grass", "pine2", "stone2"]),
                7,
                4,
            )
            for j in range(5):
                f = q + polar(rand(0, tau), v * 0.89, 0.02)
                ground.rod(
                    f,
                    f + polar(rand(0, tau), 0.16, rand(0.16, 0.39)),
                    0.032,
                    0.002,
                    "moss",
                    4,
                )

    for index, (x, y, s) in enumerate(cherries, 1):
        root = Vector((x, y, 0.98))
        bank(root, s)
        wood, flower = Batch(), Batch()
        phase = rand(0, tau)
        for j in range(6):
            wood.rod(
                root + Vector((0, 0, 0.36 * s)),
                root + polar(j * tau / 6, 0.54 * s, 0),
                0.15 * s,
                0.02 * s,
                "bark",
                7,
            )
        stem = [root]
        for j in range(4):
            q = stem[-1] + polar(phase + 2 * j, rand(0.12, 0.26) * s, 0.52 * s)
            wood.rod(
                stem[-1], q, (0.196 - 0.025 * j) * s, (0.16 - 0.025 * j) * s, "bark", 9
            )
            wood.ball(q, ((0.16 - 0.025 * j) * s,) * 3, "bark", 7, 4)
            stem.append(q)
        for j in range(8):
            # Alternating reaches keep the outer canopy broad and nearly horizontal.
            a = phase + j * 2.4
            p = stem[2 + j // 3]
            elbow = p + s * polar(a, rand(0.32, 0.69), rand(0.44, 0.79))
            fork = elbow + s * polar(
                a + rand(-0.5, 0.5),
                rand(0.39, 0.84) if j < 6 else 0.13,
                rand(0.16, 0.47),
            )
            wood.rod(p, elbow, 0.111 * s, 0.075 * s, "bark", 7)
            wood.rod(elbow, fork, 0.082 * s, 0.047 * s, "bark", 7)
            for k in range(3):
                d = a + 1.18 * (k - 1)
                tip = fork + s * polar(d, rand(0.33, 0.78), rand(0.33, 0.9))
                wood.rod(fork, tip, 0.051 * s, 0.013 * s, "bark", 6)
                for sign in [-1, 1]:
                    wood.rod(
                        fork.lerp(tip, 0.59),
                        tip + s * polar(d + sign * 1.8, 0.33, 0.17),
                        0.024 * s,
                        0.006 * s,
                        "bark",
                        5,
                    )
                # Rose shadow cushions, pale scallops and small broken tips.
                v = rand(0.41, 0.64) * s
                flower.ball(tip, (v, v * 0.94, v * 0.71), pick(["pink", "pink2"]), 7, 4)
                for l in range(6):
                    angle = l * tau / 6 + k
                    point = tip + v * polar(angle, rand(0.45, 1), rand(-0.29, 0.59))
                    r = v * rand(0.37, 0.69)
                    tone = (
                        pick(["pink", "pink2", "pink3"]) if point.z > tip.z else "pink2"
                    )
                    flower.ball(point, (r, r * 0.85, r * 0.8), tone, 6, 3)
                    for _ in range(3):
                        p0 = point + polar(
                            rand(0, tau), r * rand(0.61, 0.78), r * rand(-0.12, 0.32)
                        )
                        f = rand(0.045, 0.105) * s
                        flower.ball(p0, (f, f, 0.79 * f), pick(["pink", "pink3"]), 4, 2)
        tree = wood.finish(
            f"Cherry {index:02d}", root, 91 + index % 9, 120 + index % 6, "grow"
        )
        tree["species"] = "Prunus serrulata"
        t = round(135 + 41 * (x + 16) / 32)
        flower.finish(
            f"Blossoms {index:02d}", root + Vector((0, 0, 2.46 * s)), t, t + 11, "pop"
        )
    # Windswept niwaki, with a crooked leader and layered pads of needles.
    for i, (x, y, s) in enumerate(
        [
            (-6.5, 3.2, 1.07),
            (6.5, 3.1, 0.94),
            (-15, -9.8, 0.95),
            (15, -10.1, 0.93),
            (-15.4, 5, 0.97),
            (15.8, 4.4, 1.04),
            (-15.2, 13, 1.20),
            (14.9, 12.5, 0.97),
            (-5, 13.6, 1.21),
            (3.4, 13.4, 0.92),
            (-18.6, -1, 1.5),
            (18.4, -3, 1.15),
        ],
        1,
    ):
        base = Vector((x, y, 0.98))
        bank(base, s)
        pine = Batch()
        p = base
        for j in range(7):
            a = 0.8 * i + 2.54 * j
            q = p + s * polar(a, 0.23, 0.93 if j == 0 else 0.42)
            pine.rod(p, q, (0.17 - 0.02 * j) * s, (0.148 - 0.02 * j) * s, "bark", 8)
            l = (1.15 - 0.15 * j) * s
            tip = q + polar(a, l, 0.44 * s)
            pine.rod(q, tip, 0.062 * s, 0.02 * s, "bark", 6)
            for k in range(8):
                r = rand(0.35, 0.59) * (0.89 * s + 0.27 * l)
                pt = tip + polar(2.4 * k, 0.092 * k * s, -0.034 * k * s)
                pine.ball(
                    pt, (r, 0.9 * r, 0.57 * r), "pine" if k > 2 else "pine2", 8, 4
                )
            p = q
        pine.finish(f"Black pine {i:02d}", base, 94 + i, 124, "grow")
    ground.finish("Moss gardens", (0, 0, 0.98), 102, 126)

    # Animate individual tumbling petals in one mesh using absolute shape keys.
    petals = Batch()
    paths = []
    for x, y, s in cherries[:10]:
        for _ in range(47):
            p = Vector((x, y, 0.99)) + s * polar(
                rand(0, tau), rand(0.4, 1.9), rand(2.15, 3.3)
            )
            if y < -12:
                dest = Vector(
                    (
                        max(-13.7, min(13.3, x + rand(-3.65, 3.65))),
                        rand(-11.62, -8.5),
                        0.036,
                    )
                )
            else:
                dest = Vector(
                    (copysign(rand(10.4, 13.6), x), y + rand(-3.5, 3.5), 0.036)
                )
            paths.append(
                (
                    p,
                    dest,
                    rand(191, 218),
                    rand(31, 48),
                    rand(0, tau),
                    rand(0.065, 0.118),
                )
            )

    def petal_vertices(path, frame):
        p, q, t, span, a, r = path
        u = max(0, min(1, (frame - t) / span))
        c = p.lerp(q, u) + polar(
            a + u * 9, 0.57 * sin(pi * u), 0.29 * sin(u * 4 * pi) * sin(pi * u)
        )
        c.x += max(0, frame - t - span) * 0.014
        angle = a + u * 6
        lean = 2.3 * sin(a + u * 11) * (1 - u)
        s = r * min(1, 0.04 + u * 14)
        e = polar(angle, s, 0)
        w = polar(angle + pi / 2, 0.65 * s * cos(lean), 0.65 * s * sin(lean))
        return [
            c - e,
            c - 0.3 * e - w,
            c + 0.74 * e - 0.82 * w,
            c + e,
            c + 0.74 * e + 0.82 * w,
            c - 0.3 * e + w,
        ]

    for path in paths:
        petals.poly(
            petal_vertices(path, 181), [(0, 1, 2, 3, 4, 5)], pick(["pink", "pink3"])
        )
    swarm = petals.finish("Falling petals", mode="none")
    for field in ["hide_render", "hide_viewport"]:
        for f, hidden in [(190, True), (191, False)]:
            setattr(swarm, field, hidden)
            swarm.keyframe_insert(field, frame=f)
    swarm.shape_key_add(name="Basis")
    keys = swarm.data.shape_keys
    keys.use_relative = False
    for f in range(184, 242, 3):
        pose = swarm.shape_key_add(name=f"Drift {f}", from_mix=False)
        pose.interpolation = "KEY_LINEAR"
        pose.data.foreach_set(
            "co", [c for path in paths for v in petal_vertices(path, f) for c in v]
        )
    keys.eval_time = 0
    keys.keyframe_insert("eval_time", frame=181)
    keys.eval_time = keys.key_blocks[-1].frame
    keys.keyframe_insert("eval_time", frame=241)
    from bpy_extras import anim_utils

    ad = keys.animation_data
    for fc in anim_utils.action_get_channelbag_for_slot(
        ad.action, ad.action_slot
    ).fcurves:
        for point in fc.keyframe_points:
            point.interpolation = "LINEAR"


spring_garden()

group("06 • Light and lens")
world = bpy.data.worlds.new("Indigo hour")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
keys(
    bg.inputs[0],
    "default_value",
    (185, (0.57, 0.71, 0.94, 1)),
    (228, (0.095, 0.17, 0.39, 1)),
)
keys(bg.inputs[1], "default_value", (185, 0.72), (228, 0.42))


def light(name, kind, position, color, day, night, radius):
    data = bpy.data.lights.new(name, kind)
    o = obj(name, data, position)
    data.color = color
    if kind == "SUN":
        data.angle = radius
        o.rotation_euler = Vector(position).to_track_quat("Z", "Y").to_euler()
    else:
        data.shadow_soft_size = radius
    keys(data, "energy", (187, day), (227, night))
    return data


light("Late sun", "SUN", (-10, -9, 16), (1, 0.80, 0.61), 3.6, 0, 0.16)
light("Rim", "SUN", (4, 9, 8), (0.48, 0.68, 1), 0.7, 1.55, 0.24)
light("Skylight", "SUN", (6, -10, 14), (0.46, 0.59, 1), 0, 0.58, 0.4)
for side in [-1, 1]:
    for x, y, z in [
        (1.52, -12.5, 2.55),
        (1.52, -14.6, 2.55),
        (1.52, -16.7, 2.55),
        (3.38, -12.65, 2.03),
        (2.9, -7.5, 2.03),
        (9.1, -2.2, 2.03),
        (1.3, -7, 3.9),
        (7.8, -8.1, 3.9),
        (3, -2.6, 6),
        (2, -1.7, 10),
    ]:
        light(
            f"Lantern {side * x} {y}",
            "POINT",
            (side * x, y, z),
            (1, 0.29, 0.063),
            0,
            95 if z < 4 else 165,
            0.55,
        )
cam = bpy.data.cameras.new("Axonometric")
scene.camera = obj("Spring • Act I–IV", cam, (18, -44, 30.65))
scene.camera.rotation_euler = Vector((-18, 44, -26)).to_track_quat("-Z", "Y").to_euler()
cam.type = "ORTHO"
cam.ortho_scale = 47
tree = bpy.data.node_groups.new("Lamplight", "CompositorNodeTree")
for direction in ("INPUT", "OUTPUT"):
    tree.interface.new_socket("Image", in_out=direction, socket_type="NodeSocketColor")
a = tree.nodes.new("NodeGroupInput")
g = tree.nodes.new("CompositorNodeGlare")
out = tree.nodes.new("NodeGroupOutput")
a.location = (-250, 0)
out.location = (300, 0)
for k, v in [
    ("Type", "Bloom"),
    ("Quality", "High"),
    ("Threshold", 1.4),
    ("Strength", 0.36),
]:
    g.inputs[k].default_value = v
tree.links.new(a.outputs[0], g.inputs[0])
tree.links.new(g.outputs[0], out.inputs[0])
scene.compositor_effects.new("Lamplight").node_group = tree

scene.frame_set(188)


def fit_joints():
    """Seat nearly coplanar trim into its support, keeping each small part rigid."""
    from mathutils.bvhtree import BVHTree

    bpy.context.view_layer.update()
    points, triangles, parts = [], [], []
    for o, starts in component_ranges:
        if o.hide_render:
            continue
        mesh = o.data
        matrix = o.matrix_world
        offset = len(points)
        points.extend(matrix @ v.co for v in mesh.vertices)
        for start, end in zip(starts, starts[1:]):
            parts.extend([(o, start, end, offset)] * (end - start))
        triangles.extend(
            tuple(offset + i for i in t.vertices) for t in mesh.loop_triangles
        )
    rng = random.Random(542)
    active = range(len(triangles))
    for iteration in range(6):
        tree = BVHTree.FromPolygons(points, triangles, all_triangles=True)
        moved = set()
        for i in active:
            indices = triangles[i]
            a, b, c = (points[j] for j in indices)
            normal = (b - a).cross(c - a).normalized()
            centre = (a + b + c) / 3
            for sample in (
                centre,
                centre.lerp(a, 0.6),
                centre.lerp(b, 0.6),
                centre.lerp(c, 0.6),
            ):
                for _, n, j, _ in tree.find_nearest_range(sample, 0.000025):
                    if i == j or n.dot(normal) < 0.998:
                        continue
                    other = triangles[j]
                    if parts[indices[0]] == parts[other[0]]:
                        continue
                    moved.add(
                        min(
                            (parts[indices[0]], parts[other[0]]),
                            key=lambda p: p[2] - p[1],
                        )
                    )
        if not moved:
            break
        for o, start, end, offset in sorted(moved, key=lambda p: (p[3], p[1])):
            delta = Vector(tuple(rng.uniform(-0.0008, 0.0008) for _ in range(3)))
            for k in range(start, end):
                o.data.vertices[k].co += delta
                points[offset + k] += delta
        active = [i for i, t in enumerate(triangles) if parts[t[0]] in moved]
    for o, _ in component_ranges:
        o.data.update()


fit_joints()
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.region_3d.view_perspective = "CAMERA"
            space.region_3d.view_camera_zoom = 8
            space.overlay.show_overlays = False
            space.shading.type = "MATERIAL"
            space.shading.use_scene_world = True
            space.shading.use_scene_lights = True
previous_versions = bpy.context.preferences.filepaths.save_version
bpy.context.preferences.filepaths.save_version = 0
path = Path(__file__).resolve().with_name("castle.blend")
try:
    if bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True) != {"FINISHED"}:
        raise RuntimeError("Save failed")
finally:
    bpy.context.preferences.filepaths.save_version = previous_versions
print(
    "@@JSON@@"
    + json.dumps(
        dict(
            ok=True,
            saved=str(path),
            device=device,
            objects=len(scene.objects),
            cherries=sum("species" in o for o in scene.objects),
        )
    )
)

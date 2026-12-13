from pathlib import Path
import hashlib, base64
import trimesh as t, numpy as np, json, itertools
from manifold3d import CrossSection

root = Path(__file__).resolve().parent


def prism(points, w):
    m = CrossSection([points]).extrude(w).to_mesh()
    return t.Trimesh(m.vert_properties[:, :3], m.tri_verts).apply_transform(
        [[1, 0, 0, 0], [0, 0, -1, w / 2], [0, 1, 0, 0], [0, 0, 0, 1]]
    )


def box(x, y, a, b, u=0, v=0):
    return t.creation.box([x, y, b - a]).apply_translation([u, v, (a + b) / 2])


def cyl(r, a, b, x, y):
    return t.creation.cylinder(r, b - a, sections=64).apply_translation(
        [x, y, (a + b) / 2]
    )


def pair(m):
    return [m, m.copy().apply_scale([-1, 1, 1])]


U = t.boolean.union
D = t.boolean.difference
I = t.boolean.intersection
# Match the tracked master by content, independent of its historical filename.
digest = "e5f54b937fdecda5719a16b1bd27b2ff65f4152e0eac3997508af70d784674f4"
source = next(
    (
        p
        for p in (root.parent / "exports").glob("*/guard*.stl")
        if hashlib.sha256(p.read_bytes()).hexdigest() == digest
    ),
    None,
)
if source is None:
    raise FileNotFoundError("Missing engraved guard master: " + digest)
guard = t.load(source)
out = root / "dist"
(out / "models").mkdir(parents=True, exist_ok=True)
# Cut at the flat face, filling the engraving only on the first pour.
blank = U([guard, box(42, 6, 30, 31, 0, -15.5)])
pads = [box(5, 18, -32, -23.5, x, y) for x in [-13.5, 13.5] for y in [-23, 23]]
base = U(
    [
        box(93, 114, -37, -31.5),
        *pads,
        *[box(3, 106, -32, -27, x) for x in [-43.85, 43.85]],
        *[box(28, 2.5, -32, -27, x, y) for x in [-28, 28] for y in [-53.1, 53.1]],
    ]
)


def cavity(a, b):
    return D([box(76, 95, a, b), box(9, 9, a - 1, b + 1, 36, 45.5)])


main = D([cavity(-31.5, 31), blank, *pads])
# Silicone cap with replicated relief and two short overflow paths.
vents = [cyl(3, 30, 46, 0, y) for y in [-30, 30]]
top = D(
    [
        U([cavity(31, 38), box(42, 6, 30.15, 31.2, 0, -15.5)]),
        guard,
        *vents,
        *[box(2, 10, 30.9, 31.35, 0, y) for y in [-25.5, 25.5]],
    ]
)
# Symmetric ramp shoulders and elastic lid hooks. XZ profiles, Y extrusion.
boss = prism([(41.5, 12), (43.6, 12), (43.6, 13), (42, 16), (41.5, 16)], 16)
shell = U([D([box(84, 103, -31.5, 38), cavity(-33, 39)]), *pair(boss)])
hook = prism(
    [
        (42.6, 11.85),
        (44.2, 8.65),
        (44.2, 6),
        (49, 6),
        (49, 8.4),
        (46.2, 9.4),
        (46.2, 42),
        (44.2, 42),
        (44.2, 11.85),
    ],
    18,
)
lid = D(
    [
        U(
            [
                box(92.4, 106, 38, 44),
                *pair(hook),
                *[box(50, 2, 32, 44, 0, y) for y in [-52.9, 52.9]],
                *[box(2, 10, 32, 44, x, y) for x in [-43.4, 43.4] for y in [-32, 32]],
            ]
        ),
        *[cyl(4, 37, 46, 0, y) for y in [-30, 30]],
    ]
)


# Front/rear clips. Rotate the XZ profile onto YZ, reversing the insertion direction.
def bottom(profile, width):
    part = (
        prism(profile, width).apply_scale([1, 1, -1]).apply_translation([9.5, 0, 6.5])
    )
    return [
        part.copy().apply_transform(t.transformations.rotation_matrix(a, [0, 0, 1]))
        for a in [np.pi / 2, -np.pi / 2]
    ]


shoulders = bottom([(41.5, 12), (43.6, 12), (43.6, 13), (42, 16), (41.5, 16)], 20)
arms = bottom(
    [
        (42.6, 11.85),
        (44.2, 8.65),
        (44.2, 6),
        (49, 6),
        (49, 8.4),
        (46.6, 9.4),
        (46.6, 42),
        (44.2, 42),
        (44.2, 11.85),
    ],
    22,
)
shell = U([shell, *shoulders])


# Closed groove on the 4 mm wall landing, centerline 80 x 99.
def track(r, a, b):
    return U(
        [
            box(76 + 2 * r, 95, a, b),
            box(76, 95 + 2 * r, a, b),
            *[cyl(r, a, b, x, y) for x in [-38, 38] for y in [-47.5, 47.5]],
        ]
    )


groove = D([track(3.25, -32.95, -31), track(0.75, -34, -30)])
base = D([U([base, *arms]), groove])
parts = dict(base=base, shell=shell, main=main, guard=guard, top=top, lid=lid)
for k, m in parts.items():
    file = out / "models" / f"{k}.stl"
    m.export(file)
    check = t.load(file)
    print(
        k,
        round(m.volume / 1000, 2),
        check.is_volume,
        len(
            t.boolean.Manifold(
                mesh=t.boolean.Mesh(
                    vert_properties=check.vertices.astype("float32"),
                    tri_verts=check.faces.astype("uint32"),
                )
            ).decompose()
        ),
    )
    assert (
        check.is_volume
        and len(
            t.boolean.Manifold(
                mesh=t.boolean.Mesh(
                    vert_properties=check.vertices.astype("float32"),
                    tri_verts=check.faces.astype("uint32"),
                )
            ).decompose()
        )
        == 1
    )
for a, b in itertools.combinations(parts, 2):
    v = abs(I([parts[a], parts[b]]).volume)
    assert v < 0.001, (a, b, v)
for p in pads:
    assert abs(I([p.copy().apply_translation([0, 0, 0.1]), guard]).volume - 9) < 0.002
# Verify each overflow route from the face edge into the vertical outlet.
for side in (-1, 1):
    channel = U(
        [
            box(1.8, 9.3, 31.01, 31.34, 0, side * 25.25),
            cyl(2.9, 31.02, 45, 0, side * 30),
        ]
    )
    for solid in (top, lid):
        assert abs(I([solid, channel]).volume) < 0.001
print("closed fit and overflow paths OK")


# Vertical sweep. Below the shoulder move the two hook ends outwards.
# Model the free arm as a straight chord from its root to the hook.
def flex(h):
    return min(1.2, max(0, (h - 0.12) * 40), max(0, (7.75 - h) * 0.5))


for h in np.unique(np.r_[np.arange(0, 12, 0.05), 0.15, 0.17, 5.35, 7.75, 25, 60]):
    probe = lid.copy()
    x, y, z = probe.vertices.T
    x[:] += (
        np.sign(x)
        * ((abs(y) < 10) & (abs(x) > 42))
        * np.clip((38 - z) / 26, 0, 1)
        * flex(h)
    )
    z[:] += h
    v = abs(I([probe, shell]).volume)
    assert v < 0.001, (h, v)
    lower = base.copy()
    x, y, z = lower.vertices.T
    y[:] += (
        np.sign(y)
        * ((abs(x) < 12) & (abs(y) > 52))
        * np.clip((z + 31.5) / 26, 0, 1)
        * flex(h)
    )
    z[:] -= h
    v = abs(I([lower, shell]).volume)
    assert v < 0.001, ("bottom", h, v)
print("both snap sweeps OK")
identity = dict(position=[0] * 3, rotation=[0] * 3)
frames = [
    dict(
        id="world",
        label="总装",
        parentFrameId=None,
        kind="fixed",
        localTransform=identity,
    )
]
items = []
for k, name, color, d in zip(
    parts,
    [
        "底座 · 前后双扣",
        "外框 · 四面锁肩",
        "整体硅胶主模",
        "围挡卡 · 阴刻母模",
        "字面硅胶盖",
        "竖压自锁盖",
    ],
    ["#db9942", "#427494", "#6ed3bd", "#ffab48", "#91e1cc", "#f07b40"],
    [-165, -110, 0, 75, 112, 160],
):
    frame = "lift-" + k
    frames.append(
        dict(
            id=frame,
            label=name,
            parentFrameId="world",
            kind="prismatic",
            axis=[0, 0, 1],
            range=[-180, 200],
            defaultValue=0,
            localTransform=identity,
        )
    )
    items.append(
        dict(
            id=k,
            name=name,
            source=dict(kind="external", file="build.py"),
            file="models/" + k + ".stl",
            geometrySpace="local",
            groupId="tool",
            color=color,
            instances=[
                dict(
                    id=k + "-part",
                    name=name,
                    parentFrameId=frame,
                    localTransform=identity,
                    explosion=[0, 0, d],
                )
            ],
        )
    )
stages = []
for key, name, h in [
    ("base", "底座对位", 35),
    ("ramp", "底扣张开", 3),
    ("click", "底扣锁定", 0),
]:
    stages.append(
        dict(
            id=key,
            label=name,
            values={
                "lift-shell": 0,
                "lift-top": 35,
                "lift-lid": 77,
                "lift-main": 0,
                "lift-guard": 0,
                "lift-base": -h,
            },
        )
    )
for key, name, s, g, l in [
    ("start", "① 字面朝上", 0, 35, 77),
    ("seat", "② 放好硅胶盖", 0, 0, 42),
    ("press", "③ 卡臂导入", 0, 0, 8),
    ("flex", "④ 越过锁肩", 0, 0, 2),
    ("lock", "⑤ 回扣锁定", 0, 0, 0),
    ("inside", "查看主模与底托", -118, 43, 90),
]:
    stages.append(
        dict(
            id=key,
            label=name,
            values={
                "lift-shell": s,
                "lift-top": g,
                "lift-lid": l,
                "lift-main": 0,
                "lift-guard": 0,
                "lift-base": -160 if s else 0,
            },
        )
    )
stages.append(
    dict(
        id="seal", label="底座密封槽", values={**stages[0]["values"], "lift-base": -160}
    )
)
manifest = dict(
    schemaVersion=1,
    title="围挡卡  /  硅胶翻模",
    ui=dict(showGroups=False, showSearch=False),
    assembly=dict(
        coordinateSystem=dict(units="mm", handedness="right", up="z"),
        rootFrameId="world",
        frames=frames,
    ),
    groups=[dict(id="tool", label="翻模工装")],
    parts=items,
    stages=stages,
    playback=dict(
        sequence=[s["id"] for s in [s for s in stages[:8] if s["id"] != "start"]],
        secondsPerTransition=1.45,
        loop=False,
    ),
    views=[
        dict(id="all", label="斜视", direction=[1.25, -1, 1]),
        dict(
            id="hook",
            label="锁扣侧",
            direction=[1, -0.2, 0.1],
            focusInstanceIds=["lid-part"],
        ),
        dict(
            id="letter",
            label="字面",
            direction=[0, -0.15, 1],
            focusInstanceIds=["guard-part"],
        ),
    ],
    motionAdapterModule="./flex.mjs",
)
(out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
# Bundle the review as a self-contained file. No browser network dependencies.
shared = root.parent / "preview/assembly"
modules = {p.name: p for p in root.glob("*.mjs")}
for name in [
    "axis-view-helper",
    "connected-islands",
    "floating-panels",
    "manifest-core",
]:
    modules[name + ".mjs"] = shared / (name + ".mjs")
modules["three"] = shared / "vendor/three.module.js"
for kind, name in [("controls", "OrbitControls"), ("loaders", "STLLoader")]:
    modules[f"three/addons/{kind}/{name}.js"] = shared / "vendor" / (name + ".js")


def encode(data):
    return base64.b64encode(data).decode()


imports = {}
for key, path in modules.items():
    js = path.read_text().replace('from "./', 'from "')
    imports[key] = "data:text/javascript;base64," + encode(js.encode())
assets = [
    "<style>" + (root / "styles.css").read_text() + "</style>",
    "<!-- " + (shared / "vendor/LICENSE.txt").read_text() + " -->",
    '<script type="importmap">' + json.dumps({"imports": imports}) + "</script>",
    '<script id="data" type="application/json">' + json.dumps(manifest) + "</script>",
]
for item in items:
    f = item["file"]
    assets.append(
        f'<script type="application/octet-stream" id="{f}">'
        + encode((out / f).read_bytes())
        + "</script>"
    )
assets.append('<script type="module">import "app.mjs";</script>')
(out / "index.html").write_text(
    (root / "index.html").read_text().replace("<!-- assets -->", "\n".join(assets))
)

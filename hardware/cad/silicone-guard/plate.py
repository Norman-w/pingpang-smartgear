"""Build one plate for the existing master. No printer communication."""

from pathlib import Path
import subprocess, tempfile, json, zipfile
import trimesh

root = Path(__file__).resolve().parent
out = root / "dist"
studio = Path("/Applications/BambuStudio.app/Contents")
profiles = studio / "Resources/profiles/BBL"


def profile(kind, name):
    p = profiles / kind / (name + ".json")
    if not p.exists():
        p = next((profiles / kind).rglob(name + ".json"))
    raw = json.loads(p.read_text())
    result = {}
    if "inherits" in raw:
        result.update(profile(kind, raw.pop("inherits")))
    for sub in raw.pop("include", []):
        result.update(profile(kind, sub))
    result.update(raw)
    return result


machine = profile("machine", "Bambu Lab X1 Carbon 0.6 nozzle")
material = profile("filament", "Generic PETG HF @BBL X1 0.6 nozzle")
process = profile("process", "0.24mm Standard @BBL X1C 0.6 nozzle")
material.update(filament_colour=["#171717"])
overrides = dict(
    wall_loops="4",
    top_shell_layers="5",
    bottom_shell_layers="5",
    sparse_infill_density="25%",
    sparse_infill_pattern="gyroid",
    enable_support="1",
    support_type="normal(auto)",
    support_threshold_angle="30",
    support_top_z_distance="0.24",
    brim_type="no_brim",
    curr_bed_type="Textured PEI Plate",
    print_sequence="by layer",
)
process.update(overrides)
with tempfile.TemporaryDirectory() as folder:
    tmp = Path(folder)
    for key, preset in [
        ("machine", machine),
        ("material", material),
        ("process", process),
    ]:
        (tmp / (key + ".json")).write_text(json.dumps(preset))
    for k in ["shell", "base", "lid"]:
        m = trimesh.load(out / "models" / (k + ".stl"))
        if k == "lid":
            m.apply_scale([1, -1, -1])
        m.apply_translation(-m.bounds[0])
        m.export(tmp / (k + ".stl"))

    def run(args):
        proc = subprocess.run(
            [studio / "MacOS/BambuStudio", "--debug", "2", "--orient", "0", *args],
            cwd=tmp,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        if proc.returncode:
            raise RuntimeError(proc.stdout[-1800:])

    project = out / "Guard-Mold.3mf"
    sliced = out / "Guard-Mold.gcode.3mf"
    run(
        [
            "--load-settings",
            "machine.json;process.json",
            "--load-filaments",
            "material.json",
            "--arrange",
            "1",
            "--export-3mf",
            project,
            "shell.stl",
            "base.stl",
            "lid.stl",
        ]
    )
    # Studio only restores process overrides marked as different from the system preset.
    key = "Metadata/project_settings.config"
    with zipfile.ZipFile(project) as z:
        files = {n: z.read(n) for n in z.namelist()}
    cfg = json.loads(files[key])
    cfg["different_settings_to_system"] = [
        ";".join(sorted(set(overrides) - {"curr_bed_type", "print_sequence"})),
        "filament_colour",
        "",
    ]
    files[key] = json.dumps(cfg).encode()
    with zipfile.ZipFile(project, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    run(["--arrange", "0", "--slice", "1", "--export-3mf", sliced, project])
    with zipfile.ZipFile(sliced) as z:
        cfg = json.loads(z.read("Metadata/project_settings.config"))
        for k in [
            "printer_settings_id",
            "nozzle_diameter",
            "filament_settings_id",
            "filament_type",
            "curr_bed_type",
            "wall_loops",
            "enable_support",
            "layer_height",
        ]:
            print(k, cfg.get(k))
        data = z.read("Metadata/plate_1.gcode").decode()
        print(data[:500])
        assert cfg["nozzle_diameter"] == ["0.6"] and cfg["filament_type"] == ["PETG"]
        assert cfg["filament_settings_id"] == [material["name"]]
        assert cfg["curr_bed_type"] == "Textured PEI Plate"
        assert cfg["print_sequence"] == "by layer" and cfg["enable_support"] == "1"
        assert [p for p in z.namelist() if p.endswith(".gcode")] == [
            "Metadata/plate_1.gcode"
        ]
        plate = json.loads(z.read("Metadata/plate_1.json"))
        assert sorted(o["name"] for o in plate["bbox_objects"]) == [
            "base.stl",
            "lid.stl",
            "shell.stl",
        ]
        x, y, u, v = plate["bbox_all"]
        assert min(x, y) > 10 and max(u, v) < 246
        assert "<warning" not in z.read("Metadata/slice_info.config").decode()

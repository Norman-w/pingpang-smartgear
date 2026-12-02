"""Build and slice a two-tool X1C 0.6 mm hardened-steel nozzle plate."""
from pathlib import Path
import json, subprocess, zipfile, tempfile

HERE = Path(__file__).resolve().parent
OUT = HERE / "plate"
BAMBU = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
SEED = OUT / "seed.3mf"
EDITABLE = OUT / "guard-mold-tools-v10-X1C-0.6-hardened-PA6-CF-v8.3mf"
SLICED = OUT / "guard-mold-tools-v10-X1C-0.6-hardened-PA6-CF-v8.gcode.3mf"
TEMPLATE = HERE.parent / "print-packages/guard-mold-v9-HOLD-X1C-PETG/plate-01-upright-fasteners-9/guard-mold-v9-HOLD-plate-01-X1C-black-PETG.3mf"

def main():
    OUT.mkdir(exist_ok=True)
    stls = [HERE / "output/handle_wrench.stl", HERE / "output/pu_mixer.stl"]
    subprocess.run([
        BAMBU, "--datadir", "/tmp/tools-v10-bambu-data", "--arrange", "1",
        "--orient", "0",
        "--load-settings", "/Applications/BambuStudio.app/Contents/Resources/profiles/BBL/machine/Bambu Lab X1 Carbon 0.6 nozzle.json;/Applications/BambuStudio.app/Contents/Resources/profiles/BBL/process/0.30mm Standard @BBL X1C 0.6 nozzle.json",
        "--load-filaments", "/Applications/BambuStudio.app/Contents/Resources/profiles/BBL/filament/Bambu PA-CF @BBL X1C.json",
        "--export-3mf", str(SEED), *(str(p) for p in stls)
    ], check=True)
    with zipfile.ZipFile(SEED) as z:
        files = {n: z.read(n) for n in z.namelist()}
    cfg = json.loads(files["Metadata/project_settings.config"])
    cfg.update({
        "printer_model": "Bambu Lab X1 Carbon",
        "printer_variant": "0.6",
        "printer_settings_id": "Bambu Lab X1 Carbon 0.6 nozzle",
        "print_settings_id": "0.30mm Standard @BBL X1C 0.6 nozzle",
        "print_compatible_printers": ["Bambu Lab X1 Carbon 0.6 nozzle", "Bambu Lab X1 0.6 nozzle", "Bambu Lab P1S 0.6 nozzle", "Bambu Lab X1E 0.6 nozzle"],
        "upward_compatible_machine": ["Bambu Lab P1S 0.6 nozzle", "Bambu Lab P1P 0.6 nozzle", "Bambu Lab X1 0.6 nozzle", "Bambu Lab X1E 0.6 nozzle"],
        "filament_settings_id": ["Bambu PA-CF @BBL X1C"],
        "filament_type": ["PA-CF"],
        "filament_colour": ["#202020"],
        "nozzle_diameter": ["0.6"],
        "nozzle_type": ["hardened_steel"],
        "nozzle_volume_type": ["Standard"],
        "printable_area": ["0x0", "256x0", "256x256", "0x256"],
        "printable_height": "250",
        "layer_height": "0.30",
        "initial_layer_print_height": "0.30",
        "wall_loops": "5",
        "top_shell_layers": "5",
        "bottom_shell_layers": "5",
        "sparse_infill_density": "40%",
        "sparse_infill_pattern": "gyroid",
        "enable_support": "0",
        "brim_type": "outer_only",
        "brim_width": "5",
        "brim_object_gap": "0.15",
    })
    files["Metadata/project_settings.config"] = json.dumps(cfg, ensure_ascii=False).encode()
    with zipfile.ZipFile(EDITABLE, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    subprocess.run([
        BAMBU, "--datadir", "/tmp/tools-v10-slice-data", "--arrange", "0",
        "--orient", "0", "--slice", "0", "--mstpp", "1800",
        "--load-settings", "/Applications/BambuStudio.app/Contents/Resources/profiles/BBL/machine/Bambu Lab X1 Carbon 0.6 nozzle.json;/Applications/BambuStudio.app/Contents/Resources/profiles/BBL/process/0.30mm Standard @BBL X1C 0.6 nozzle.json",
        "--load-filaments", "/Applications/BambuStudio.app/Contents/Resources/profiles/BBL/filament/Bambu PA-CF @BBL X1C.json",
        "--export-3mf", str(SLICED), str(EDITABLE)
    ], check=True)
    print(EDITABLE)
    print(SLICED)

if __name__ == "__main__":
    main()

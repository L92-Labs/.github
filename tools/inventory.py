"""Record installed Node and locked Rust license declarations without executing packages."""
import json
from pathlib import Path

report = Path("../report")
items = set()


def record(package):
    license_id = package.get("license")
    if isinstance(license_id, dict):
        license_id = license_id.get("type")
    if not license_id and package.get("license_file"):
        license_id = "SEE LICENSE IN " + Path(package["license_file"]).name
    items.add((package["name"], package["version"], str(license_id or "UNKNOWN")))


if Path("node_modules").exists():
    # Only package roots, including nested npm installs and pnpm's virtual store.
    for path in Path("node_modules").rglob("package.json"):
        if path.is_symlink() or path.parent.is_symlink():
            continue
        parent = path.parent.parent
        if parent.name.startswith("@"):
            parent = parent.parent
        if parent.name == "node_modules" and path.parent.name != "node_modules":
            package = json.loads(path.read_text())
            if package.get("name") and package.get("version"):
                record(package)
    if not items:
        raise SystemExit("No installed packages found")
cargo = report / "cargo.json"
if cargo.exists():
    for package in json.loads(cargo.read_text())["packages"]:
        if package["source"]:
            record(package)
    cargo.unlink()
if not items and not (report / "THIRD_PARTY_NOTICES.txt").exists():
    raise SystemExit("No supported dependency inventory")
data = [dict(name=n, version=v, license=lic) for n, v, lic in sorted(items)]
(report / "licenses.json").write_text(json.dumps(data, indent=2) + "\n")
missing = [entry for entry in data if entry["license"] in ("UNKNOWN", "UNLICENSED")]
print(f"{len(items)} Node/Rust packages, {len(missing)} missing or unlicensed declarations.")
if missing:
    (report / "review.json").write_text(json.dumps(missing, indent=2) + "\n")
    print("::warning::Review missing or unlicensed declarations in review.json")

"""Unity Editor を開かずにプロジェクトのメタデータを検査する。"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
config = json.loads((root / ".github/project.json").read_text(encoding="utf-8"))
project = (root / config["unity_project_path"]).resolve()
relative = project.relative_to(root)
assets = project / "Assets"

if sys.argv[1:] == ["--path-only"]:
    print(f"project_path={relative.as_posix()}")
    sys.exit(0)

# テンプレート単体では Unity プロジェクトの作成前でも CI を実行できるようにする。
if relative == Path(".") and not any((project / name).exists() for name in ("Assets", "Packages", "ProjectSettings")):
    print("No Unity project in the template yet.")
    sys.exit(0)

errors = []
for name in ("Packages/manifest.json", "Packages/packages-lock.json"):
    try:
        json.loads((project / name).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        errors.append(f"{name}: {error}")

version_file = project / "ProjectSettings/ProjectVersion.txt"
if not version_file.is_file() or not re.search(r"^m_EditorVersion: \S+", version_file.read_text(), re.M):
    errors.append("ProjectSettings/ProjectVersion.txt must specify the Editor version.")

paths = subprocess.check_output(
    ["git", "ls-files", "-z", "--", (relative / "Assets").as_posix()], cwd=root
)
tracked = {root / os.fsdecode(path) for path in paths.split(b"\0") if path}
guids = {}
for path in sorted(tracked):
    if path.suffix == ".meta":
        text = path.read_text(encoding="utf-8-sig")
        if not re.search(r"^folderAsset: yes$", text, re.M) and path.with_suffix("") not in tracked:
            errors.append(f"Orphan metadata: {path.relative_to(root)}")
        guid = re.search(r"^guid: ([0-9a-f]{32})$", text, re.M)
        if not guid:
            errors.append(f"Missing or invalid GUID: {path.relative_to(root)}")
        elif guid[1] in guids:
            errors.append(f"Duplicate GUID: {path.relative_to(root)} and {guids[guid[1]].relative_to(root)}")
        else:
            guids[guid[1]] = path
        continue

    for item in (path, *path.parents):
        if item == assets:
            break
        meta = Path(str(item) + ".meta")
        if meta not in tracked:
            errors.append(f"Missing metadata: {meta.relative_to(root)}")

if errors:
    print("\n".join(sorted(set(errors))), file=sys.stderr)
    sys.exit(1)
print("Unity project metadata is valid.")

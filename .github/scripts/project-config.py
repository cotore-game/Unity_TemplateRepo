"""テンプレートの共通設定を読み込み、今回の実行で使うバージョンを決める。"""
import json
import os
import re
from pathlib import Path

root = Path(__file__).resolve().parents[2]
config = json.loads((root / ".github/project.json").read_text(encoding="utf-8"))
project = (root / config["unity_project_path"]).resolve()
project_path = project.relative_to(root).as_posix()


def read_field(file_name, key):
    path = project / "ProjectSettings" / file_name
    if not path.is_file():
        return ""
    match = re.search(rf"^[ \t]*{key}:[ \t]*([^\r\n]+)", path.read_text(encoding="utf-8-sig"), re.M)
    return match[1].strip().strip("\"'") if match else ""


def main():
    ref = os.environ["GITHUB_REF"]
    editor = os.environ.get("EDITOR_OVERRIDE", "").strip() or read_field("ProjectVersion.txt", "m_EditorVersion")
    if not re.fullmatch(r"\d+\.\d+\.\d+[abfp]\d+(?:c\d+)?", editor):
        raise SystemExit(f"Invalid Unity Editor version for {project_path}. Check ProjectVersion.txt or enter an override.")

    tag_build = os.environ.get("GITHUB_EVENT_NAME") == "push" and ref.startswith("refs/tags/")
    requested = ref.removeprefix("refs/tags/v") if tag_build else os.environ.get("VERSION_OVERRIDE", "").strip()
    if tag_build and not requested:
        raise SystemExit("The release tag must specify a version such as v1.2.3.")
    version = requested or read_field("ProjectSettings.asset", "bundleVersion")
    if version and not re.fullmatch(r"[0-9][0-9A-Za-z.+-]*", version):
        raise SystemExit("Use a version such as 1.2.3 or 1.2.3-beta.1.")
    if (requested or tag_build or os.environ.get("REQUIRE_RELEASE_VERSION") == "true") and not re.fullmatch(
        r"\d+\.\d+\.\d+(?:-[0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)?", version
    ):
        raise SystemExit("Use X.Y.Z or X.Y.Z-suffix for an explicit version or a release.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", config["app_exe_name"]):
        raise SystemExit("app_exe_name must be an ASCII filename without spaces.")

    outputs = {
        "project_path": project_path,
        "unity_version": editor,
        "player_version": version,
        "version_override": requested,
        "artifact_version": version or os.environ["GITHUB_SHA"][:8],
    }
    for name, value in config.items():
        if name == "unity_project_path":
            continue
        if isinstance(value, bool):
            value = str(value).lower()
        if not isinstance(value, str) or "\n" in value or "\r" in value:
            raise SystemExit(f"{name} must be a single-line value.")
        outputs[name] = value

    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
        for name, value in outputs.items():
            print(f"{name}={value}", file=stream)
    print(f"Unity {editor}, player {version or '(Unity default)'}, project {project_path}")


if __name__ == "__main__":
    main()

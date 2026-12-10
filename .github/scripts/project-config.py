"""テンプレートの設定と手動入力から、今回の実行対象とバージョンを決める。"""
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

WINDOWS_RELEASES = {
    "GitHub Release - Draft": "draft",
    "GitHub Release - Publish": "publish",
    "GitHub Release - Pre-release": "prerelease",
}
WEBGL_MODES = {
    "Skip": (False, False),
    "Download for unityroom": (True, False),
    "Deploy to GitHub Pages": (False, True),
    "Download for unityroom and Deploy to Pages": (True, True),
}


def plan_outputs(config, tag_build, tag_version):
    if tag_build:
        release_windows = config.get("release_windows_on_tag", True)
        pages = config.get("deploy_pages_on_release", False)
        if not isinstance(release_windows, bool) or not isinstance(pages, bool):
            raise SystemExit("release_windows_on_tag and deploy_pages_on_release must be true or false.")
        release_type = ("prerelease" if "-" in tag_version else "publish") if release_windows else ""
        return dict(
            windows=release_windows, installer=release_windows, release_type=release_type,
            unityroom=False, pages=pages, macos=False, check_project=False,
        )

    windows_mode = os.environ.get("WINDOWS_MODE") or "Skip"
    webgl_mode = os.environ.get("WEBGL_MODE") or "Skip"
    if windows_mode not in ("Skip", "ZIP", "ZIP and Installer", *WINDOWS_RELEASES):
        raise SystemExit(f"Unknown Windows output: {windows_mode}")
    if webgl_mode not in WEBGL_MODES:
        raise SystemExit(f"Unknown WebGL output: {webgl_mode}")

    release_type = WINDOWS_RELEASES.get(windows_mode, "")
    unityroom, pages = WEBGL_MODES[webgl_mode]
    return dict(
        windows=windows_mode != "Skip",
        installer=windows_mode == "ZIP and Installer" or bool(release_type),
        release_type=release_type,
        unityroom=unityroom,
        pages=pages,
        macos=os.environ.get("MACOS") == "true",
        check_project=os.environ.get("CHECK_PROJECT") == "true",
    )


def read_field(project, file_name, key):
    path = project / "ProjectSettings" / file_name
    if not path.is_file():
        return ""
    text = path.read_text(encoding="utf-8-sig")
    match = re.search(rf"^[ \t]*{key}:[ \t]*([^\r\n]+)", text, re.M)
    return match[1].strip().strip("\"'") if match else ""


def build_settings(config, plan, tag_build, tag_version):
    project = (ROOT / config["unity_project_path"]).resolve()
    project_path = project.relative_to(ROOT).as_posix()
    editor = os.environ.get("EDITOR_OVERRIDE", "").strip() or read_field(project, "ProjectVersion.txt", "m_EditorVersion")
    if not re.fullmatch(r"\d+\.\d+\.\d+[abfp]\d+(?:c\d+)?", editor):
        raise SystemExit(f"Invalid Unity Editor version for {project_path}. Check ProjectVersion.txt or enter an override.")

    requested = tag_version if tag_build else os.environ.get("VERSION_OVERRIDE", "").strip()
    version = requested or read_field(project, "ProjectSettings.asset", "bundleVersion")
    if version and not re.fullmatch(r"[0-9][0-9A-Za-z.+-]*", version):
        raise SystemExit("Use a version such as 1.2.3 or 1.2.3-beta.1.")
    if (requested or tag_build or plan["release_type"]) and not re.fullmatch(
        r"\d+\.\d+\.\d+(?:-[0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)?", version
    ):
        raise SystemExit("Use X.Y.Z or X.Y.Z-suffix for an explicit version or a release.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", config["app_exe_name"]):
        raise SystemExit("app_exe_name must be an ASCII filename without spaces.")
    if plan["unityroom"] and not config.get("unityroom_build_profile"):
        raise SystemExit("Set unityroom_build_profile in .github/project.json before building for unityroom.")

    return dict(
        project_path=project_path, unity_version=editor, player_version=version,
        version_override=requested, artifact_version=version or os.environ["GITHUB_SHA"][:8],
    )


def main():
    config = json.loads((ROOT / ".github/project.json").read_text(encoding="utf-8"))
    ref = os.environ["GITHUB_REF"]
    tag_build = os.environ.get("GITHUB_EVENT_NAME") == "push" and ref.startswith("refs/tags/")
    tag_version = ref.removeprefix("refs/tags/v") if tag_build else ""
    if tag_build and not tag_version:
        raise SystemExit("The release tag must specify a version such as v1.2.3.")

    plan = plan_outputs(config, tag_build, tag_version)
    build = any(plan[key] for key in ("windows", "unityroom", "pages", "macos"))
    if not tag_build and not build and not plan["check_project"]:
        raise SystemExit("Select at least one output or enable Check Unity metadata and C# style.")

    keys = (
        "app_name", "app_exe_name", "app_id", "app_publisher", "system_requirements",
        "workflow_display_name", "unityroom_build_profile", "pages_build_profile",
    )
    outputs = {key: config.get(key, "") for key in keys}
    outputs.update(plan)
    if build:
        outputs.update(build_settings(config, plan, tag_build, tag_version))

    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
        for name, value in outputs.items():
            if isinstance(value, bool):
                value = str(value).lower()
            if not isinstance(value, str) or "\n" in value or "\r" in value:
                raise SystemExit(f"{name} must be a single-line value.")
            print(f"{name}={value}", file=stream)


if __name__ == "__main__":
    main()

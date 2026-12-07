"""Check that every face uses the same Gradle setup as templates/analog.

Usage (from the repository root):
    python tools/check_gradle_versions.py

New faces are copied from templates/analog by new_face.py, so the template must
carry the versions Android Studio currently wants (Android Gradle plugin, Gradle
wrapper, daemon JVM and the foojay toolchain plugin). This check fails when a face
or the template drifts, for example after Android Studio's upgrade assistant ran
on one project only. Fix it by copying the same change to the others.
"""
import glob
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(REPO, "templates", "analog")
FILES = [
    os.path.join("gradle", "libs.versions.toml"),
    os.path.join("gradle", "wrapper", "gradle-wrapper.properties"),
    os.path.join("gradle", "gradle-daemon-jvm.properties"),
]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


def settings_plugins(project):
    """The plugins { } block of settings.gradle.kts (rootProject.name differs per face)."""
    m = re.search(r"^plugins \{.*?^\}", read(os.path.join(project, "settings.gradle.kts")), re.S | re.M)
    return m.group(0) if m else ""


def main():
    faces = sorted(d for d in glob.glob(os.path.join(REPO, "faces", "*")) if os.path.isfile(os.path.join(d, "settings.gradle.kts")))
    problems = []
    for face in faces:
        name = os.path.relpath(face, REPO)
        for rel in FILES:
            t, f = os.path.join(TEMPLATE, rel), os.path.join(face, rel)
            if not os.path.isfile(f):
                problems.append(f"{name}: missing {rel}")
            elif read(f) != read(t):
                problems.append(f"{name}: {rel} differs from templates/analog")
        if settings_plugins(face) != settings_plugins(TEMPLATE):
            problems.append(f"{name}: plugins block in settings.gradle.kts differs from templates/analog")
    for p in problems:
        print(p)
    if problems:
        sys.exit("Gradle setup differs between the template and faces. Apply the same upgrade to all of them.")
    print(f"Gradle setup matches templates/analog in {len(faces)} faces")


if __name__ == "__main__":
    main()

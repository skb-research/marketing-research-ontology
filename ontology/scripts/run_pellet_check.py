#!/usr/bin/env python3
"""Run the locally installed Pellet reasoner (Protégé plug-in) headless on an OWL file.

The script reuses the artifacts already installed on this machine:
  * Protégé 5.6.1 bundles (OWLAPI 4.5.x and its embedded libraries);
  * the Pellet Reasoner Plug-in jar from the Protégé plugins folder.
It extracts the embedded jars into temp/pellet-runtime, compiles RunPelletCheck.java once,
runs it on the requested ontology and stores the log, the inferred axioms and a run
metadata JSON (input SHA-256, jar SHA-256, versions, timings) under the results directory.

No inferred fact is written back into the input ontology.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
JAVA_SOURCE = PROJECT_ROOT / "ontology" / "scripts" / "RunPelletCheck.java"
RUNTIME_DIR = PROJECT_ROOT / "temp" / "pellet-runtime"
DEFAULT_PROTEGE = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Protege-5.6.1"
PELLET_PLUGIN = "com.clarkparsia.protege.plugin.pellet.jar"
OWLAPI_BUNDLE = "owlapi-osgidistribution.jar"
SUPPORT_BUNDLES = [
    "guava.jar",
    "slf4j-api.jar",
    "logback-classic.jar",
    "logback-core.jar",
    "jsr305.jar",
    "org.apache.servicemix.bundles.javax-inject.jar",
    "org.apache.servicemix.bundles.aopalliance.jar",
    "commons-io.jar",
]
LOGBACK_CONFIG = (
    '<configuration><appender name="STDERR" class="ch.qos.logback.core.ConsoleAppender">'
    "<target>System.err</target><encoder><pattern>%level %logger - %msg%n</pattern></encoder></appender>"
    '<root level="WARN"><appender-ref ref="STDERR"/></root></configuration>'
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def find_javac() -> Path:
    java_home = os.environ.get("JAVA_HOME")
    candidates = []
    if java_home:
        candidates.append(Path(java_home) / "bin" / ("javac.exe" if os.name == "nt" else "javac"))
    found = shutil.which("javac")
    if found:
        candidates.append(Path(found))
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise SystemExit("javac not found: set JAVA_HOME to a JDK or add javac to PATH")


def find_java(javac: Path, protege: Path) -> Path:
    sibling = javac.with_name("java.exe" if os.name == "nt" else "java")
    if sibling.exists():
        return sibling
    bundled = protege / "jre" / "bin" / ("java.exe" if os.name == "nt" else "java")
    if bundled.exists():
        return bundled
    raise SystemExit("java runtime not found")


def extract_embedded_jars(archive: Path, target: Path) -> list[Path]:
    target.mkdir(parents=True, exist_ok=True)
    extracted = []
    with zipfile.ZipFile(archive) as bundle:
        for member in bundle.namelist():
            if member.startswith("lib/") and member.endswith(".jar"):
                destination = target / Path(member).name
                if not destination.exists():
                    destination.write_bytes(bundle.read(member))
                extracted.append(destination)
    return sorted(extracted)


def build_classpath(protege: Path) -> list[Path]:
    bundles = protege / "bundles"
    plugins = protege / "plugins"
    for required in [bundles / OWLAPI_BUNDLE, plugins / PELLET_PLUGIN]:
        if not required.exists():
            raise SystemExit(f"Required jar not found: {required}")
    classpath = [bundles / OWLAPI_BUNDLE]
    classpath += [bundles / name for name in SUPPORT_BUNDLES if (bundles / name).exists()]
    classpath += extract_embedded_jars(bundles / OWLAPI_BUNDLE, RUNTIME_DIR / "owlapi-lib")
    classpath += extract_embedded_jars(plugins / PELLET_PLUGIN, RUNTIME_DIR / "pellet-lib")
    return classpath


def compile_harness(javac: Path, classpath: list[Path]) -> Path:
    build_dir = RUNTIME_DIR / "build"
    build_dir.mkdir(parents=True, exist_ok=True)
    class_file = build_dir / "RunPelletCheck.class"
    if class_file.exists() and class_file.stat().st_mtime >= JAVA_SOURCE.stat().st_mtime:
        return build_dir
    command = [
        str(javac),
        "-encoding",
        "UTF-8",
        "-nowarn",
        "-d",
        str(build_dir),
        "-cp",
        os.pathsep.join(str(item) for item in classpath),
        str(JAVA_SOURCE),
    ]
    subprocess.run(command, check=True)
    return build_dir


def run(args: argparse.Namespace) -> int:
    protege = Path(args.protege)
    javac = find_javac()
    java = find_java(javac, protege)
    classpath = build_classpath(protege)
    build_dir = compile_harness(javac, classpath)
    full_classpath = os.pathsep.join([str(build_dir)] + [str(item) for item in classpath])

    input_path = Path(args.ontology).resolve()
    results_dir = Path(args.results_dir) / args.name
    results_dir.mkdir(parents=True, exist_ok=True)
    inferred_path = results_dir / "inferred.owl"
    log_path = results_dir / "pellet.log"

    logback_path = RUNTIME_DIR / "logback.xml"
    if not logback_path.exists():
        logback_path.write_text(LOGBACK_CONFIG, encoding="utf-8")
    command = [
        str(java),
        f"-Dlogback.configurationFile={logback_path}",
        "-cp",
        full_classpath,
        "RunPelletCheck",
        str(input_path),
        str(inferred_path),
    ]
    started = dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).isoformat(timespec="seconds")
    completed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    header = [
        f"# started={started}",
        f"# command={' '.join(command)}",
        f"# javac={javac}",
        f"# pelletPluginSha256={sha256(protege / 'plugins' / PELLET_PLUGIN)}",
        f"# owlapiBundleSha256={sha256(protege / 'bundles' / OWLAPI_BUNDLE)}",
        f"# exitCode={completed.returncode}",
    ]
    log_path.write_text("\n".join(header) + "\n" + completed.stdout + ("\n# stderr\n" + completed.stderr if completed.stderr.strip() else "") + "\n", encoding="utf-8")

    parsed = {}
    for line in completed.stdout.splitlines():
        if "=" in line and not line.startswith(("type ", "prop ")):
            key, _, value = line.partition("=")
            parsed[key.strip()] = value.strip()
    metadata = {
        "started": started,
        "input": str(input_path.relative_to(PROJECT_ROOT)) if input_path.is_relative_to(PROJECT_ROOT) else str(input_path),
        "inputSha256": sha256(input_path),
        "pelletPluginSha256": sha256(protege / "plugins" / PELLET_PLUGIN),
        "owlapiBundleSha256": sha256(protege / "bundles" / OWLAPI_BUNDLE),
        "exitCode": completed.returncode,
        "log": str(log_path.relative_to(PROJECT_ROOT)),
        # SHA-256 of this run's own outputs, so that a later evaluation can prove that log and inferred
        # graph belong to the same run: the evaluator refuses mixed or edited artifacts.
        "logSha256": sha256(log_path),
        "inferred": str(inferred_path.relative_to(PROJECT_ROOT)) if inferred_path.exists() else None,
        "inferredSha256": sha256(inferred_path) if inferred_path.exists() else None,
        "parsed": parsed,
    }
    (results_dir / "run.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(completed.stdout)
    if completed.stderr.strip():
        print(completed.stderr, file=sys.stderr)
    print(f"log: {log_path}")
    return completed.returncode


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the installed Pellet plug-in headless on an OWL file.")
    parser.add_argument("ontology", help="Path to the OWL (RDF/XML) file.")
    parser.add_argument("--name", required=True, help="Result subdirectory name.")
    parser.add_argument("--results-dir", default=str(PROJECT_ROOT / "ontology" / "results"))
    parser.add_argument("--protege", default=str(DEFAULT_PROTEGE), help="Protégé 5.6.1 installation directory.")
    args = parser.parse_args()
    raise SystemExit(run(args))


if __name__ == "__main__":
    main()

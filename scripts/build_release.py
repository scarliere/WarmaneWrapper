"""Build a Python directory runnable after extraction, with CLI and API dependencies."""
import hashlib
import os
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def pip(*args):
    subprocess.run([sys.executable, "-m", "pip", "--disable-pip-version-check", *args],
                   cwd=ROOT, check=True)


def main():
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        # Isolate setuptools from stale build/lib modules and local credentials.
        source = work / "source"
        inputs = ["pyproject.toml", "README.md", "scripts/all_possible_data/api_client.py"]
        for package in ("warmane", "warmane_tools"):
            inputs.extend(str(p.relative_to(ROOT)) for p in (ROOT / package).glob("*.py"))
            inputs.append(f"{package}/py.typed")
        inputs.append("LICENSE")
        for filename in inputs:
            (source / filename).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(ROOT / filename, source / filename)
        subprocess.run([sys.executable, "-m", "build", "--outdir", tmp, str(source)],
                       cwd=work, check=True)
        sdist, = work.glob("*.tar.gz")
        wheel, = work.glob("warmane_wrapper-*.whl")
        version = wheel.name.split("-")[1]
        name = f"warmane-wrapper-{version}-{sys.implementation.cache_tag}-{sysconfig.get_platform()}"
        app = work / name
        pip("install", "--target", str(app), "--no-compile", "--only-binary=:all:",
            "--ignore-installed", f"{wheel}[api]")
        (app / "__main__.py").write_text(
            "import sys\n"
            "if sys.argv[1:] == ['serve']:\n"
            "    import uvicorn\n"
            "    uvicorn.run('warmane_tools.api:app', host='127.0.0.1', port=8000, access_log=False)\n"
            "else:\n"
            "    from warmane import main\n"
            "    sys.exit(main())\n", encoding="utf-8")
        guide = (ROOT / "docs" / "OPERATIONS.md").read_text(encoding="utf-8")
        (app / "README.md").write_text(
            f"# Warmane Wrapper {version}\n\nExtract the entire archive. Use "
            f"{sys.implementation.name} {sys.version_info.major}.{sys.version_info.minor} "
            f"on {sysconfig.get_platform()}. All runtime packages are included. "
            "Run these commands from the extracted directory.\n\n"
            "```text\npython -I -S . --help\npython -I -S . serve\n```\n\n"
            "Open http://127.0.0.1:8000/docs while the service is running. "
            "Press Ctrl+C to stop it. Public reads require internet access.\n\n"
            + guide[guide.index("## Public reads"):guide.index("## Local REST service")].replace(
                "\nwarmane ", "\npython -I -S . "), encoding="utf-8")
        archive = work / (name + ".zip")
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as out:
            for path in sorted(app.rglob("*")):
                relative = path.relative_to(app)
                if not path.is_file() or relative.parts[0] in {"bin", "Scripts"}:
                    continue
                if path.name == "direct_url.json" or path.suffix in {".pyc", ".exe"}:
                    continue
                out.write(path, path.relative_to(work))
        with zipfile.ZipFile(archive) as bundle:
            if bundle.testzip():
                raise ValueError("Corrupt ZIP")
            bundle.extractall(work / "check")
        extracted = work / "check" / name
        for command in ([".", "--help"], [".", "history", "Example", "Icecrown"], ["-c",
                "import sys; sys.path.insert(0, '.'); from warmane import Warmane, WarmaneClient; "
                "from warmane_tools.api import app; import uvicorn; "
                "uvicorn.Config('warmane_tools.api:app').load(); "
                "assert '/health' in app.openapi()['paths']"]):
            subprocess.run([sys.executable, "-I", "-S", "-B", *command], cwd=extracted, check=True,
                           env={**os.environ, "WARMANE_DB": ":memory:"})
        for artifact in (wheel, sdist, archive):
            target = dist / artifact.name
            shutil.copyfile(artifact, target)
            digest = hashlib.sha256(target.read_bytes()).hexdigest()
            (dist / (target.name + ".sha256")).write_text(f"{digest}  {target.name}\n", encoding="ascii")
            print(target)


if __name__ == "__main__":
    main()

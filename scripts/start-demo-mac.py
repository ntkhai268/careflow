#!/usr/bin/env python3
"""Start the Docker demo on macOS without changing an existing database volume."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def read_env(path, allowed, env):
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        if name.strip() in allowed and not env.get(name.strip()):
            env[name.strip()] = value.strip().strip('"').strip("'")


def main():
    parser = argparse.ArgumentParser(description="Start the CareFlow demo on macOS")
    parser.add_argument("--huggingface", action="store_true", help="use configured private Hugging Face TEI endpoints")
    parser.add_argument("--firebase", action="store_true", help="enable Firebase notifications")
    parser.add_argument("--check", action="store_true", help="validate Compose configuration without starting containers")
    args = parser.parse_args()
    private = ROOT / "local-dev"
    for name in ("docker/local.env", "docker/owner-mtls.env", "docker/demo.env", "docker/demo-clean-override.yml"):
        if not (private / name).is_file():
            raise SystemExit("Missing local prerequisite: " + name)
    for area in "identity hospital_directory patient appointment queue notification consultation prescription lab emr analytics ai ai_voice".split():
        if not (private / "docker/demo-snapshot" / (area + ".dump")).is_file():
            raise SystemExit("Missing database snapshot: " + area)
    env = os.environ.copy()
    read_env(ROOT / ".env", {"DEEPSEEK_API_KEY", "GEMINI_API_KEY"}, env)
    files = [ROOT / "docker/demo/compose.yml", ROOT / "docker-compose.demo.yml", private / "docker/demo-clean-override.yml"]
    if args.firebase:
        cred = ROOT / "secrets/firebase-service-account.json"
        android = ROOT / "frontend/patient-mobile/android/app/google-services.json"
        if not cred.is_file() or not android.is_file():
            raise SystemExit("Missing Firebase credentials or Android config")
        project = json.loads(cred.read_text(encoding="utf-8"))["project_id"]
        android_project = json.loads(android.read_text(encoding="utf-8"))["project_info"]["project_id"]
        if not project or project != android_project:
            raise SystemExit("Firebase projects do not match")
        env["FIREBASE_PROJECT_ID"] = project
        env["FIREBASE_CREDENTIALS_FILE"] = str(cred)
        files.append(ROOT / "docker-compose.firebase.yml")
    if args.huggingface:
        read_env(private / "docker/huggingface.env", {"HF_TOKEN", "HF_RAG_EMBED_URL", "HF_RAG_RERANK_URL"}, env)
        missing = [name for name in ("HF_TOKEN", "HF_RAG_EMBED_URL", "HF_RAG_RERANK_URL") if not env.get(name)]
        if missing:
            raise SystemExit("Missing Hugging Face settings: " + ", ".join(missing))
        key_file = private / "secrets/ai-content.key"
        if not key_file.is_file():
            raise SystemExit("Missing existing AI content key")
        env["CAREFLOW_DEMO_AI_CONTENT_KEY"] = key_file.read_text(encoding="utf-8").strip()
        files.append(ROOT / "docker-compose.demo-huggingface.yml")
    command = ["docker", "compose", "-p", "careflow-demo", "--project-directory", str(private)]
    for file in files:
        command.extend(["-f", str(file)])
    for name in ("local.env", "owner-mtls.env", "demo.env"):
        command.extend(["--env-file", str(private / "docker" / name)])
    command.extend(["config", "--quiet"] if args.check else ["up", "-d", "--build", "--wait", "--wait-timeout", "600"])
    if not args.check and not args.huggingface:
        print("Running core demo; RAG is disabled until Hugging Face endpoints are configured.", flush=True)
    return subprocess.run(command, cwd=ROOT, env=env, check=False).returncode


if __name__ == "__main__":
    sys.exit(main())

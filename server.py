#!/usr/bin/env python3
"""
Shit Talker server — serves the app + model files over the network.

Usage:
    python server.py [--port 8080] [--bind 0.0.0.0] [--models-dir models]

Any device on the LAN can open http://<your-ip>:8080/ and use the app.
Models in the models directory are auto-discovered and served via /api/models.
"""

import argparse
import json
import mimetypes
import os
import socket
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

# Ensure .onnx gets a proper MIME type
mimetypes.add_type("application/octet-stream", ".onnx")
mimetypes.add_type("application/json", ".onnx.json")


class ShitTalkerHandler(SimpleHTTPRequestHandler):
    models_dir = "models"

    def do_GET(self):
        # API: list available models
        if self.path == "/api/models":
            self.send_model_list()
            return

        # Serve files normally
        super().do_GET()

    def send_model_list(self):
        """Scan models_dir for subdirectories with .onnx files and return a JSON list."""
        models = []
        models_path = Path(self.models_dir)

        if models_path.is_dir():
            for entry in sorted(models_path.iterdir()):
                if not entry.is_dir():
                    continue

                model_info = {"id": entry.name, "path": f"/models/{entry.name}"}

                # Check for manifest.json
                manifest_file = entry / "manifest.json"
                if manifest_file.exists():
                    try:
                        with open(manifest_file) as f:
                            manifest = json.load(f)
                        model_info["name"] = manifest.get("name", entry.name)
                        model_info["backend"] = manifest.get("backend", "piper")
                        model_info["has_manifest"] = True
                        model_info["voices"] = manifest.get("voices", [])
                    except (json.JSONDecodeError, OSError):
                        model_info["name"] = entry.name
                        model_info["has_manifest"] = False
                else:
                    model_info["name"] = entry.name
                    model_info["has_manifest"] = False

                # Check for .onnx file
                onnx_files = list(entry.glob("*.onnx"))
                # Filter out .onnx.json files
                onnx_files = [f for f in onnx_files if not f.name.endswith(".onnx.json")]
                if onnx_files:
                    model_info["onnx_file"] = onnx_files[0].name
                    model_info["onnx_size_mb"] = round(onnx_files[0].stat().st_size / (1024 * 1024), 1)
                    models.append(model_info)

                # Check for config
                config_files = list(entry.glob("*.onnx.json"))
                if config_files:
                    model_info["config_file"] = config_files[0].name

        body = json.dumps(models, indent=2).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(body))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        # Add CORS headers to all responses so the app works from any origin
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()

    def log_message(self, format, *args):
        # Colorize log output
        msg = format % args
        if "200" in msg or "304" in msg:
            sys.stderr.write(f"\033[32m{self.address_string()} - {msg}\033[0m\n")
        elif "404" in msg:
            sys.stderr.write(f"\033[31m{self.address_string()} - {msg}\033[0m\n")
        else:
            sys.stderr.write(f"{self.address_string()} - {msg}\n")


def get_local_ip():
    """Get the machine's LAN IP address."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def main():
    parser = argparse.ArgumentParser(description="Shit Talker server")
    parser.add_argument("--port", "-p", type=int, default=8080, help="Port (default: 8080)")
    parser.add_argument("--bind", "-b", default="0.0.0.0", help="Bind address (default: 0.0.0.0)")
    parser.add_argument("--models-dir", "-m", default="models", help="Models directory (default: models)")
    args = parser.parse_args()

    # cd to the directory containing this script so paths work
    os.chdir(Path(__file__).parent)

    ShitTalkerHandler.models_dir = args.models_dir

    server = HTTPServer((args.bind, args.port), ShitTalkerHandler)

    local_ip = get_local_ip()
    print(f"╔══════════════════════════════════════════════╗")
    print(f"║          Shit Talker v1.3 Server             ║")
    print(f"╠══════════════════════════════════════════════╣")
    print(f"║  Local:   http://localhost:{args.port}/          ║")
    print(f"║  Network: http://{local_ip}:{args.port}/".ljust(48) + "║")
    print(f"║  Models:  {args.models_dir}/".ljust(48) + "║")
    print(f"╚══════════════════════════════════════════════╝")

    # List discovered models
    models_path = Path(args.models_dir)
    if models_path.is_dir():
        model_dirs = [d for d in models_path.iterdir() if d.is_dir() and list(d.glob("*.onnx"))]
        if model_dirs:
            print(f"\nDiscovered {len(model_dirs)} model(s):")
            for d in sorted(model_dirs):
                onnx = next(d.glob("*.onnx"))
                size_mb = onnx.stat().st_size / (1024 * 1024)
                print(f"  • {d.name} ({size_mb:.1f} MB)")
        else:
            print(f"\nNo models found in {args.models_dir}/")
            print(f"Drop Piper model files (model.onnx + model.onnx.json) into a subfolder.")
    else:
        print(f"\nModels directory '{args.models_dir}' not found. Creating it...")
        models_path.mkdir(parents=True, exist_ok=True)

    print(f"\nPress Ctrl+C to stop.\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        server.shutdown()


if __name__ == "__main__":
    main()

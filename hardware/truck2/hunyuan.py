"""Image -> 3D with Tencent Hunyuan 3D on Runware.

    .venv-cad/bin/python hardware/truck2/hunyuan.py [image.png] [--rapid] [--geometry]

Reads RUNWARE_API_KEY from the repo's .env. Writes <image>-hunyuan.glb next to the image.
"""

import base64
import json
import sys
import time
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).parent
ENV = HERE.parent.parent / ".env"
API = "https://api.runware.ai/v1"


def api_key():
    for line in ENV.read_text().splitlines():
        k, _, v = line.partition("=")
        if k.strip() == "RUNWARE_API_KEY" and v.strip():
            return v.strip().strip('"').strip("'")
    sys.exit(f"Put your key in {ENV}: RUNWARE_API_KEY=...")


def call(key, tasks):
    req = urllib.request.Request(API, json.dumps(tasks).encode(), {
        "Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read().decode()[:2000]}")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    img = Path(args[0]) if args else HERE / "view-34.png"
    rapid, geometry = "--rapid" in sys.argv, "--geometry" in sys.argv
    key = api_key()
    data = "data:image/png;base64," + base64.b64encode(img.read_bytes()).decode()
    task_id = str(uuid.uuid4())
    task = {"taskType": "3dInference", "taskUUID": task_id, "deliveryMethod": "async",
            "includeCost": True, "outputType": "URL", "outputFormat": "GLB"}
    if rapid:
        task |= {"model": "tencent:hunyuan-3d@3.1-rapid", "inputs": {"image": data},
                 "settings": {"geometryOnly": geometry}}
    else:
        task |= {"model": "tencent:hunyuan-3d@3.1-pro", "inputs": {"images": [data]},
                 "settings": {"generateType": "Geometry" if geometry else "Normal", "pbr": False}}
    print("submitting", img.name, "->", task["model"])
    print(json.dumps(call(key, [task]))[:500])
    wait = 2
    for _ in range(200):
        time.sleep(wait)
        wait = min(wait * 1.5, 15)
        resp = call(key, [{"taskType": "getResponse", "taskUUID": task_id}])
        if resp.get("errors"):
            sys.exit(json.dumps(resp["errors"], indent=1))
        items = [d for d in resp.get("data", []) if d.get("taskUUID") == task_id]
        status = items[0].get("status") if items else "waiting"
        print("status:", status)
        if status == "success":
            files = items[0].get("outputs", {}).get("files", [])
            if not files:
                sys.exit(json.dumps(items[0], indent=1))
            out = img.with_name(img.stem + "-hunyuan.glb")
            urllib.request.urlretrieve(files[0]["url"], out)
            print("wrote", out, f"({out.stat().st_size // 1024} kB)", "cost:", items[0].get("cost"))
            return
        if status == "error":
            sys.exit(json.dumps(items[0], indent=1))
    sys.exit("timed out")


if __name__ == "__main__":
    main()

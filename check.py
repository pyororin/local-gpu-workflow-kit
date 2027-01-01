#!/usr/bin/env python3
"""Local GPU Workflow Kit: known-issue checker for people who use ComfyUI on Radeon (unofficial).

Reads version information and compares it with known_issues.json.
It changes nothing, and sends nothing over the network.
Run it with the same Python that runs ComfyUI.
"""
import sys

sys.dont_write_bytecode = True  # keep the promise that no file is written

import argparse
import json
import os
import platform
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent

ENV_NAMES = ("COMFYUI_ENABLE_MIOPEN", "HSA_TOOLS_DISABLE_REGISTER", "HIP_VISIBLE_DEVICES",
             "ROCR_VISIBLE_DEVICES", "CUDA_VISIBLE_DEVICES")
# Graphics built into AMD CPUs. Source: AMD's ROCm compatibility tables.
INTEGRATED = ("gfx1033", "gfx1035", "gfx1036", "gfx1103", "gfx1150", "gfx1151", "gfx1152", "gfx1153")
# The same rule as enables_dynamic_vram() in ComfyUI's comfy/cli_args.py.
DYNAMIC_VRAM_OFF = ("--disable-dynamic-vram", "--highvram", "--gpu-only", "--novram", "--cpu")
# Linux often reports only "AMD Radeon Graphics", so show the product family too.
FAMILY = {"gfx1100": "RX 7900 series", "gfx1101": "RX 7800 / 7700 series", "gfx1102": "RX 7600 series",
          "gfx1200": "RX 9060 series", "gfx1201": "RX 9070 series", "gfx1030": "RX 6800 / 6900 series"}

# Runs in a child process, because a broken ROCm install can crash Python itself.
PROBE = r"""
import json, torch
d = {"torch": torch.__version__, "hip": torch.version.hip, "cuda": torch.version.cuda, "gpus": []}
print("PROBE" + json.dumps(d), flush=True)
if torch.cuda.is_available():
    for i in range(torch.cuda.device_count()):
        p = torch.cuda.get_device_properties(i)
        d["gpus"].append({"index": i, "name": p.name,
                          "arch": getattr(p, "gcnArchName", "").split(":")[0],
                          "vram_gb": round(p.total_memory / 1024**3, 1)})
d["done"] = True
print("PROBE" + json.dumps(d), flush=True)
"""

TEXT = {
    "en": {
        "title": "Local GPU Workflow Kit: known-issue checker (unofficial, for ComfyUI on Radeon)",
        "env": "Your setup", "result": "Result", "source": "Source", "fix": "What to try",
        "untested": "Reported by users. Not verified by us yet.",
        "none": "No known issue in our list matches your setup. This does not prove that everything works.",
        "no_torch": "PyTorch could not be loaded. Run this with the Python that ComfyUI uses.",
        "crash": "PyTorch loaded, but checking the GPU failed. The ROCm install or the driver may not support this GPU.",
        "not_rocm": "This PyTorch is not a ROCm build, so ComfyUI cannot use your Radeon. An update may have replaced it. Reinstall the ROCm build.",
        "no_gpu": "This is a ROCm build of PyTorch, but no GPU was found. Check the driver.",
        "igpu": "GPU 0 looks like the graphics built into the CPU. Try starting ComfyUI with --cuda-device {n} ({name}).",
        "unknown": "unknown", "list": "List checked on",
        "skipped": "Not checked, because a version is unknown",
        "cpu": "--cpu is set, so ComfyUI does not use the GPU. GPU problems were not checked.",
        "bad_index": "GPU {n} in --cuda-device does not exist. Use one of the GPU numbers shown above.",
        "hidden": "No GPU was found, and {names} is set. That may be hiding the GPU. Unset it and try again.",
        "builtin_driver": "amdgpu included with the kernel",
        "no_comfyui": "ComfyUI was not found in the --comfyui folder. Use the folder that contains main.py.",
        "saved": "Saved as UTF-8",
    },
    "ja": {
        "title": "Local GPU Workflow Kit 既知の不具合チェック（非公式。ComfyUIをRadeonで使う人向け）",
        "env": "お使いの環境", "result": "結果", "source": "出典", "fix": "試すこと",
        "untested": "利用者の報告です。当方ではまだ検証していません。",
        "none": "一覧にある既知の不具合には当てはまりませんでした。すべてが正常に動くことを示すものではありません。",
        "no_torch": "PyTorchを読み込めませんでした。ComfyUIが使っているPythonで実行してください。",
        "crash": "PyTorchは読み込めましたが、GPUの確認に失敗しました。ROCmかドライバーが、このGPUに対応していない可能性があります。",
        "not_rocm": "このPyTorchはROCm版ではないため、ComfyUIからRadeonを使えません。更新で入れ替わった可能性があります。ROCm版を入れ直してください。",
        "no_gpu": "PyTorchはROCm版ですが、GPUが見つかりません。ドライバーを確認してください。",
        "igpu": "GPU 0は、CPUの内蔵グラフィックスのようです。ComfyUIを --cuda-device {n} 付きで起動してみてください（{name}）。",
        "unknown": "不明", "list": "一覧の確認日",
        "skipped": "版が分からず、確認できなかった項目",
        "cpu": "--cpu が付いているため、ComfyUIはGPUを使いません。GPUの不具合は確認していません。",
        "bad_index": "--cuda-device で指定したGPU {n} はありません。上に表示されたGPUの番号を使ってください。",
        "hidden": "GPUが見つかりません。{names} が設定されているため、GPUが隠れている可能性があります。設定を外して、もう一度試してください。",
        "builtin_driver": "カーネル付属のamdgpu",
        "no_comfyui": "--comfyui のフォルダにComfyUIが見つかりません。main.py があるフォルダを指定してください。",
        "saved": "UTF-8で保存しました",
    },
}


def ver(s):
    """'7.15.26333' -> (7, 15, 26333). Returns None when there is no number."""
    m = re.match(r"\d+(?:\.\d+)*", s or "")
    return tuple(int(x) for x in m.group().split(".")) if m else None


def probe_torch():
    try:
        r = subprocess.run([sys.executable, "-B", "-c", PROBE], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=180)
    except subprocess.TimeoutExpired as e:
        out = e.stdout or ""
        out = out.decode("utf-8", "replace") if isinstance(out, bytes) else out
    else:
        out = r.stdout
    found = [x[5:] for x in out.splitlines() if x.startswith("PROBE")]
    return json.loads(found[-1]) if found else None


def windows_driver():
    cmd = ("Get-CimInstance Win32_VideoController | Where-Object {$_.Name -match 'AMD|Radeon'} | "
           "ForEach-Object {$_.Name + ' ' + $_.DriverVersion}")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                           capture_output=True, text=True, errors="replace", timeout=60,
                           # Sharing the console lets PowerShell change its font.
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return "; ".join(x.strip() for x in r.stdout.splitlines() if x.strip()) or None
    except (OSError, subprocess.TimeoutExpired):
        return None


def linux_driver():
    """Version of a separately installed amdgpu driver, "builtin", or None if not loaded."""
    module = Path("/sys/module/amdgpu")
    try:
        return (module / "version").read_text().strip()
    except OSError:
        return "builtin" if module.exists() else None


def os_name():
    if platform.system() != "Linux":
        return None
    try:
        return platform.freedesktop_os_release().get("PRETTY_NAME")
    except (OSError, AttributeError):
        return None


def comfyui_version(folder):
    if not folder:
        return None
    try:
        text = (Path(folder) / "comfyui_version.py").read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.search(r"__version__\s*=\s*[\"']([^\"']+)", text)
    return m.group(1) if m else None


def collect(folder, flags):
    system = platform.system()
    return {
        "os": system,
        "os_version": platform.version() if system == "Windows" else platform.release(),
        "os_name": os_name(),
        "driver": windows_driver() if system == "Windows" else linux_driver() if system == "Linux" else None,
        "python": platform.python_version(),
        "comfyui": comfyui_version(folder),
        "comfyui_missing": bool(folder) and not (Path(folder) / "main.py").is_file(),
        "flags": flags.split(),
        "env": {k: os.environ[k] for k in ENV_NAMES if k in os.environ},
        "torch": probe_torch(),
    }


def is_integrated(gpu):
    return gpu["arch"] in INTEGRATED or gpu["name"] == "AMD Radeon(TM) Graphics"


def dynamic_vram_on(flags):
    return "--enable-dynamic-vram" in flags or not any(f in flags for f in DYNAMIC_VRAM_OFF)


def selected_index(info):
    """The GPU number ComfyUI would use: --cuda-device if given, otherwise 0."""
    index = 0
    for i, f in enumerate(info["flags"]):
        value = f.split("=", 1)[1] if f.startswith("--cuda-device=") else (
            info["flags"][i + 1] if f == "--cuda-device" and i + 1 < len(info["flags"]) else None)
        if value and value.split(",")[0].isdigit():
            index = int(value.split(",")[0])
    return index


def selected_gpu(info):
    gpus = (info["torch"] or {}).get("gpus") or []
    return next((g for g in gpus if g["index"] == selected_index(info)), None)


def matches(when, info):
    """True, False, or None when a needed version is unknown."""
    torch = info["torch"] or {}
    gpu = selected_gpu(info)
    wheel = re.search(r"\+rocm(\d+(?:\.\d+)*)", torch.get("torch") or "")
    wheel = ver(wheel.group(1)) if wheel else None
    hip, comfy = ver(torch.get("hip")), ver(info["comfyui"])
    kernel = ver(info["os_version"]) if info["os"] == "Linux" else None
    checks = []

    def need(value, test):
        checks.append(None if value is None else test(value))

    if "os" in when:
        checks.append(info["os"] in when["os"])
    if "arch" in when:
        need(gpu and gpu["arch"] or None, lambda a: a in when["arch"])
    if "rocm_wheel_max" in when:
        need(wheel, lambda v: v[:2] <= ver(when["rocm_wheel_max"]))
    if "hip_min" in when:
        need(hip, lambda v: v >= ver(when["hip_min"]))
    if "hip_below" in when:
        need(hip, lambda v: v < ver(when["hip_below"]))
    if "kernel_below" in when:
        need(kernel, lambda v: v < ver(when["kernel_below"]))
    if "comfyui_min" in when:
        need(comfy, lambda v: v >= ver(when["comfyui_min"]))
    if "env_not" in when:
        checks.append(all(info["env"].get(k) != v for k, v in when["env_not"].items()))
    if "dynamic_vram" in when:
        checks.append(dynamic_vram_on(info["flags"]) == when["dynamic_vram"])
    if "flags_absent_all" in when:
        checks.append(not any(f in info["flags"] for f in when["flags_absent_all"]))
    if False in checks:
        return False
    return None if None in checks else True


def setup_problem(info, t):
    """Problems that stop ComfyUI from using the Radeon at all."""
    torch = info["torch"]
    if "--cpu" in info["flags"]:
        return t["cpu"]
    if torch is None:
        return t["no_torch"]
    if not torch.get("hip"):
        return t["not_rocm"]
    if not torch.get("done"):
        return t["crash"]
    if not torch["gpus"]:
        hiding = [k for k in ENV_NAMES if k.endswith("VISIBLE_DEVICES") and k in info["env"]]
        return t["hidden"].format(names=", ".join(hiding)) if hiding else t["no_gpu"]
    gpu = selected_gpu(info)
    if gpu is None:
        return t["bad_index"].format(n=selected_index(info))
    if gpu and is_integrated(gpu):
        other = next((g for g in torch["gpus"] if not is_integrated(g)), None)
        if other:
            return t["igpu"].format(n=other["index"], name=other["name"])
    return None


def report(info, data, lang):
    t = TEXT[lang]
    torch = info["torch"] or {}
    unknown = t["unknown"]
    lines = [t["title"], f"{t['list']}: {data['checked_on']}", "", f"[{t['env']}]",
             f"  OS: {info['os_name'] + ', ' if info['os_name'] else ''}{info['os']} {info['os_version']}"]
    driver = t["builtin_driver"] if info["driver"] == "builtin" else info["driver"]
    lines.append(f"  Driver: {driver or unknown}")
    lines += [f"  Python: {info['python']}", f"  PyTorch: {torch.get('torch') or unknown}",
              f"  HIP: {torch.get('hip') or unknown}", f"  ComfyUI: {info['comfyui'] or unknown}"]
    for g in torch.get("gpus", []):
        family = FAMILY.get(g["arch"])
        name = f"{g['name']}, {family}" if family and "RX" not in g["name"] else g["name"]
        lines.append(f"  GPU {g['index']}: {name} ({g['arch'] or unknown}, {g['vram_gb']} GB)")
    lines += ["", f"[{t['result']}]"]
    if info["comfyui_missing"]:
        lines.append(f"  [!] {t['no_comfyui']}")
    problem = setup_problem(info, t)
    if problem:
        lines.append(f"  [!] {problem}")
    hits, skipped = [], []
    # Without a usable GPU, version matches would only mislead.
    if torch.get("hip") and selected_gpu(info) and "--cpu" not in info["flags"]:
        for issue in data["issues"]:
            m = matches(issue["when"], info)
            if m:
                hits.append(issue)
            elif m is None:
                skipped.append(issue)
    for issue in hits:
        mark = "!" if issue["level"] == "warn" else "i"
        lines += [f"  [{mark}] {issue[lang]['title']}", f"      {t['fix']}: {issue[lang]['fix']}"]
        if "note" in issue[lang]:
            lines.append(f"      {issue[lang]['note']}")
        elif not issue["workaround_tested"]:
            lines.append(f"      {t['untested']}")
        lines.append(f"      {t['source']}: {issue['source']}")
    if skipped:
        lines.append(f"  {t['skipped']}:")
        lines += [f"    - {i[lang]['title']}" for i in skipped]
    if not (problem or hits or skipped or info["comfyui_missing"]):
        lines.append(f"  {t['none']}")
    return "\n".join(lines)


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(errors="replace")
    p = argparse.ArgumentParser(description=TEXT["en"]["title"])
    p.add_argument("--comfyui", help="path of the folder that contains ComfyUI's main.py")
    p.add_argument("--flags", default="", help='your launch options, such as --flags="--disable-dynamic-vram"')
    p.add_argument("--lang", choices=("en", "ja"), default="en")
    p.add_argument("--json", action="store_true", help="print the collected versions as JSON")
    p.add_argument("--save", metavar="FILE", help="also save the output to a new UTF-8 file")
    a = p.parse_args()
    if a.comfyui and '"' in a.comfyui:
        # On Windows, "C:\\ComfyUI\\" makes the quote part of the path and swallows later options.
        p.error("remove the \\ at the end of the --comfyui folder / --comfyui のフォルダの最後の \\ を外してください")
    info = collect(a.comfyui, a.flags)
    if a.json:
        text = json.dumps(info, indent=2, ensure_ascii=False)
    else:
        data = json.loads((HERE / "known_issues.json").read_text(encoding="utf-8"))
        text = report(info, data, a.lang)
    print(text)
    if a.save:
        try:
            with open(a.save, "x", encoding="utf-8") as f:  # "x" never overwrites a file
                f.write(text + "\n")
        except OSError as e:
            sys.exit(f"--save: {e}")
        print(f"\n{TEXT[a.lang]['saved']}: {a.save}", file=sys.stderr)


if __name__ == "__main__":
    main()

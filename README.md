# Local GPU Workflow Kit

ComfyUI workflows for Radeon users (unofficial). This free version has a known-issue checker and one basic workflow.

Status: the checker and the basic workflow ran on an RX 7900 XTX with Linux and with Windows (portable version) on 2027-01-01. **A manual install on Windows is not verified.** The fixes listed for each problem are not fully verified. The result shows what we tested.

This tool reads the versions on your PC and tells you which known ComfyUI problems on Radeon match your setup, what other users did about them, and where they were reported.

It is made for the Radeon RX 7900 XTX (24GB). It may run on other Radeon cards, but we do not promise that it works there.

This is an independent project. It is not made, endorsed or supported by AMD or ComfyUI.

## What it does and does not do

- It only reads version information. It changes no files and no settings. It writes a file only when you use `--save`.
- It sends nothing over the network.
- It does not fix problems for you, and it cannot find problems that are not in its list.

## How to use it

Run `check.py` with the same Python that runs ComfyUI.

Windows, portable version. Open a terminal in the folder that contains `python_embeded`:

```
python_embeded\python.exe C:\path\to\check.py --comfyui ComfyUI
```

Manual install on Windows. Open a terminal in the ComfyUI folder:

```
.venv\Scripts\python.exe C:\path\to\check.py --comfyui .
```

Linux. Open a terminal in the ComfyUI folder:

```
.venv/bin/python /path/to/check.py --comfyui .
```

If a path contains spaces, put it in double quotes, such as `"C:\my tools\check.py"`. Do not end a quoted folder with `\`.

If your virtual environment has another name, such as `venv`, change `.venv` to match.

| Option | Meaning |
|---|---|
| `--comfyui` | The folder that contains ComfyUI's `main.py` |
| `--flags="..."` | The launch options you use, such as `--flags="--disable-dynamic-vram"` |
| `--lang ja` | Show the result in Japanese |
| `--json` | Print only the collected versions. Add `--comfyui` to include the ComfyUI version |
| `--save result.txt` | Also save the output to a new UTF-8 file. Use this instead of `>`, which can garble Japanese text on Windows |

Environment variables are read from the terminal you use. If your start script sets them, set them in the terminal too.

## Reading the result

- `[!]` A problem that matches your setup.
- `[i]` A problem that appears only with some models or settings.
- "Not verified by us yet" means that the fix comes from a user report. Try it in a separate copy of ComfyUI first.

## Try ROCm 10.2

These steps are for the RX 7900 series with the Windows portable version (Python 3.12). In our test, only the first image became faster (see "Tested setup"). Later images took about the same time. We tested only the RX 7900 XTX, and we installed the same packages from saved files. We have not run this exact download from start to finish, or tried the RX 7900 XT or GRE.

1. Close ComfyUI. Copy the whole portable folder to a new place. The folder without models is about 6.3GB, and you need about 5GB more. Keep the original.
2. Open a terminal in the **copy**, in the folder that contains `python_embeded`, and run this command. It downloads about 1.65GB from AMD's site.

```
python_embeded\python.exe -s -m pip install --no-build-isolation --index-url https://stable.repo.amd.com/rocm/whl-next/ "torch[device-gfx1100]==2.15.0+rocm10.2.0" "torchvision[device-gfx1100]==0.29.2+rocm10.2.0" "torchaudio==2.11.1+rocm10.2.0"
```

3. Run `check.py` again in the copy. The PyTorch line should show `2.15.0+rocm10.2.0`.

If it does not work, delete the copy and go back to the original.

## Basic workflow

`workflows/basic_sdxl_txt2img_api.json` makes one 1024×1024 image with ComfyUI's built-in nodes only. Start ComfyUI first (`run_amd_gpu.bat` in the Windows portable version). Drag the file onto the ComfyUI window to open it. The seed may change after each run. To make the same image again, set "control after generate" to "fixed" in the KSampler node.

The model is not included. Get `sd_xl_base_1.0.safetensors` from https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0 and put it in `ComfyUI/models/checkpoints/`.

To use the model, you must follow the CreativeML Open RAIL++-M License (dated July 26, 2023). It forbids uses such as breaking the law, harming minors, harmful false information, harassment, discrimination and medical advice. Full text: https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/blob/main/LICENSE.md

You are responsible for the images you generate and how you use them.

## License

The files in this kit are released under the MIT License. See `LICENSE`. Models are not included and have their own licenses.

Radeon is a trademark of Advanced Micro Devices, Inc. ComfyUI is a trademark of Comfy Org.

## Tested setup

All tests used a Radeon RX 7900 XTX (24GB) and ComfyUI 0.50.0 on 2027-01-01.

| Item | Linux | Windows, portable version | Windows, ROCm 10.2 |
|---|---|---|---|
| OS | Ubuntu 26.04.1 LTS, kernel 7.0.0-44-generic | Windows 11 Home 26H2 (10.0.26300) | Same |
| Driver | amdgpu included with the kernel | Adrenalin 26.8.1 (32.0.31041.1004) | Same |
| PyTorch | 2.14.1+rocm7.2 | 2.9.1+rocm7.2.1 | 2.15.0+rocm10.2.0 |
| HIP | 7.2.53211 | 7.2.53211 | 7.17.26434 |

Time and memory for the basic workflow (1024×1024, 25 steps):

| | Linux | Windows, portable version | Windows, ROCm 10.2 |
|---|---|---|---|
| First image, including model loading | 13.73 s | 30.49 to 31.11 s | 11.95 to 14.23 s |
| Later images | 7.03 to 7.42 s | 7.86 to 9.19 s | 7.36 to 8.69 s |
| Peak VRAM | 17,681 MiB | 17,382 MiB | 16,936 MiB |

Peak VRAM is for the whole PC. It includes what was in use before the run: 1,070 MiB on Linux and about 300 MiB on Windows. Linux and Windows were measured in different ways, so compare them only roughly. It is not the minimum you need.

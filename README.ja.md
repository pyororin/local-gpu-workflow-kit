# Local GPU Workflow Kit

Radeonで使うComfyUIワークフロー（非公式）。無料版には、既知の不具合チェックと基本ワークフロー1つが入っています。

状態：不具合チェックと基本ワークフローは、2027-01-01にRX 7900 XTXのLinuxとWindows（portable版）で動きました。**Windowsの手動導入は未検証です。** 各不具合への対処も、完全には検証していません。試した範囲は結果に表示します。

お使いのPCの版情報を読み取り、RadeonでのComfyUIの既知の不具合のうち、どれが当てはまるかを示します。ほかの利用者が試した対処と、報告された場所も表示します。

Radeon RX 7900 XTX（24GB）向けに作っています。ほかのRadeonでも動く可能性はありますが、動作は保証しません。

個人が独自に作ったものです。AMDやComfyUIが制作、推奨、サポートするものではありません。

## すること、しないこと

- 版情報を読むだけです。ファイルも設定も変えません。ファイルを書くのは、`--save` を付けたときだけです。
- ネットワークには何も送りません。
- 不具合を自動で直すことはできません。一覧にない不具合も見つけられません。

## 使い方

ComfyUIを動かしているものと同じPythonで、`check.py` を実行します。

Windowsのportable版。`python_embeded` があるフォルダでターミナルを開きます。

```
python_embeded\python.exe C:\path\to\check.py --comfyui ComfyUI --lang ja
```

Windowsの手動導入。ComfyUIのフォルダでターミナルを開きます。

```
.venv\Scripts\python.exe C:\path\to\check.py --comfyui . --lang ja
```

Linux。ComfyUIのフォルダでターミナルを開きます。

```
.venv/bin/python /path/to/check.py --comfyui . --lang ja
```

場所の名前に空白があるときは、`"C:\my tools\check.py"` のように `"` で囲んでください。囲んだフォルダの最後に `\` は付けないでください。

仮想環境の名前が `venv` などの場合は、`.venv` をその名前に変えてください。

| オプション | 意味 |
|---|---|
| `--comfyui` | ComfyUIの `main.py` があるフォルダ |
| `--flags="..."` | 普段使う起動オプション。例：`--flags="--disable-dynamic-vram"` |
| `--lang ja` | 結果を日本語で表示する |
| `--json` | 読み取った版情報だけを表示する。ComfyUIの版も出すには `--comfyui` を付ける |
| `--save result.txt` | 結果を新しいUTF-8のファイルにも保存する。Windowsでは `>` で保存すると日本語が文字化けすることがあるため、こちらを使う |

環境変数は、実行したターミナルから読み取ります。起動用のスクリプトで設定している場合は、ターミナルでも設定してください。

## 結果の見方

- `[!]` お使いの環境に当てはまる不具合です。
- `[i]` 一部のモデルや設定でだけ起きる不具合です。
- 「当方ではまだ検証していません」は、対処が利用者の報告であることを示します。まず、別に用意したComfyUIで試してください。

## ROCm 10.2を試す

RX 7900シリーズと、Windowsのportable版（Python 3.12）向けの手順です。当方の試験で速くなったのは、最初の1枚だけです（「検証した環境」を参照）。2枚目以降はほぼ同じでした。試したのはRX 7900 XTXだけで、同じ部品を保存済みのファイルから入れました。下のコマンドでのダウンロードを通しで行うことと、RX 7900 XTとGREでの動作は未検証です。

1. ComfyUIを閉じ、portable版のフォルダを丸ごと別の場所に写します。モデルを除いて約6.3GBあり、さらに約5GBの空きが必要です。元のフォルダは残してください。
2. **写したほう**の、`python_embeded` があるフォルダでターミナルを開き、次のコマンドを実行します。AMDのサイトから約1.65GBをダウンロードします。

```
python_embeded\python.exe -s -m pip install --no-build-isolation --index-url https://stable.repo.amd.com/rocm/whl-next/ "torch[device-gfx1100]==2.15.0+rocm10.2.0" "torchvision[device-gfx1100]==0.29.2+rocm10.2.0" "torchaudio==2.11.1+rocm10.2.0"
```

3. 写したほうで、もう一度 `check.py` を実行します。PyTorchの行が `2.15.0+rocm10.2.0` になれば完了です。

うまく動かないときは、写したほうを消して、元のフォルダに戻ってください。

## 基本ワークフロー

`workflows/basic_sdxl_txt2img_api.json` は、ComfyUIの標準ノードだけで1024×1024の画像を1枚作ります。先にComfyUIを起動してください（Windowsのportable版では `run_amd_gpu.bat`）。ComfyUIの画面にファイルをドラッグすると開きます。シードは実行のたびに変わることがあります。同じ画像をもう一度作るには、KSamplerノードの「control after generate」を「fixed」にしてください。

モデルは含まれていません。`sd_xl_base_1.0.safetensors` を https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0 から入手し、`ComfyUI/models/checkpoints/` に置いてください。

モデルを使うには、CreativeML Open RAIL++-M License（2023年7月26日付）に従う必要があります。法令違反、未成年者への加害、人を傷つける虚偽情報、嫌がらせ、差別、医療上の助言などへの利用は禁止されています。全文：https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/blob/main/LICENSE.md

生成した画像とその利用の責任は、利用者にあります。

## 利用条件

配布物はMITライセンスです。`LICENSE` を見てください。モデルは含まれておらず、それぞれ別の利用条件があります。

RadeonはAdvanced Micro Devices, Inc.、ComfyUIはComfy Orgの商標です。

## 検証した環境

すべて Radeon RX 7900 XTX（24GB）と ComfyUI 0.50.0 で、2027-01-01に試しました。

| 項目 | Linux | Windows、portable版 | Windows、ROCm 10.2 |
|---|---|---|---|
| OS | Ubuntu 26.04.1 LTS、カーネル 7.0.0-44-generic | Windows 11 Home 26H2（10.0.26300） | 左と同じ |
| ドライバー | カーネル付属のamdgpu | Adrenalin 26.8.1（32.0.31041.1004） | 左と同じ |
| PyTorch | 2.14.1+rocm7.2 | 2.9.1+rocm7.2.1 | 2.15.0+rocm10.2.0 |
| HIP | 7.2.53211 | 7.2.53211 | 7.17.26434 |

基本ワークフローの処理時間とVRAM（1024×1024、25ステップ）：

| | Linux | Windows、portable版 | Windows、ROCm 10.2 |
|---|---|---|---|
| 最初の1枚（モデルの読み込みを含む） | 13.73秒 | 30.49〜31.11秒 | 11.95〜14.23秒 |
| 2枚目以降 | 7.03〜7.42秒 | 7.86〜9.19秒 | 7.36〜8.69秒 |
| 最大VRAM | 17,681 MiB | 17,382 MiB | 16,936 MiB |

最大VRAMはPC全体の値です。実行前から使われていた分（Linuxは1,070 MiB、Windowsは約300 MiB）を含みます。LinuxとWindowsは測り方が違うため、比較は参考程度にしてください。最低限必要な量ではありません。

# 海康 USB 相机录制程序：安装与使用教程

本教程适用于 Ubuntu 图形桌面，推荐使用独立 conda 环境 `recording`。
本项目在 Ubuntu 22.04.5 x86_64、Python 3.12、海康 MV-CT032G-104UC01-PRO 上有实际连接和录制记录。
相机参数、帧率及硬件编码能力以目标电脑实际读回和录制结果为准。

## 1. 准备电脑和相机

- Ubuntu 图形桌面；以普通用户登录，不用 root 运行采集界面。
- USB 3.x 数据线及电脑 USB 3.x 接口，优先直连主板接口。
- 官方 Linux MVS：客户端、动态库、Python 示例及 USB 权限规则。
- 已安装 conda（Miniconda 或 Anaconda）；`conda --version` 应可执行。
- 有写权限且空间充足的本地视频目录。高帧率录制优先验证硬件 H.265 编码能力。

本项目不包含 MVS 安装包、conda 安装包、GPU 驱动和视频数据。

### 安装桌面依赖和 Git

```bash
sudo apt update
sudo apt install git unzip libegl1 libopengl0 libxcb-cursor0 libxkbcommon-x11-0 fonts-noto-cjk
```

需要独立检查视频时，可另装 `ffmpeg`：`sudo apt install ffmpeg`。

## 2. 获取程序并创建 recording 环境

首次获取项目：

```bash
mkdir -p "$HOME/projects"
cd "$HOME/projects"
git clone https://github.com/an94-doll/ubantu_auto_recording.git
cd ubantu_auto_recording
conda create -n recording python=3.12 pip -y
conda activate recording
python -m pip install -r requirements.txt
python -m pip check
```

若项目或 `recording` 环境已存在，直接进入项目、激活环境，不要重新克隆或删除环境。
检查使用的 Python：

```bash
python -c 'import sys; print(sys.executable)'
python -c 'import numpy, PySide6, av; print(numpy.__version__, PySide6.__version__, av.__version__)'
```

Python 路径应位于 `envs/recording/bin/python`。依赖下载慢时可临时选用清华镜像，不必更改全局 pip 配置：

```bash
python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
```

如果仍报 `libxcb-cursor.so.0` 缺失，可在该环境补装：

```bash
conda install -n recording -c conda-forge xcb-util-cursor
```

### 现场已有 PyAV 12.3.0：用隔离环境验证 VAAPI

如果系统 FFmpeg 已用 `/dev/dri/renderD128` 完成 H.265 编码，保留原来的
`recording` 环境和系统 FFmpeg。以下操作在**实际采集电脑、项目根目录**执行。
使用 Python 3.12 和带 FFmpeg 库的 [PyAV 官方 wheel](https://pyav.basswood.io/docs/stable/overview/installation.html)，无需安装系统 FFmpeg 开发包：

```bash
conda create -n recording-vaapi python=3.12 pip -y
conda activate recording-vaapi
python -m pip install --upgrade pip
python -m pip install --only-binary=:all: "av==19.0.2" -r requirements.txt
python -m pip check
python scripts/probe_vaapi.py
```

首次创建后，再次测试只需激活环境并运行最后一条命令。探测不连接相机、不写视频，
用已知可行的设备节点和 1920×1080、30 fps、QP 24 参数，在内存中编码并解码 3 帧。
`PASS` 表示这个 Python 环境可走显式 VAAPI 路径，不代表全幅实时吞吐或 GUI 已通过。
当前 GUI 未提供独立 VAAPI 选项；自动模式自行探测设备，实际编码器请核对 CSV 的
`encoder`，不能把 `libx265` 当成硬编成功。

- **没有匹配 wheel**：不要取消 `--only-binary` 强行源码编译；保留 pip 指出的包名，附上
  `python -V`、`uname -m`、`ldd --version | head -1` 和使用的软件源。
- **探测失败**：保留从 Python 路径到最后异常的完整输出，与同一用户下成功的 FFmpeg 命令对照。其他设备节点可作为脚本的第一个参数传入。
- **回到原环境**：`conda activate recording`。本步骤不会修改自启动项、录制参数或生产环境。

若出现 `UnknownCodecError: hevc_vaapi`，说明当前 PyAV 加载的库未提供该编码器；
换设备路径或调整 QP 不能解决。可单独测试 conda-forge 的 PyAV/FFmpeg 构建：

```bash
conda create -n recording-vaapi-cf --override-channels -c conda-forge python=3.12 "av>=18,<20" ffmpeg numpy pyside6
conda activate recording-vaapi-cf
python scripts/probe_vaapi.py
```

是否支持 VAAPI 仍以同一探测结果为准。

### 可选：使用 .venv 而非 conda

两种方案选择一种即可。已有 `.venv` 的用户仍可沿用原方式：

```bash
sudo apt install python3-venv
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash scripts/run.sh --demo
```

`run.sh` 默认找项目 `.venv/bin/python`；conda 用户必须按下文设置 `RECORDER_PYTHON`，仅激活 conda 并不会改变这个默认值。

## 3. 安装 MVS，并检查 USB 连接

从[海康机器人官方下载中心](https://www.hikrobotics.com/cn/machinevision/service/download/)下载与系统架构匹配的 Linux MVS 完整包。
使用 `uname -m` 判断架构：本机 `x86_64` 对应 x86_64/amd64 包，不要选 aarch64 或 32 位包。
此前现场使用 MVS 5.1.0 Linux x86_64；更新包请以随包说明和许可为准。

解压下载的 ZIP 后，Ubuntu 可安装其中的 `.deb`。以下文件名是占位示例，执行前替换为实际文件：

```bash
unzip MVS-实际版本_Linux_x86_64_实际日期.zip -d mvs-installer
cd mvs-installer
sudo apt install ./MVS-实际版本_x86_64_实际日期.deb
```

官方安装脚本可能添加 USB udev 规则、修改环境变量并安装相关服务；安装前阅读随包说明。
不要只复制 Python 示例而遗漏动态库。安装后检查：

```bash
ls /opt/MVS/lib/64/libMvCameraControl.so
find /opt/MVS/Samples -name MvCameraControl_class.py
```

常见 Python 声明目录为 `/opt/MVS/Samples/64/Python/MvImport`，部分版本为 `/opt/MVS/Samples/Python/MvImport`。
打开 MVS 客户端验证真实图像，再关闭客户端，释放独占连接。
权限规则安装后如尚未生效，关闭采集后重新插拔相机；不要用 sudo 启动 GUI 掩盖权限问题。

### 必须确认连接速率，而不只看线缆标识

```bash
lsusb
lsusb -t
```

在设备树中找到海康设备对应的总线和设备号。正常高速连接应显示 `5000M` 或设备支持的更高速率；`480M` 表示当前运行在 USB 2.0。
本项目现场曾在换 USB 3.0 线后仍为 480M，改用另一个电脑接口才解决。
因此遇到 480M，先保持线材不变换一个已知正常的 USB 3.x 口，再检查线材、转接器和相机插头。
降低采集帧率不会把 USB 协商速率从 5000M 改成 480M。

## 4. 正常全幅模式启动

回到项目目录并执行：

```bash
cd "$HOME/projects/ubantu_auto_recording"
conda activate recording
RECORDER_PYTHON="$CONDA_PREFIX/bin/python" bash scripts/run.sh \
  --sdk-path /opt/MVS/Samples/64/Python/MvImport
```

只有一台海康 USB 相机时可省略序列号。多台相机时在命令末尾增加 `--serial 实际序列号`。
成功连接后会保存序列号和 SDK 路径，之后可简化为：

```bash
conda activate recording
RECORDER_PYTHON="$CONDA_PREFIX/bin/python" bash "$HOME/projects/ubantu_auto_recording/scripts/run.sh"
```

也可把 `RECORDER_PYTHON` 直接设为实际 Python 绝对路径，不必激活 conda。
脚本负责设置 SDK 和环境库搜索路径。MVS 不在默认位置时，加上 `MVS_ROOT=/实际/MVS目录`，同时使用相应的 `--sdk-path`。

正常模式恢复全幅、设备支持的 8 位像素格式和帧率节点最大值，不保证达到某个固定 fps。
界面的“设置上限”是节点允许上限，不能当成实际采集速度；以设备回读、实际采集 fps 和录制结果共同判断。

## 5. 第一次录制

1. 确认持续出现新画面，实际采集 fps 更新；不要仅凭“已连接”认定取流正常。
2. 调整曝光、增益和白平衡，点击“应用并保存”。曝光单位为微秒，增益单位为 dB。
3. 自动模式会改变对应参数；需要可比较的固定画面时，切换手动并应用。
4. 自动白平衡开启时手动 R/G/B 比例可能不可用；先选择关闭自动、应用，再调整显示出的比例。不要反复写入只读节点。
5. 选择保存目录，可填写采集名称；先使用“自动选择 H.265”。
6. 点击“开始录制”，等待状态变成“正在录制”，检查接收和编码计数是否增长。
7. 点击“停止并保存”，等待保存完成。关闭窗口也会等待收尾；不要强杀程序或直接断电。

一次开始到停止生成一个 `.mkv` 视频。同目录 `recordings.csv` 追加一条记录；详细字段见 [README](README.md#视频与-csv)。
编码器自动依次探测 NVENC、QSV、VAAPI、libx265。软件编码可用不等于能承受全幅高帧率。
视频是有损 H.265/YUV420，不是传感器原始图像。

### 默认配置和保存目录

| 模式 | 配置文件（默认位于 `~/.config/slicing-recorder/`） | 首次运行默认保存目录 |
|---|---|---|
| 正常全幅 | `config.json` | `~/Videos/slicing` |
| 低带宽测试 | `low-bandwidth-test.json` | `~/Videos/slicing-usb2-test` |
| 演示 | `demo.json` | `~/Videos/slicing-demo` |

若设置了 `XDG_CONFIG_HOME`，配置目录随之改变。界面修改保存目录后以界面和配置为准。
`--config /绝对路径/配置.json` 可以覆盖默认配置选择；不要让测试模式误用正式配置。
配置只在程序关闭后手工编辑，避免被运行中的程序覆盖。

### 丢帧与自动停止规则

- 单次连续缺失 **1–3 帧**：告警、计数、继续保存后续有效帧。
- 单次缺失 **4 帧及以上**：停止并尝试保存已有视频。
- 这是单次缺口上限，不是整段累计上限；多次小缺口仍会继续。
- 帧号重复/倒退、编码队列满、连续约 3 秒无图、编码/写盘异常仍会停止；磁盘不足也会停止。
- `normal`：无检测到的丢帧且正常收尾。`completed_with_drops`：容忍缺口后正常收尾，CSV `error` 列保存缺失说明。
- `frame_loss`：超过容忍范围或队列等丢帧问题导致停止。停止触发帧被拒绝时，丢帧总数包含该帧。
- 不补帧、不伪造时间戳；断线重连只恢复预览，不自动续录。

`MAX_FRAME_GAP = 3` 位于 `slicing_recorder/recording.py`，不是 JSON 配置项。
默认队列 32 帧、磁盘保留 2 GB。扩大队列只能缓冲短时波动，不能解决持续编码过慢。

## 6. 低带宽测试和无相机演示

USB 2.0 临时验证流程，使用真实相机 ROI 裁剪，不是缩放整幅图像：

```bash
conda activate recording
RECORDER_PYTHON="$CONDA_PREFIX/bin/python" bash scripts/run.sh --low-bandwidth-test \
  --sdk-path /opt/MVS/Samples/64/Python/MvImport
```

窗口显示 **640×480、1 fps** 标识。部分设备不支持该尺寸或帧率时会明确报错。
USB 3.x 恢复后，关闭程序并去掉该参数重启，恢复全幅模式。

无相机演示：

```bash
RECORDER_PYTHON="$CONDA_PREFIX/bin/python" bash scripts/run.sh --demo
```

演示与低带宽选项不能同时使用。程序按用户限制为单实例，先关闭已有窗口再切换模式。

## 7. 开启或关闭桌面登录自启动

先确认正常手动录制可用。在项目目录、已激活 recording 的终端执行：

```bash
python scripts/install_autostart.py --python "$CONDA_PREFIX/bin/python" --dry-run
python scripts/install_autostart.py --python "$CONDA_PREFIX/bin/python"
```

若想自启动低带宽测试模式，在安装命令中加 `--low-bandwidth-test`。
命令生成 `~/.config/autostart/slicing-recorder.desktop`，保存绝对解释器和项目路径。
**登录图形桌面后**自动打开并连接相机，不自动录制；停在登录界面时不会启动。
不会设置账户自动登录，也不安装采集系统服务。移动项目或环境目录后需重新生成启动项。

关闭自启动，不影响当前程序和视频：

```bash
python scripts/install_autostart.py --remove
```

验证时先停止并保存录制，再注销或重启、登录。拉取项目代码本身不会开启自启动。

## 8. 更新和验证

更新前先保存视频并关闭程序。不要在录制中更新环境或重启：

```bash
cd "$HOME/projects/ubantu_auto_recording"
git status --short
git pull --ff-only
conda activate recording
python -m pip install -r requirements.txt
python -m pip check
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v
```

若有本地修改或不能快进合并，先核对差异，不要使用 `git reset --hard` 覆盖现场改动。
离屏测试使用模拟相机和短视频编码，不代替 USB、实际硬编吞吐与长时间录制验收。

对一段已关闭的视频执行（替换文件路径）：

```bash
ffprobe -v error -count_frames -select_streams v:0 \
  -show_entries stream=codec_name,width,height,nb_read_frames:format=duration,size \
  "/实际目录/视频.mkv"
ffmpeg -v error -i "/实际目录/视频.mkv" -f null -
```

对照 CSV 的 `encoded_frames`、状态和缺帧数；正在录制的文件不能按最终结果验收。

## 9. 常见问题

| 现象 | 检查与处理 |
|---|---|
| 找不到 `.venv/bin/python` | conda 用户设置 `RECORDER_PYTHON="$CONDA_PREFIX/bin/python"`，不能只激活 conda 后直接运行脚本 |
| 找不到 MvImport/动态库 | 检查 MVS 安装、架构、`MVS_ROOT` 和 `--sdk-path`；使用同一安装包的声明和动态库 |
| 相机打不开 | 关闭 MVS/其他采集程序，检查序列号、USB 权限和连接；不要同时打开多个客户端 |
| 480M、全幅无图 | 优先换已知正常 USB 3.x 接口；低带宽模式仅用于流程验证 |
| 界面打开但画面黑 | 检查镜头盖、光圈、照明、曝光和增益；取到帧不代表场景亮度合适 |
| Qt xcb 加载失败 | 检查桌面会话、系统桌面库或 conda `xcb-util-cursor`；现场 GUI 不使用 offscreen |
| 白平衡 `0x80000106` | 确认已更新并重启程序；自动模式下不要强写只读的手动比例节点 |
| 队列满停止 | 查看实际选中的编码器、实际帧率及存储吞吐，不只扩大队列 |
| CSV 表头不兼容 | 选择新的输出目录并保留旧数据，不删除或修改旧表头来强行通过 |
| 自启动未出现 | 确认已登录桌面、启动项已安装、绝对路径有效，并在终端手动执行启动命令查看错误 |

更多依赖细节见 [DEPENDENCIES.md](DEPENDENCIES.md)，验证范围见 [VALIDATION.md](VALIDATION.md)。

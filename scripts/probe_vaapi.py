"""Probe an explicit VAAPI device with PyAV, without a camera or output file."""
import io
import sys

import av
import numpy as np


def main(device):
    print(f"Python: {sys.executable}\nPyAV: {av.__version__}\nFFmpeg: {av.library_versions}\nDevice: {device}", flush=True)
    from av.codec.hwaccel import HWAccel
    sink = io.BytesIO()
    with av.open(sink, "w", format="matroska") as out:
        stream = out.add_stream("hevc_vaapi", rate=30, hwaccel=HWAccel("vaapi", device=device))
        stream.width, stream.height = 1920, 1080
        stream.pix_fmt = "nv12"
        stream.options = {"rc_mode": "CQP", "qp": "24"}
        for i in range(3):
            image = np.full((1080, 1920, 3), 50 * i, np.uint8)
            frame = av.VideoFrame.from_ndarray(image, format="rgb24")
            frame.pts = i
            for packet in stream.encode(frame):
                out.mux(packet)
        for packet in stream.encode(None):
            out.mux(packet)
    sink.seek(0)
    with av.open(sink) as video:
        if video.streams.video[0].codec_context.name != "hevc" or sum(1 for _ in video.decode(video=0)) != 3:
            raise RuntimeError("HEVC 回读校验失败")
    print("PASS: hevc_vaapi, 1920×1080, 3 frames decoded")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/dev/dri/renderD128")

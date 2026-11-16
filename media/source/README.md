# 视频源文件

- `build.py`：分镜（旁白 = 中文字幕）、英文字幕、画面样式、合成流程
- `capture.sh`：在演示项目（员工请假申请）上真实运行 vibe.py，捕获终端输出到 `out/t_*.txt`
- `out/t_*.txt`：视频中使用的真实命令输出

重新生成（macOS，需要 Google Chrome）：

```bash
python3 -m venv venv && venv/bin/pip install imageio-ffmpeg
venv/bin/python build.py ../        # 输出 mp4 与 zh / en / zh-en 三份 srt
```

修改旁白或字幕：编辑 `build.py` 中的 `scene(...)`；配音使用 macOS `say -v Tingting`。
注：重新生成前删除 `out/audio`、`out/frames`、`out/seg` 缓存目录。

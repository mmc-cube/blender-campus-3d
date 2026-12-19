"""Manual chat handoff: validate the fixed axis assignment, then run classroom.py."""

import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

if sys.version_info < (3, 11):
    raise SystemExit("请安装 Python 3.11 或更新版本（含 Tcl/Tk）。")

if __package__:
    from . import classroom
else:
    import classroom

HERE = Path(__file__).resolve().parent
PROMPT = HERE / "classroom_prompt.txt"


def validate_reply(raw):
    if not raw.strip():
        raise ValueError("请先粘贴豆包的回答，不要粘贴题目。")
    if len(raw) > 8192:
        raise ValueError("回答超过 8192 个字符，请让豆包只返回分镜 JSON。")
    text = raw.lstrip("\ufeff").strip()
    fenced = "```" in text
    if fenced:
        parts = text.split("```")
        if len(parts) != 3 or re.search(r"[{}\[\]]", parts[0] + parts[2]):
            raise ValueError("只接受一个 JSON 代码块，块外不能有其他对象或数组。")
        text = "```" + parts[1] + "```"
    try:
        return classroom.parse_plan(text, "axis"), fenced
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"第 {exc.lineno} 行第 {exc.colno} 列不是有效的单一 JSON。"
            "请让豆包只返回一个对象，不要附带代码或说明。"
        ) from exc
    except RecursionError as exc:
        raise ValueError("回答嵌套过深，请重新生成分镜。") from exc


def check_dependencies():
    try:
        pillow = tuple(map(int, version("Pillow").split(".")[:2]))
    except (PackageNotFoundError, ValueError):
        pillow = ()
    if pillow < (10, 1):
        raise ValueError(
            f'请在命令提示符中运行：\n"{sys.executable}" -m pip install "Pillow>=10.1"'
        )
    modules = classroom.ROOT / "web/node_modules"
    if not shutil.which("node") or not all(
        (modules / name).is_dir() for name in ("three", "esbuild")
    ):
        raise ValueError(
            "请准备 Node.js 20+，在仓库根目录运行 npm ci --prefix web --ignore-scripts。"
        )


def verify_file(path, expected):
    with path.open("rb") as stream:
        if stream.read(len(expected) + 1) != expected:
            raise OSError(f"文件内容与本次输入不一致：{path}")


def save_new(path, text):
    data = text.encode("utf-8")
    with path.open("xb") as stream:
        stream.write(data)
    verify_file(path, data)


def save_draft(parent, raw):
    path = Path(tempfile.mkdtemp(prefix="原稿_", dir=parent)) / "原回答.txt"
    save_new(path, raw)
    return path


def rebuild(raw, blender, parent, final, report, *, exhibit=False):
    shots, _ = validate_reply(raw)
    if type(final) is not bool or type(exhibit) is not bool or (final and exhibit):
        raise ValueError("请选择快速、高清或展映中的一项。")
    try:
        run = Path(tempfile.mkdtemp(prefix="中轴_", dir=parent.resolve()))
    except OSError as exc:
        raise RuntimeError(
            f"不能新建目录，尚未保存。请换一个可写的保存位置。\n{exc}"
        ) from exc
    original = run / "原回答.txt"
    plan = run / "shots.json"
    log = run / "build.log"
    normalized = json.dumps({"shots": shots}, ensure_ascii=False, indent=2)
    try:
        save_new(original, raw)
    except OSError as exc:
        raise RuntimeError(
            f"原回答保存或核对失败，请换位置重试。\n{run}\n{exc}"
        ) from exc

    try:
        with log.open("xb") as stream:
            try:
                save_new(plan, normalized)
                return _run_classroom(
                    run, raw, normalized, blender, final, exhibit, report, stream
                )
            except (ValueError, OSError, RuntimeError) as exc:
                stream.write(f"\n未完成：{exc}\n".encode())
                raise
    except (ValueError, OSError, RuntimeError) as exc:
        raise RuntimeError(
            f"{exc}\n本次目录：{run}\n日志（若已创建）：build.log。修正后重试会另建目录。"
        ) from exc


def _run_classroom(run, raw, normalized, blender, final, exhibit, report, stream):
    plan = run / "shots.json"
    out = run / "成果"
    page = out / "00_课堂演示.html"
    if (
        blender.name.lower() != "blender.exe"
        or not blender.is_file()
        or blender.resolve().name.lower() != "blender.exe"
    ):
        raise ValueError("请选择可信安装目录里的 blender.exe，不是快捷方式。")
    check_dependencies()
    command = [
        sys.executable,
        "-B",
        "-u",
        str(HERE / "classroom.py"),
        "--assignment",
        "axis",
        "--plan",
        str(plan),
        "--blender",
        str(blender.resolve()),
        "--out",
        str(out),
    ]
    if exhibit:
        command.append("--exhibit")
    elif final:
        command.append("--final")
    out.mkdir()
    report(f"本次目录：{run}\n正在重建，请勿关闭窗口。详细进度见 build.log。")
    verify_file(run / "原回答.txt", raw.encode("utf-8"))
    verify_file(plan, normalized.encode("utf-8"))
    result = subprocess.run(
        command,
        cwd=classroom.ROOT,
        stdout=stream,
        stderr=subprocess.STDOUT,
        check=False,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    if result.returncode or not page.is_file():
        raise RuntimeError("重建或检查未完成，请查看日志末尾。")
    verify_file(run / "原回答.txt", raw.encode("utf-8"))
    return page


def main():
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox, ttk
        from tkinter.scrolledtext import ScrolledText
    except ImportError:
        sys.exit("缺少 Tk。请修改 Python 安装，勾选 Tcl/Tk 和 IDLE。")

    root = tk.Tk()
    root.title("无锡学院 · 豆包中轴分镜复现")
    frame = ttk.Frame(root, padding=16)
    frame.pack(fill="both", expand=True)
    status = tk.StringVar(
        value="只读取分镜数据，不运行回答中的代码。首次准备见 examples/wuxi/豆包复现.md。"
    )
    quality = tk.StringVar(value="quick")
    completed = None
    events = queue.Queue()
    busy = False

    def copy_prompt():
        try:
            prompt = PROMPT.read_text(encoding="utf-8")
            root.clipboard_clear()
            root.clipboard_append(prompt)
            status.set("题目已复制。请在豆包普通聊天中粘贴发送，再复制完整回答回来。")
        except (OSError, tk.TclError) as exc:
            messagebox.showerror(
                "复制失败", f"请手动复制 classroom_prompt.txt 的全文。\n{exc}"
            )

    def save_reply():
        raw = reply.get("1.0", "end-1c")
        if not raw.strip():
            messagebox.showinfo("没有回答", "请先粘贴豆包回答。")
            return
        folder = filedialog.askdirectory(
            title="选择原稿保存位置（自动新建子目录）", mustexist=True
        )
        if not folder:
            return
        try:
            path = save_draft(Path(folder), raw)
        except (OSError, UnicodeError) as exc:
            messagebox.showerror(
                "保存或核对失败", f"输入仍在窗口，请换位置重试。\n{exc}"
            )
        else:
            messagebox.showinfo("已保存并核对原回答", str(path))

    def clear_result():
        nonlocal completed
        completed = None
        for button in open_buttons:
            button.configure(state="disabled")

    def open_result(folder=False):
        if completed is None:
            return
        target = completed.parent if folder else completed
        try:
            if not target.exists():
                raise FileNotFoundError(target)
            os.startfile(str(target))
        except (OSError, AttributeError):
            messagebox.showerror(
                "无法打开", f"请检查文件是否还在，或手动打开：\n{target}"
            )

    def edit():
        clear_result()
        reply.configure(state="normal")
        for button in options:
            button.configure(state="disabled")
        check.configure(state="normal")
        reply.focus_set()
        status.set("修改回答后请重新校验。")

    def validate():
        try:
            shots, fenced = validate_reply(reply.get("1.0", "end-1c"))
        except ValueError as exc:
            detail = str(exc)[:400].encode("utf-8", "replace").decode("utf-8")
            messagebox.showerror(
                "未通过，尚未启动 Blender",
                detail + "\n回答已保留，可另存或修改后再校验。",
            )
            return
        reply.configure(state="disabled")
        check.configure(state="disabled")
        for button in options:
            button.configure(state="normal")
        mode = "已提取唯一 JSON 代码块，忽略块外说明" if fenced else "已读取完整 JSON"
        status.set(
            mode
            + "，中轴题校验通过。\n"
            + " → ".join(f"{s['地点']} · {s['光照']}" for s in shots)
        )

    def worker(raw, blender, parent, selected):
        try:
            page = rebuild(
                raw,
                blender,
                parent,
                selected == "final",
                lambda s: events.put(("progress", s)),
                exhibit=selected == "exhibit",
            )
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            events.put(("error", f"{exc}\n回答仍在窗口，可另存、修改或重新选择位置。"))
        else:
            events.put(("done", page))

    def poll():
        nonlocal busy, completed
        try:
            kind, text = events.get_nowait()
        except queue.Empty:
            root.after(250, poll)
            return
        if kind == "done":
            completed = text
            status.set(f"重建及检查完成，可直接打开课件或文件夹。\n{completed}")
            for button in open_buttons:
                button.configure(state="normal")
        else:
            status.set(text)
        if kind == "progress":
            root.after(250, poll)
            return
        busy = False
        for button in options:
            button.configure(state="normal")
        if kind == "error":
            messagebox.showerror("未完成", text)

    def start():
        nonlocal busy
        exe = filedialog.askopenfilename(
            title="选择已安装的 Blender", filetypes=[("Blender", "blender.exe")]
        )
        if not exe:
            return
        folder = filedialog.askdirectory(
            title="选择保存位置（确认即开始，自动新建子目录）", mustexist=True
        )
        if not folder:
            return
        clear_result()
        busy = True
        for button in options:
            button.configure(state="disabled")
        status.set("正在保存原回答并检查本机依赖……")
        args = reply.get("1.0", "end-1c"), Path(exe), Path(folder), quality.get()
        try:
            threading.Thread(target=worker, args=args).start()
        except RuntimeError as exc:
            events.put(("error", f"无法开始：{exc}。回答已保留，请另存后重试。"))
        root.after(250, poll)

    def close():
        if busy:
            messagebox.showinfo("正在重建", "请等待检查完成，避免中断渲染。")
        elif not reply.get("1.0", "end-1c").strip() or messagebox.askyesno(
            "关闭窗口？",
            "关闭后窗口中的输入会消失。尚未保存请选“否”，再点“另存原回答”。确定关闭？",
            default="no",
        ):
            root.destroy()

    ttk.Button(frame, text="1  复制中轴题，发到豆包普通聊天", command=copy_prompt).pack(
        anchor="w"
    )
    row = ttk.Frame(frame)
    row.pack(fill="x", pady=(12, 4))
    ttk.Label(row, text="2  粘贴完整回答（Ctrl+V），建议先另存").pack(side="left")
    ttk.Button(row, text="另存原回答…", command=save_reply).pack(side="right")
    reply = ScrolledText(frame, width=78, height=12, wrap="char")
    reply.pack(fill="both", expand=True)
    bar = ttk.Frame(frame)
    bar.pack(fill="x", pady=8)
    check = ttk.Button(bar, text="3  校验中轴分镜", command=validate)
    check.pack(side="left")
    options = [
        ttk.Button(bar, text="修改回答", command=edit),
        ttk.Radiobutton(bar, text="快速 1440×900", variable=quality, value="quick"),
        ttk.Radiobutton(bar, text="高清 2880×1800", variable=quality, value="final"),
        ttk.Radiobutton(bar, text="展映 3840×2400", variable=quality, value="exhibit"),
    ]
    for button in options:
        button.pack(side="left", padx=5)
    ttk.Label(frame, textvariable=status, wraplength=560, justify="left").pack(
        anchor="w", pady=6
    )
    controls = ttk.Frame(frame)
    controls.pack(fill="x")
    launch = ttk.Button(
        controls,
        text="4  选择 Blender → 选择保存位置（确认即开始重建）…",
        command=start,
    )
    launch.pack(side="left")
    open_buttons = [
        ttk.Button(controls, text="打开课件", command=open_result),
        ttk.Button(controls, text="打开文件夹", command=lambda: open_result(True)),
    ]
    for button in open_buttons:
        button.pack(side="left", padx=(8, 0))
    clear_result()
    options.append(launch)
    for button in options:
        button.configure(state="disabled")
    ttk.Label(frame, text=f"当前 Python：{sys.executable}", wraplength=560).pack(
        anchor="w", pady=4
    )
    root.protocol("WM_DELETE_WINDOW", close)
    root.mainloop()


if __name__ == "__main__":
    main()

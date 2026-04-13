#!/usr/bin/env python3
"""
vitality-cell — 终端能量电池小工具
"""

import json
import os
import sys
from datetime import datetime, date

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.table import Table
from rich.columns import Columns
from rich import box

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")

console = Console()


# ── 数据层 ────────────────────────────────────────────────────────────────────

def load_data() -> list[dict]:
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def save_data(records: list[dict]) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


def add_record(records: list[dict], energy: int, note: str) -> None:
    records.append({
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "energy": energy,
        "note": note,
    })
    save_data(records)


# ── 渲染层 ────────────────────────────────────────────────────────────────────

def energy_color(pct: int) -> str:
    if pct <= 30:
        return "red"
    elif pct <= 60:
        return "yellow"
    else:
        return "green"


def status_label(pct: int) -> str:
    if pct >= 90:
        return "满血沸腾 ⚡"
    elif pct >= 61:
        return "状态良好 ✓"
    elif pct >= 31:
        return "撑着呢  ~"
    elif pct >= 16:
        return "有点累了 ..."
    else:
        return "快没电了 !"


def render_battery(pct: int) -> Text:
    """渲染横向电池图示，10 格，每格 10%。"""
    color = energy_color(pct)
    filled = pct // 10
    remainder = pct % 10  # 0-9，判断是否有半格

    t = Text()
    t.append("┤", style="bold white")

    for i in range(10):
        block_min = i * 10      # 该格代表的能量下限
        if pct >= block_min + 10:
            # 完整格
            t.append("██", style=f"bold {color}")
        elif pct > block_min:
            # 部分格（用░表示）
            t.append("▒░", style=f"bold {color}")
        else:
            # 空格
            t.append("░░", style="dim white")
        if i < 9:
            t.append("│", style="dim white")

    t.append("├╸", style="bold white")  # 电池正极凸起
    return t


def render_sparkline(today_records: list[dict]) -> Text:
    """把今日能量值映射到 unicode 块字符折线。"""
    bars = " ▁▂▃▄▅▆▇█"  # index 0=空, 1-8 对应能量段
    t = Text()
    for rec in today_records:
        e = rec["energy"]
        idx = max(1, min(8, (e * 8) // 100 + 1))
        color = energy_color(e)
        t.append(bars[idx], style=color)
    return t


def render_main(records: list[dict], energy: int) -> None:
    """清屏并重新渲染主界面。"""
    console.clear()

    color = energy_color(energy)
    label = status_label(energy)

    # ── 电池区 ────────────────────────────────────────────────────────────────
    battery_line = render_battery(energy)

    pct_text = Text()
    pct_text.append(f" {energy:3d}%", style=f"bold {color}")
    pct_text.append(f"  {label}", style=f"bold {color}")

    battery_display = Text()
    battery_display.append_text(battery_line)
    battery_display.append_text(pct_text)

    battery_panel = Panel(
        battery_display,
        title="[bold white]⚡ 能量电池[/]",
        border_style=color,
        padding=(1, 2),
        expand=False,
    )

    # ── 今日曲线区 ─────────────────────────────────────────────────────────────
    today_str = date.today().isoformat()
    today_records = [r for r in records if r["timestamp"].startswith(today_str)]

    if today_records:
        avg = sum(r["energy"] for r in today_records) / len(today_records)
        spark = render_sparkline(today_records)
        curve_text = Text()
        curve_text.append("  ")
        curve_text.append_text(spark)
        curve_text.append(f"   今日均值: ", style="dim")
        curve_text.append(f"{avg:.0f}%", style=f"bold {energy_color(int(avg))}")
        curve_text.append(f"  ({len(today_records)} 条记录)", style="dim")
    else:
        curve_text = Text("今天还没有记录", style="dim italic")

    curve_panel = Panel(
        curve_text,
        title="[bold white]今日能量曲线[/]",
        border_style="dim",
        padding=(0, 2),
        expand=False,
    )

    # ── 快捷键区 ──────────────────────────────────────────────────────────────
    key_table = Table.grid(padding=(0, 2))
    key_table.add_column(style="bold cyan", no_wrap=True)
    key_table.add_column(style="white")
    key_table.add_column(style="bold cyan", no_wrap=True)
    key_table.add_column(style="white")

    key_table.add_row("[F]", "满血 100%", "[+]", "增加 5%")
    key_table.add_row("[O]", "OK   60%",  "[-]", "减少 5%")
    key_table.add_row("[E]", "耗尽  15%", "[S]", "精确设置")
    key_table.add_row("[H]", "历史记录",  "[Q]", "退出")

    key_panel = Panel(
        key_table,
        title="[bold white]操作[/]",
        border_style="dim",
        padding=(0, 2),
        expand=False,
    )

    console.print()
    console.print(battery_panel)
    console.print(curve_panel)
    console.print(key_panel)
    console.print()


def render_history(records: list[dict]) -> None:
    """显示最近 10 条历史记录。"""
    console.clear()
    recent = records[-10:][::-1]  # 最新的在最前

    table = Table(
        title="最近记录",
        box=box.ROUNDED,
        border_style="dim",
        show_lines=True,
    )
    table.add_column("时间", style="dim", no_wrap=True)
    table.add_column("能量", justify="right", no_wrap=True)
    table.add_column("注记", style="white")

    for r in recent:
        ts = r["timestamp"].replace("T", "  ")
        e = r["energy"]
        color = energy_color(e)
        bar = "█" * (e // 10) + "░" * (10 - e // 10)
        energy_cell = Text()
        energy_cell.append(f"{e:3d}% ", style=f"bold {color}")
        energy_cell.append(bar, style=color)
        table.add_row(ts, energy_cell, r.get("note") or "—")

    console.print()
    console.print(table)
    console.print()
    console.input("[dim]按 Enter 返回...[/]")


# ── 主循环 ────────────────────────────────────────────────────────────────────

def ask_note() -> str:
    console.print("[dim]心情注记（直接回车跳过）：[/] ", end="")
    try:
        return input().strip()
    except (EOFError, KeyboardInterrupt):
        return ""


def ask_energy() -> int | None:
    console.print("[dim]输入能量值 (0-100)：[/] ", end="")
    try:
        val = input().strip()
        n = int(val)
        if 0 <= n <= 100:
            return n
        console.print("[red]请输入 0-100 的整数[/]")
    except (ValueError, EOFError, KeyboardInterrupt):
        console.print("[red]输入无效[/]")
    return None


def clamp(v: int, lo: int = 0, hi: int = 100) -> int:
    return max(lo, min(hi, v))


def main() -> None:
    records = load_data()
    # 启动时读取最后一条记录的能量，默认 80
    energy = records[-1]["energy"] if records else 80

    while True:
        render_main(records, energy)

        console.print("[bold]> [/]", end="")
        try:
            cmd = input().strip().upper()
        except (EOFError, KeyboardInterrupt):
            cmd = "Q"

        if cmd == "Q":
            console.print("[dim]再见！[/]")
            sys.exit(0)

        elif cmd == "H":
            if records:
                render_history(records)
            else:
                console.print("[dim]暂无历史记录，按 Enter 继续...[/]")
                input()
            continue

        elif cmd == "F":
            energy = 100
        elif cmd == "O":
            energy = 60
        elif cmd == "E":
            energy = 15
        elif cmd == "+":
            energy = clamp(energy + 5)
        elif cmd == "-":
            energy = clamp(energy - 5)
        elif cmd == "S":
            val = ask_energy()
            if val is None:
                continue
            energy = val
        else:
            # 未识别命令，继续循环（重新渲染）
            continue

        # 记录变更
        note = ask_note()
        add_record(records, energy, note)


if __name__ == "__main__":
    main()

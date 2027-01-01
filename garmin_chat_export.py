"""Small Tkinter app for exporting Garmin Connect activities for ChatGPT."""

from __future__ import annotations

import csv
import json
import os
import threading
from datetime import date, datetime, timedelta
from pathlib import Path
from tkinter import BooleanVar, StringVar, Tk, Toplevel, filedialog, messagebox, ttk


APP_NAME = "GARMIN-data-downloader"
TOKEN_DIR = Path(os.getenv("APPDATA", str(Path.home()))) / "Garmin Chat Export" / "tokens"


def activity_date(item: dict) -> str:
    value = item.get("startTimeLocal") or item.get("startTimeGMT") or item.get("beginTimestamp")
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value / 1000).date().isoformat()
    if isinstance(value, str):
        return value[:10]
    return ""


def display_activity(item: dict) -> dict:
    """Keep useful fields with stable names and retain the original record."""
    return {
        "date": activity_date(item),
        "name": item.get("activityName"),
        "type": (item.get("activityType") or {}).get("typeKey") if isinstance(item.get("activityType"), dict) else item.get("activityType"),
        "duration_seconds": item.get("duration") or item.get("movingDuration"),
        "distance_meters": item.get("distance"),
        "calories_kcal": item.get("calories"),
        "average_heart_rate_bpm": item.get("averageHR") or item.get("avgHr"),
        "maximum_heart_rate_bpm": item.get("maxHR") or item.get("maxHr"),
        "average_stride_length_cm": item.get("avgStrideLength"),
        "average_pace_seconds_per_km": item.get("averageSpeed") and (1000 / item["averageSpeed"]),
        "elevation_gain_meters": item.get("elevationGain"),
        "activity_id": item.get("activityId"),
        "original": item,
    }


def save_exports(records: list[dict], target: Path, start: str, end: str) -> list[Path]:
    target.mkdir(parents=True, exist_ok=True)
    normalized = [display_activity(item) for item in records]
    payload = {
        "source": "Garmin Connect",
        "exported_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "date_range": {"from": start, "to": end},
        "activity_count": len(normalized),
        "units": {"distance": "meters", "duration": "seconds", "pace": "seconds_per_km", "elevation": "meters", "average_stride_length": "centimeters"},
        "activities": normalized,
    }
    json_path = target / "garmin_activities.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    md_path = target / "garmin_activities_for_chatgpt.md"
    lines = [
        "# Garmin Connect 活動履歴",
        "",
        f"- 期間: {start} 〜 {end}",
        f"- 活動件数: {len(normalized)}",
        "- 単位: 距離 km、時間 min、心拍 bpm、高度 m",
        "- `—` はGarminから値を取得できなかった項目です。",
        "",
        "| 日付 | 活動名 | 種類 | 距離 (km) | 時間 (min) | 平均心拍 (bpm) | 最大心拍 (bpm) | 上昇高度 (m) |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for a in normalized:
        dist = f"{a['distance_meters'] / 1000:.2f}" if isinstance(a["distance_meters"], (int, float)) else "—"
        duration = f"{a['duration_seconds'] / 60:.1f}" if isinstance(a["duration_seconds"], (int, float)) else "—"
        vals = [a["date"] or "—", str(a["name"] or "—").replace("|", "\\|"), str(a["type"] or "—"), dist, duration, a["average_heart_rate_bpm"] or "—", a["maximum_heart_rate_bpm"] or "—", a["elevation_gain_meters"] or "—"]
        lines.append("| " + " | ".join(map(str, vals)) + " |")
    lines += ["", "## 分析メモ", "", "JSONファイルには同じ活動一覧とGarminが返した元データを含みます。欠けている値は、その活動でGarminから取得できなかった項目です。"]
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    csv_path = target / "garmin_activities.csv"
    columns = ["date", "name", "type", "distance_meters", "duration_seconds", "calories_kcal", "average_heart_rate_bpm", "maximum_heart_rate_bpm", "average_stride_length_cm", "average_pace_seconds_per_km", "elevation_gain_meters", "activity_id"]
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows({key: a.get(key) for key in columns} for a in normalized)
    return [md_path, json_path, csv_path]


class App:
    def __init__(self, root: Tk):
        self.root = root
        root.title(APP_NAME)
        root.geometry("640x390")
        root.minsize(580, 350)
        self.email = StringVar()
        self.password = StringVar()
        self.start = StringVar(value=(date.today() - timedelta(days=30)).isoformat())
        self.end = StringVar(value=date.today().isoformat())
        self.output = StringVar(value=str(Path.home() / "Documents" / "Garmin Chat Export"))
        self.remember = BooleanVar(value=True)
        self.status = StringVar(value="期間を選んで「取得して保存」を押してください。")
        self.build()

    def build(self):
        frame = ttk.Frame(self.root, padding=18)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)
        ttk.Label(frame, text="Garmin Connectログインメール").grid(row=0, column=0, sticky="w", pady=5)
        ttk.Entry(frame, textvariable=self.email, width=42).grid(row=0, column=1, sticky="ew", pady=5)
        ttk.Label(frame, text="パスワード").grid(row=1, column=0, sticky="w", pady=5)
        ttk.Entry(frame, textvariable=self.password, show="●").grid(row=1, column=1, sticky="ew", pady=5)
        ttk.Label(frame, text="開始日 (YYYY-MM-DD)").grid(row=2, column=0, sticky="w", pady=5)
        ttk.Entry(frame, textvariable=self.start).grid(row=2, column=1, sticky="ew", pady=5)
        ttk.Label(frame, text="終了日 (YYYY-MM-DD)").grid(row=3, column=0, sticky="w", pady=5)
        ttk.Entry(frame, textvariable=self.end).grid(row=3, column=1, sticky="ew", pady=5)
        ttk.Label(frame, text="保存先").grid(row=4, column=0, sticky="w", pady=5)
        out = ttk.Frame(frame)
        out.grid(row=4, column=1, sticky="ew", pady=5)
        out.columnconfigure(0, weight=1)
        ttk.Entry(out, textvariable=self.output).grid(row=0, column=0, sticky="ew")
        ttk.Button(out, text="選択…", command=self.choose_folder).grid(row=0, column=1, padx=(6, 0))
        ttk.Checkbutton(frame, text="次回ログイン用トークンをこのPCに保存する", variable=self.remember).grid(row=5, column=1, sticky="w", pady=7)
        self.button = ttk.Button(frame, text="取得して保存", command=self.start_export)
        self.button.grid(row=6, column=1, sticky="e", pady=12)
        chart_actions = ttk.Frame(frame)
        chart_actions.grid(row=6, column=0, sticky="w", pady=12)
        ttk.Button(chart_actions, text="10〜11 km", command=self.show_10k_chart).pack(side="left")
        ttk.Button(chart_actions, text="ハーフ", command=self.show_half_marathon_chart).pack(side="left", padx=(6, 0))
        ttk.Button(chart_actions, text="フル", command=self.show_full_marathon_chart).pack(side="left", padx=(6, 0))
        self.progress = ttk.Progressbar(frame, mode="indeterminate")
        self.progress.grid(row=7, column=0, columnspan=2, sticky="ew", pady=4)
        ttk.Label(frame, textvariable=self.status, wraplength=590).grid(row=8, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Label(frame, text="保存されるファイル: Markdown要約、詳細JSON、CSV", foreground="#555").grid(row=9, column=0, columnspan=2, sticky="w", pady=6)

    def choose_folder(self):
        chosen = filedialog.askdirectory(initialdir=self.output.get())
        if chosen:
            self.output.set(chosen)

    def show_half_marathon_chart(self):
        self.show_distance_chart("ハーフ相当", 20.5, 21.5, "garmin_half_marathon_trend.png")

    def show_full_marathon_chart(self):
        self.show_distance_chart("フル相当", 40.5, 44.0, "garmin_full_marathon_trend.png")

    def show_10k_chart(self):
        self.show_distance_chart("10〜11 km", 10.0, 11.0, "garmin_10k_trend.png", pace_per_km=True)

    def show_distance_chart(self, race_name: str, min_distance_km: float, max_distance_km: float, image_filename: str, pace_per_km: bool = False):
        try:
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
            from matplotlib.dates import AutoDateLocator, ConciseDateFormatter, date2num
            from matplotlib import font_manager, rcParams
            from matplotlib.figure import Figure
            from matplotlib.ticker import FuncFormatter
        except ImportError:
            messagebox.showerror(
                "グラフ機能を利用できません",
                "matplotlibがインストールされていません。READMEの手順でrequirements.txtをインストールしてください。",
            )
            return

        json_path = Path(self.output.get()).expanduser() / "garmin_activities.json"
        if not json_path.is_file():
            selected = filedialog.askopenfilename(
                title="Garmin活動履歴JSONを選択",
                initialdir=self.output.get(),
                filetypes=[("JSONファイル", "garmin_activities.json"), ("すべてのJSON", "*.json")],
            )
            if not selected:
                return
            json_path = Path(selected)
        try:
            payload = json.loads(json_path.read_text(encoding="utf-8"))
            activities = payload.get("activities", [])
        except (OSError, json.JSONDecodeError, AttributeError) as exc:
            messagebox.showerror("ファイルを読めません", f"活動履歴JSONを読み込めませんでした。\n\n{exc}")
            return

        min_distance_m = min_distance_km * 1000
        max_distance_m = max_distance_km * 1000
        candidates = []
        for activity in activities:
            kind = str(activity.get("type") or "").lower()
            distance = activity.get("distance_meters")
            duration = activity.get("duration_seconds")
            date_text = activity.get("date")
            if (
                "run" in kind
                and isinstance(distance, (int, float))
                and min_distance_m <= distance <= max_distance_m
                and isinstance(duration, (int, float))
                and duration > 0
                and date_text
            ):
                try:
                    candidates.append((
                        date.fromisoformat(date_text),
                        duration,
                        distance,
                        activity.get("name") or "ランニング",
                        activity.get("average_heart_rate_bpm"),
                        activity.get("maximum_heart_rate_bpm"),
                        activity.get("average_stride_length_cm")
                        or (activity.get("original") or {}).get("avgStrideLength"),
                    ))
                except ValueError:
                    continue
        candidates.sort(key=lambda item: item[0])
        if not candidates:
            messagebox.showinfo(
                "対象の記録がありません",
                f"選択した履歴に、{min_distance_km:g}〜{max_distance_km:g} kmのランニング記録が見つかりませんでした。\n取得期間を広げて再取得してください。",
            )
            return

        # Prefer Windows' installed Japanese fonts to avoid missing-glyph squares.
        available_fonts = {font.name for font in font_manager.fontManager.ttflist}
        for font_name in ("Yu Gothic", "Meiryo", "Noto Sans JP", "MS Gothic"):
            if font_name in available_fonts:
                rcParams["font.family"] = font_name
                break
        rcParams["axes.unicode_minus"] = False

        def graph_value(item):
            return item[1] * 1000 / item[2] if pace_per_km else item[1]

        def format_pace(seconds_per_km):
            minutes, seconds = divmod(int(round(seconds_per_km)), 60)
            return f"{minutes}:{seconds:02d}"

        figure = Figure(figsize=(10, 8.2), dpi=100, constrained_layout=True)
        axis_time, axis_hr, axis_stride = figure.subplots(3, 1, sharex=True, gridspec_kw={"height_ratios": [1.45, 1, 1]})
        dates = [item[0] for item in candidates]
        times = [graph_value(item) for item in candidates]
        axis_time.plot(dates, times, marker="o", markersize=5, linewidth=1.4, color="#1769aa", alpha=0.8, label="活動記録")
        axis_hr.plot(
            dates,
            [item[4] if isinstance(item[4], (int, float)) else float("nan") for item in candidates],
            marker="o", markersize=4, linewidth=1.2, color="#c0392b", alpha=0.85,
        )
        axis_stride.plot(
            dates,
            [item[6] if isinstance(item[6], (int, float)) else float("nan") for item in candidates],
            marker="o", markersize=4, linewidth=1.2, color="#16846b", alpha=0.85,
        )

        # Mark and label only one point per year to keep dense histories readable.
        best_by_year = {}
        for item in candidates:
            year = item[0].year
            if year not in best_by_year or graph_value(item) < graph_value(best_by_year[year]):
                best_by_year[year] = item
        yearly_bests = list(best_by_year.values())
        axis_time.scatter(
            [item[0] for item in yearly_bests],
            [graph_value(item) for item in yearly_bests],
            marker="*", s=100, color="#d35400", zorder=4, label="年ごとの最速記録",
        )
        for index, (day, seconds, distance, _name, _average_hr, _maximum_hr, _stride_cm) in enumerate(yearly_bests):
            if pace_per_km:
                metric_text = f"{format_pace(graph_value(yearly_bests[index]))}/km"
            else:
                hrs, remainder = divmod(int(seconds), 3600)
                mins, secs = divmod(remainder, 60)
                metric_text = f"{hrs}:{mins:02d}:{secs:02d}"
            label = f"{day:%m/%d}  {metric_text}\n{distance / 1000:.2f} km"
            vertical_offset = 18 if index % 2 == 0 else -38
            axis_time.annotate(
                label,
                (day, graph_value(yearly_bests[index])),
                xytext=(0, vertical_offset),
                textcoords="offset points",
                ha="center",
                va="bottom" if vertical_offset > 0 else "top",
                fontsize=8,
                bbox={"boxstyle": "round,pad=0.25", "fc": "white", "ec": "none", "alpha": 0.82},
                arrowprops={"arrowstyle": "-", "color": "#d35400", "lw": 0.7},
            )
        axis_time.set_title(f"{race_name}（{min_distance_km:g}〜{max_distance_km:g} km）の" + ("平均ペース・心拍・歩幅" if pace_per_km else "タイム・心拍・歩幅"), pad=14)
        axis_time.set_ylabel("平均ペース (分/km)" if pace_per_km else "タイム")
        axis_time.yaxis.set_major_formatter(FuncFormatter((lambda value, _pos: format_pace(value)) if pace_per_km else (lambda value, _pos: f"{int(value // 3600)}:{int(value % 3600 // 60):02d}")))
        if pace_per_km:
            axis_time.set_yticks(range(0, 601, 60))
        else:
            axis_time.invert_yaxis()
        axis_time.grid(True, alpha=0.3)
        axis_time.legend(loc="best", frameon=False)
        axis_hr.set_ylabel("平均心拍 (bpm)")
        axis_hr.grid(True, alpha=0.3)
        axis_stride.set_ylabel("平均歩幅 (cm)")
        axis_stride.set_xlabel("記録日")
        axis_stride.grid(True, alpha=0.3)
        locator = AutoDateLocator()
        axis_stride.xaxis.set_major_locator(locator)
        axis_stride.xaxis.set_major_formatter(ConciseDateFormatter(locator))
        for chart_axis in (axis_time, axis_hr, axis_stride):
            chart_axis.margins(x=0.08)
        axis_time.margins(y=0 if pace_per_km else 0.24)
        if pace_per_km:
            axis_time.set_ylim(0, 600)
        axis_hr.margins(y=0.12)
        axis_stride.margins(y=0.12)

        chart_window = Toplevel(self.root)
        chart_window.title(f"{race_name}のタイム推移")
        chart_window.geometry("1000x900")
        canvas = FigureCanvasTkAgg(figure, master=chart_window)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        NavigationToolbar2Tk(canvas, chart_window)

        hover_boxes = {}
        metric_for_axis = {
            axis_time: graph_value,
            axis_hr: lambda item: item[4],
            axis_stride: lambda item: item[6],
        }
        for chart_axis in metric_for_axis:
            hover_box = chart_axis.annotate(
                "",
                xy=(0, 0),
                xytext=(12, 12),
                textcoords="offset points",
                bbox={"boxstyle": "round,pad=0.45", "fc": "#fffbe6", "ec": "#555555", "alpha": 0.97},
                arrowprops={"arrowstyle": "->", "color": "#444444"},
                fontsize=9,
                zorder=10,
            )
            hover_box.set_clip_on(True)
            hover_box.set_visible(False)
            hover_boxes[chart_axis] = hover_box

        def show_nearby_activity(event):
            chart_axis = event.inaxes
            if chart_axis not in metric_for_axis or event.x is None or event.y is None:
                return
            metric = metric_for_axis[chart_axis]
            available = [(index, item, metric(item)) for index, item in enumerate(candidates) if isinstance(metric(item), (int, float))]
            if not available:
                return
            point_pixels = chart_axis.transData.transform([(date2num(item[0]), value) for _, item, value in available])
            distances_squared = [
                (point[0] - event.x) ** 2 + (point[1] - event.y) ** 2
                for point in point_pixels
            ]
            closest_index = min(range(len(distances_squared)), key=distances_squared.__getitem__)
            if distances_squared[closest_index] > 18 ** 2:
                return

            for other_axis, other_box in hover_boxes.items():
                if other_axis is not chart_axis:
                    other_box.set_visible(False)
            _index, selected, hovered_value = available[closest_index]
            day, seconds, distance, name, average_hr, maximum_hr, stride_cm = selected
            hours, remainder = divmod(int(seconds), 3600)
            minutes, secs = divmod(remainder, 60)
            details = [
                day.strftime("%Y-%m-%d"),
                str(name),
                f"タイム  {hours}:{minutes:02d}:{secs:02d}",
                f"距離  {distance / 1000:.2f} km",
            ]
            if pace_per_km:
                details.append(f"平均ペース  {format_pace(graph_value(selected))}/km")
            if isinstance(average_hr, (int, float)):
                details.append(f"平均心拍  {average_hr:.0f} bpm")
            if isinstance(maximum_hr, (int, float)):
                details.append(f"最大心拍  {maximum_hr:.0f} bpm")
            if isinstance(stride_cm, (int, float)):
                details.append(f"平均歩幅  {stride_cm:.1f} cm")
            hover_box = hover_boxes[chart_axis]
            hover_box.xy = (day, hovered_value)
            pixel_x, pixel_y = chart_axis.transData.transform((date2num(day), hovered_value))
            axis_bounds = chart_axis.bbox
            place_left = pixel_x > axis_bounds.x1 - 250
            place_below = pixel_y > axis_bounds.y1 - 115
            offset_x = -14 if place_left else 14
            offset_y = -14 if place_below else 14
            hover_box.set_position((offset_x, offset_y))
            hover_box.set_ha("right" if place_left else "left")
            hover_box.set_va("top" if place_below else "bottom")
            hover_box.set_text("\n".join(details))
            hover_box.set_visible(True)
            canvas.draw_idle()

        canvas.mpl_connect("motion_notify_event", show_nearby_activity)
        image_path = json_path.parent / image_filename
        figure.savefig(image_path, dpi=150)
        ttk.Label(chart_window, text=f"グラフ画像を保存しました: {image_path}").pack(anchor="w", padx=8, pady=5)

    def start_export(self):
        try:
            start = date.fromisoformat(self.start.get().strip())
            end = date.fromisoformat(self.end.get().strip())
            if start > end:
                raise ValueError("開始日は終了日より前にしてください。")
        except ValueError as exc:
            messagebox.showerror("日付を確認してください", str(exc))
            return
        if not self.email.get().strip():
            messagebox.showerror("入力が必要です", "Garmin Connectのログインメールを入力してください。")
            return
        email = self.email.get().strip()
        password = self.password.get()
        output = self.output.get()
        remember = self.remember.get()
        self.button.configure(state="disabled")
        self.progress.start(10)
        self.status.set("Garmin Connectに接続しています…")
        threading.Thread(target=self.fetch, args=(start, end, email, password, output, remember), daemon=True).start()

    def fetch(self, start: date, end: date, email: str, password: str, output: str, remember: bool):
        try:
            from garminconnect import Garmin

            client = Garmin(email, password)
            token_dir = str(TOKEN_DIR) if remember else None
            client.login(token_dir)
            records = []
            offset = 0
            while True:
                page = client.get_activities(start=offset, limit=100)
                if not page:
                    break
                if isinstance(page, dict):
                    page = page.get("activities", page.get("activityList", []))
                if not isinstance(page, list):
                    raise RuntimeError("Garminから予想外の形式の応答が返りました。")
                stop = False
                for item in page:
                    when = activity_date(item)
                    if when and when < start.isoformat():
                        stop = True
                        break
                    if when and start.isoformat() <= when <= end.isoformat():
                        records.append(item)
                if stop or len(page) < 100:
                    break
                offset += len(page)
            paths = save_exports(records, Path(output).expanduser(), start.isoformat(), end.isoformat())
            self.root.after(0, lambda: self.done(records, paths))
        except Exception as exc:
            self.root.after(0, lambda err=str(exc): self.failed(err))

    def done(self, records, paths):
        self.progress.stop()
        self.button.configure(state="normal")
        self.password.set("")
        self.status.set(f"{len(records)}件を書き出しました。保存先: {paths[0].parent}")
        messagebox.showinfo("完了", f"{len(records)}件の活動を保存しました。\n\nChatGPTに添付する場合は、まず次のファイルを使ってください。\n{paths[0]}")

    def failed(self, error):
        self.progress.stop()
        self.button.configure(state="normal")
        self.status.set("取得に失敗しました。")
        messagebox.showerror("取得エラー", f"データを取得できませんでした。\n\n{error}\n\n二段階認証が有効な場合は、ライブラリ側の追加認証が必要になることがあります。")


if __name__ == "__main__":
    window = Tk()
    App(window)
    window.mainloop()





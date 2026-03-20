import os
import numpy as np
from PyQt5.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, 
                             QSplitter, QListWidget, QPushButton, QLabel, 
                             QFileDialog, QMessageBox, QTableWidgetItem, QAbstractItemView)
from PyQt5.QtCore import Qt

from gui.components.method_dialog import MethodDialog
from gui.components.plot_canvas import PlotCanvas
from gui.components.table_view import IntegrationTable

from core.parser import read_chemstation_ch
from core.integrator import integrate_by_windows
from core.exporter import batch_process_to_excel
from gui.components.analysis_dialog import AnalysisDialog

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GC Analyzer Pro - 终极定制版")
        self.resize(1300, 850)
        self.current_master_dir = ""
        self.current_folder_path = ""
        self.cached_raw_data = []
        self.integration_windows = [] 
        self.init_ui()
        self.connect_signals()

    def init_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout(main_widget)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        self.btn_open_dir = QPushButton("1. 打开总测试目录 (.D)")
        self.file_list = QListWidget()
        self.file_list.setSelectionMode(QAbstractItemView.ExtendedSelection) 
        
        self.btn_set_method = QPushButton("⚙️ 2. 设置积分方法")
        self.btn_set_method.setStyleSheet("padding: 10px; font-weight: bold;")
        self.btn_batch_process = QPushButton("🚀 3. 导出选中数据至 Excel")
        self.btn_quick_analysis = QPushButton("📊 快速分析趋势图 (转化率/选择性)")
        self.btn_quick_analysis.setStyleSheet("background-color: #FF9800; color: white; padding: 10px; font-weight: bold;")
        self.btn_batch_process.setStyleSheet("background-color: #4CAF50; color: white; padding: 12px; font-weight: bold;")

        left_layout.addWidget(self.btn_open_dir)
        left_layout.addWidget(QLabel("数据列表 (支持 Ctrl/Shift 多选):"))
        left_layout.addWidget(self.file_list)
        left_layout.addWidget(self.btn_set_method)
        left_layout.addWidget(self.btn_quick_analysis)
        left_layout.addWidget(self.btn_batch_process)

        right_splitter = QSplitter(Qt.Vertical)
        self.plot_canvas = PlotCanvas()
        self.integration_table = IntegrationTable()
        right_splitter.addWidget(self.plot_canvas)
        right_splitter.addWidget(self.integration_table)
        right_splitter.setSizes([650, 200])

        main_splitter = QSplitter(Qt.Horizontal)
        main_splitter.addWidget(left_panel)
        main_splitter.addWidget(right_splitter)
        main_splitter.setSizes([300, 1000])
        main_layout.addWidget(main_splitter)

    def connect_signals(self):
        self.btn_open_dir.clicked.connect(self.open_master_directory)
        self.file_list.itemClicked.connect(self.on_file_selected)
        self.btn_set_method.clicked.connect(self.open_method_dialog)
        self.btn_batch_process.clicked.connect(self.run_batch_export)
        self.btn_quick_analysis.clicked.connect(self.run_quick_analysis)

    def open_master_directory(self):
        folder = QFileDialog.getExistingDirectory(self, "选择存放测试数据的总目录")
        if folder:
            self.current_master_dir = folder
            self.file_list.clear()
            for item in os.listdir(folder):
                if item.lower().endswith('.d'):
                    self.file_list.addItem(item)

    def open_method_dialog(self):
        dialog = MethodDialog(self.integration_windows, self)
        if dialog.exec_():
            self.integration_windows = dialog.get_windows()
            self.recalculate_and_plot()

    def on_file_selected(self, item):
        self.current_folder_path = os.path.join(self.current_master_dir, item.text())
        self.load_raw_data()

    def load_raw_data(self):
        if not self.current_folder_path: return
        ch_files = [f for f in os.listdir(self.current_folder_path) if f.lower().endswith('.ch')]
        self.cached_raw_data = []

        for ch_file in ch_files:
            try:
                chrom = read_chemstation_ch(os.path.join(self.current_folder_path, ch_file))
                
                # 【核心修改点】：在读取底层物理数据后，直接放大 10^6 倍，匹配安捷伦官方显示量级！
                scaled_intensity = chrom.intensity * 1e6
                
                self.cached_raw_data.append({
                    "name": ch_file, 
                    "time": chrom.retention_time, 
                    "intensity": scaled_intensity, 
                    "error": None
                })
            except Exception as e:
                self.cached_raw_data.append({"name": ch_file, "error": str(e)})

        self.recalculate_and_plot()

    def recalculate_and_plot(self):
        if not self.cached_raw_data: return
        processed_data = []
        for raw in self.cached_raw_data:
            if raw.get("error"):
                processed_data.append(raw)
                continue
            
            channel_name = raw["name"].replace('.ch', '')
            peaks_info = integrate_by_windows(raw["time"], raw["intensity"], self.integration_windows, channel_name)
            
            processed_data.append({
                "name": raw["name"], "time": raw["time"], "intensity": raw["intensity"],
                "peaks": peaks_info, "error": None
            })

        self.update_ui_plot(processed_data)
        self.update_ui_table(processed_data)

    def update_ui_plot(self, processed_data):
        fig = self.plot_canvas.figure
        fig.clear()
        num_plots = len(processed_data)
        if num_plots == 0: return
            
        axs = fig.subplots(num_plots, 1, sharex=True)
        if num_plots == 1: axs = [axs]

        for i, data in enumerate(processed_data):
            ax = axs[i]
            ch_name = data["name"]

            if data["error"]:
                ax.text(0.5, 0.5, f"读取失败: {data['error']}", ha='center', va='center', color='red')
                ax.set_title(ch_name, loc='right', fontsize=10)
                continue

            ax.plot(data["time"], data["intensity"], label=ch_name, color='#1f77b4', linewidth=1.2)
            ax.set_ylabel("Intensity")
            ax.set_title(ch_name, loc='right', fontsize=10)

            for pk in data["peaks"]:
                ax.plot(pk["x_peak"], pk["baseline_y"], color='gray', linestyle='--', linewidth=1.0)
                ax.fill_between(pk["x_peak"], pk["baseline_y"], pk["y_peak"], color='gray', alpha=0.3)
                ax.plot(pk["rt"], pk["raw_height"], "x", color='red', markersize=6)
                
                # 【修改点】：取消科学计数法，改回清爽的保留两位小数
                label_text = f"{pk['species']}\nA: {pk['area']:.2f}\nH: {pk['height']:.2f}"
                ax.text(pk["rt"], pk["raw_height"], label_text, color='red', fontsize=8, va='bottom', ha='center')

        axs[-1].set_xlabel("Retention Time (min)")
        fig.tight_layout()
        self.plot_canvas.canvas.draw()

    def update_ui_table(self, processed_data):
        table = self.integration_table.table
        table.setRowCount(0)
        current_row = 0
        for data in processed_data:
            if data["error"]: continue
            ch_name_short = data["name"].replace('.ch', '')
            for pk in data["peaks"]:
                table.insertRow(current_row)
                table.setItem(current_row, 0, QTableWidgetItem(ch_name_short))
                table.setItem(current_row, 1, QTableWidgetItem(pk["species"]))
                table.setItem(current_row, 2, QTableWidgetItem(f"{pk['rt']:.3f}"))
                table.setItem(current_row, 3, QTableWidgetItem(f"{pk['height']:.2f}"))
                table.setItem(current_row, 4, QTableWidgetItem(f"{pk['area']:.2f}"))
                
                # 【新增】第五列填入面积占比，保留两位小数
                table.setItem(current_row, 5, QTableWidgetItem(f"{pk['area_percent']:.2f}"))
                # 响应因子顺延到第六列
                table.setItem(current_row, 6, QTableWidgetItem(str(pk["rf"])))
                
                current_row += 1

    def run_batch_export(self):
        selected_items = self.file_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "提示", "请先在列表中选中（按住 Ctrl/Shift 可多选）需要导出的数据！")
            return
            
        selected_folders = [item.text() for item in selected_items]
        path, _ = QFileDialog.getSaveFileName(self, "导出选中数据", "批量积分结果.xlsx", "Excel Files (*.xlsx)")
        
        if path:
            try:
                count = batch_process_to_excel(self.current_master_dir, selected_folders, path, self.integration_windows)
                QMessageBox.information(self, "完成", f"批量处理成功！已导出 {count} 个文件的数据。")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导出失败: {str(e)}")
    def run_quick_analysis(self):
        selected_items = self.file_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "提示", "请先在列表中按住 Ctrl/Shift 选中要分析的数据！")
            return
            
        selected_folders = [item.text() for item in selected_items]
        
        # 呼出快速分析窗口
        dialog = AnalysisDialog(self.current_master_dir, selected_folders, self.integration_windows, self)
        dialog.exec_()
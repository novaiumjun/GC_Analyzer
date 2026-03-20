import os
import numpy as np
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QPushButton, 
                             QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox, QLabel)
import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure

from core.parser import read_chemstation_ch
from core.integrator import integrate_by_windows

class AnalysisDialog(QDialog):
    def __init__(self, master_dir, selected_folders, windows, parent=None):
        super().__init__(parent)
        self.setWindowTitle("📈 快速分析与作图 (自定义公式)")
        self.resize(1600, 900)
        
        self.master_dir = master_dir
        self.selected_folders = selected_folders
        self.windows = windows # 当前的积分方法
        
        self.init_ui()

    def init_ui(self):
        layout = QHBoxLayout(self)
        
        # ========== 左侧：公式设置区 ==========
        left_panel = QVBoxLayout()
        
        lbl_info = QLabel(f"已选中 {len(self.selected_folders)} 个数据点。\n"
                          "说明: 公式中的变量名必须与积分方法中的【物种名】完全一致。\n"
                          "例如: (CO + CH4) / (CO + CH4 + CO2)")
        lbl_info.setStyleSheet("color: #333; font-weight: bold;")
        left_panel.addWidget(lbl_info)
        
        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("➕ 添加分析指标")
        self.btn_del = QPushButton("➖ 删除指标")
        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_del)
        left_panel.addLayout(btn_layout)
        
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["指标名称 (如: CO2转化率)", "计算公式 (基于 面积×RF)"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        left_panel.addWidget(self.table)
        
        self.btn_plot = QPushButton("🚀 开始计算并作图")
        self.btn_plot.setStyleSheet("background-color: #2196F3; color: white; padding: 10px; font-weight: bold;")
        left_panel.addWidget(self.btn_plot)
        
        # 添加两个默认示例
        self.add_formula_row("CO选择性", "CO / (CO + CH4)*100")
        self.add_formula_row("CO2转化率", "(CO + CH4) / (CO + CH4 + CO2)*100")

        # ========== 右侧：绘图区 ==========
        right_panel = QVBoxLayout()
        self.figure = Figure(figsize=(6, 5), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.toolbar = NavigationToolbar(self.canvas, self)
        self.ax = self.figure.add_subplot(111)
        
        right_panel.addWidget(self.toolbar)
        right_panel.addWidget(self.canvas)
        
        # 整体组装
        layout.addLayout(left_panel, stretch=1)
        layout.addLayout(right_panel, stretch=2)
        
        # 绑定事件
        self.btn_add.clicked.connect(lambda: self.add_formula_row("", ""))
        self.btn_del.clicked.connect(self.delete_row)
        self.btn_plot.clicked.connect(self.calculate_and_plot)

    def add_formula_row(self, name, formula):
        r = self.table.rowCount()
        self.table.insertRow(r)
        self.table.setItem(r, 0, QTableWidgetItem(name))
        self.table.setItem(r, 1, QTableWidgetItem(formula))

    def delete_row(self):
        r = self.table.currentRow()
        if r >= 0: self.table.removeRow(r)

    def calculate_and_plot(self):
        # 1. 提取用户写的公式
        formulas = {}
        for r in range(self.table.rowCount()):
            name = self.table.item(r, 0).text().strip()
            expr = self.table.item(r, 1).text().strip()
            if name and expr:
                formulas[name] = expr

        if not formulas:
            QMessageBox.warning(self, "警告", "请至少设置一个计算公式！")
            return

        self.btn_plot.setText("计算中...")
        self.btn_plot.setEnabled(False)

        # 2. 预先找出积分方法里所有定义的物种，确保它们在公式字典里有初始值 0
        defined_species = [w['species'] for w in self.windows if w['species']]

        plot_data = {name: [] for name in formulas.keys()}
        x_labels = []

        # 3. 遍历选中的文件夹，提取数值
        for i, folder_name in enumerate(self.selected_folders):
            folder_path = os.path.join(self.master_dir, folder_name)
            ch_files = [f for f in os.listdir(folder_path) if f.lower().endswith('.ch')]
            
            # 初始化当前样品的数据字典 (默认值为 0.0)
            sample_data_dict = {sp: 0.0 for sp in defined_species}
            
            for ch_file in ch_files:
                full_path = os.path.join(folder_path, ch_file)
                channel_name = ch_file.replace('.ch', '')
                try:
                    chrom = read_chemstation_ch(full_path)
                    scaled_intensity = chrom.intensity * 1e6
                    peaks = integrate_by_windows(chrom.retention_time, scaled_intensity, self.windows, channel_name)
                    
                    for pk in peaks:
                        # 核心：使用 峰面积 * 响应因子 作为参与计算的真实量
                        val = pk["area"] * pk["rf"]
                        # 累加避免多通道出现同名物种
                        if pk["species"] in sample_data_dict:
                            sample_data_dict[pk["species"]] += val 
                        else:
                            sample_data_dict[pk["species"]] = val
                except:
                    pass
            
            # 4. 代入公式安全求值
            for metric_name, expr in formulas.items():
                try:
                    # __builtins__: {} 彻底禁止系统内置函数，保证代码安全
                    safe_env = {"__builtins__": {}}
                    safe_env.update(sample_data_dict)
                    result = eval(expr, safe_env)
                except ZeroDivisionError:
                    result = 0.0  # 分母为0通常是因为没出峰，设为0
                except Exception as e:
                    result = np.nan # 公式写错或变量没定义
                
                plot_data[metric_name].append(result)
            
            x_labels.append(i + 1)

        # 5. 绘制点线图
        self.ax.clear()
        for metric_name, y_values in plot_data.items():
            self.ax.plot(x_labels, y_values, marker='o', linewidth=2, markersize=6, label=metric_name)
            
        self.ax.set_xlabel("Selected Data Index (选中的数据编号)")
        self.ax.set_ylabel("Calculated Value (计算结果)")
        self.ax.set_title("Quick Analysis Trend (快速分析趋势)")
        # 强制 X 轴显示整数刻度
        from matplotlib.ticker import MaxNLocator
        self.ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        self.ax.legend()
        self.ax.grid(True, linestyle='--', alpha=0.6)
        
        self.figure.tight_layout()
        self.canvas.draw()
        
        self.btn_plot.setText("🚀 开始计算并作图")
        self.btn_plot.setEnabled(True)
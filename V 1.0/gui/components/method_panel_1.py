from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QPushButton, QTableWidget, 
                             QTableWidgetItem, QComboBox, QHBoxLayout, QHeaderView)
from PyQt5.QtCore import pyqtSignal

class MethodPanel(QWidget):
    # 当表格数据改变时发射信号，通知主窗口重绘
    method_changed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 工具栏按钮
        btn_layout = QHBoxLayout()
        self.btn_add_row = QPushButton("➕ 添加峰")
        self.btn_del_row = QPushButton("➖ 删除选中行")
        btn_layout.addWidget(self.btn_add_row)
        btn_layout.addWidget(self.btn_del_row)
        
        # 积分方法表格
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["物种", "开始时间", "结束时间", "基线类型", "响应因子"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        # 保存加载按钮
        self.btn_save_method = QPushButton("💾 保存积分方法 (.json)")
        self.btn_load_method = QPushButton("📂 加载积分方法")

        layout.addLayout(btn_layout)
        layout.addWidget(self.table)
        layout.addWidget(self.btn_save_method)
        layout.addWidget(self.btn_load_method)

        # 信号连接
        self.btn_add_row.clicked.connect(self.add_empty_row)
        self.btn_del_row.clicked.connect(self.delete_row)
        self.table.itemChanged.connect(self.on_data_changed)

    def add_empty_row(self):
        self.table.blockSignals(True)
        row = self.table.rowCount()
        self.table.insertRow(row)
        
        self.table.setItem(row, 0, QTableWidgetItem(f"Peak_{row+1}"))
        self.table.setItem(row, 1, QTableWidgetItem("1.0"))
        self.table.setItem(row, 2, QTableWidgetItem("2.0"))
        
        combo = QComboBox()
        combo.addItems(["起始Y值", "开始Y值", "结束Y值"])
        combo.currentTextChanged.connect(self.on_data_changed)
        self.table.setCellWidget(row, 3, combo)
        
        self.table.setItem(row, 4, QTableWidgetItem("1.0"))
        self.table.blockSignals(False)
        self.method_changed.emit()

    def delete_row(self):
        current_row = self.table.currentRow()
        if current_row >= 0:
            self.table.removeRow(current_row)
            self.method_changed.emit()

    def on_data_changed(self):
        self.method_changed.emit()

    def get_windows(self):
        """将表格数据提取为算法需要的字典列表"""
        windows = []
        for row in range(self.table.rowCount()):
            try:
                species = self.table.item(row, 0).text()
                start = float(self.table.item(row, 1).text())
                end = float(self.table.item(row, 2).text())
                baseline_type = self.table.cellWidget(row, 3).currentText()
                rf = float(self.table.item(row, 4).text())
                windows.append({
                    "species": species, "start": start, "end": end, 
                    "baseline_type": baseline_type, "rf": rf
                })
            except:
                pass # 忽略输入不合法的行
        return windows

    def set_windows(self, windows):
        """从文件加载数据并填入表格"""
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        for win in windows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(win.get("species", "")))
            self.table.setItem(row, 1, QTableWidgetItem(str(win.get("start", 0))))
            self.table.setItem(row, 2, QTableWidgetItem(str(win.get("end", 0))))
            
            combo = QComboBox()
            combo.addItems(["起始Y值", "开始Y值", "结束Y值"])
            combo.setCurrentText(win.get("baseline_type", "起始Y值"))
            combo.currentTextChanged.connect(self.on_data_changed)
            self.table.setCellWidget(row, 3, combo)
            
            self.table.setItem(row, 4, QTableWidgetItem(str(win.get("rf", 1.0))))
        self.table.blockSignals(False)
        self.method_changed.emit()
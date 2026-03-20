from PyQt5.QtWidgets import QTableWidget, QHeaderView, QVBoxLayout, QWidget, QPushButton, QApplication, QHBoxLayout

class IntegrationTable(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        btn_layout = QHBoxLayout()
        self.btn_copy = QPushButton("📋 一键复制表格内容 (至剪贴板)")
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_copy)
        
        self.table = QTableWidget()
        self.table.setColumnCount(7)  # 【修改】从 6 列变为 7 列
        # 【修改】在峰面积后面加入“面积占比(%)”
        self.table.setHorizontalHeaderLabels(["通道", "物种", "保留时间(min)", "峰高", "峰面积", "面积占比(%)", "响应因子"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        layout.addLayout(btn_layout)
        layout.addWidget(self.table)
        
        self.btn_copy.clicked.connect(self.copy_to_clipboard)

    def copy_to_clipboard(self):
        """将表格内容转为 TSV 格式放入剪贴板，可直接在 Excel 中 Ctrl+V"""
        text = ""
        for c in range(self.table.columnCount()):
            text += self.table.horizontalHeaderItem(c).text() + "\t"
        text += "\n"
        for r in range(self.table.rowCount()):
            for c in range(self.table.columnCount()):
                item = self.table.item(r, c)
                text += (item.text() if item else "") + "\t"
            text += "\n"
        QApplication.clipboard().setText(text)
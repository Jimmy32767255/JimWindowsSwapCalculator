import sys
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit, QGroupBox, QComboBox
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt

class JimWindowsSwapCalculator(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("JimWindowsSwapCalculator")
        self.setGeometry(100, 100, 440, 610)
        
        # 主控件
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout()
        self.central_widget.setLayout(self.layout)
        
        # 输入参数区域
        self.setup_inputs()
        
        # 计算按钮
        self.calculate_btn = QPushButton("计算分区大小")
        self.calculate_btn.clicked.connect(self.calculate)
        self.layout.addWidget(self.calculate_btn)
        
        # 结果显示区域
        self.result_display = QTextEdit()
        self.result_display.setReadOnly(True)
        self.layout.addWidget(self.result_display)
    
    def setup_inputs(self):
        """设置输入参数控件(带提示文本)"""
        input_group = QGroupBox("输入参数")
        input_layout = QVBoxLayout()
        
        # 目标内存容量 (GiB)
        self.target_swap = self.add_input_field(
            input_layout,
            "目标内存容量 (GiB):",
            "64",
            "你需要的内存总量"
        )
        
        # 物理内存容量 (GiB)
        self.phys_mem = self.add_input_field(
            input_layout,
            "物理内存容量 (GiB):",
            "16",
            "实际安装的物理内存大小"
        )
        
        # 为硬件保留的内存 (MiB)
        self.hardware_reserved = self.add_input_field(
            input_layout,
            "为硬件保留的内存 (MiB):",
            "100",
            "Windows为硬件保留的内存"
        )

        # Windows 内存转储 (下拉选择框)
        vbox = QVBoxLayout()
        hbox = QHBoxLayout()
        label = QLabel("Windows 内存转储:")
        self.mem_dump_combo = QComboBox()
        self.mem_dump_combo.addItem("小内存转储 (16MiB)", 16)
        self.mem_dump_combo.addItem("核心/自动/活动 (800MiB)", 800)
        self.mem_dump_combo.addItem("完全内存转储 (=物理内存容量)")
        self.mem_dump_combo.addItem("无", 0)
        hbox.addWidget(label)
        hbox.addWidget(self.mem_dump_combo)
        vbox.addLayout(hbox)
        
        # 提示文本(灰色小字)
        hint = QLabel("Windows用于KeBugCheck(Ex/2)的虚拟内存")
        hint.setFont(QFont("Arial", 8))
        hint.setStyleSheet("color: gray;")
        hint.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        vbox.addWidget(hint)
        
        input_layout.addLayout(vbox)
        
        # 文件系统开销 (MiB)
        self.fs_overhead = self.add_input_field(
            input_layout,
            "文件系统开销 (MiB):",
            "240",
            "文件系统元数据占用空间(在exFAT+32MiB分配单元下为240MiB)"
        )
        
        # 安全裕度和其它 (MiB)
        self.safety_margin = self.add_input_field(
            input_layout,
            "安全裕度和其它 (MiB):",
            "5",
            "额外保留的缓冲空间"
        )
        
        # Raid 0 磁盘数量
        self.raid_disks = self.add_input_field(
            input_layout,
            "Raid 0 磁盘数量:",
            "1",
            "参与Raid 0的硬盘数量，非Raid 0请填1"
        )
        
        input_group.setLayout(input_layout)
        self.layout.addWidget(input_group)
    
    def add_input_field(self, layout, label_text, default_value, hint_text):
        """添加一个标签+输入框+提示文本的组合"""
        vbox = QVBoxLayout()
        
        # 标签和输入框水平布局
        hbox = QHBoxLayout()
        label = QLabel(label_text)
        input = QLineEdit(default_value)
        hbox.addWidget(label)
        hbox.addWidget(input)
        vbox.addLayout(hbox)
        
        # 提示文本(灰色小字)
        hint = QLabel(hint_text)
        hint.setFont(QFont("Arial", 8))
        hint.setStyleSheet("color: gray;")
        hint.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        vbox.addWidget(hint)
        
        layout.addLayout(vbox)
        return input
    
    def calculate(self):
        """执行计算并显示结果"""
        try:
            # 获取输入值
            target_swap = float(self.target_swap.text())  # GiB
            phys_mem = float(self.phys_mem.text())     # GiB
            hardware_reserved = float(self.hardware_reserved.text())  # MiB
            
            # 获取内存转储大小
            if self.mem_dump_combo.currentIndex() == 2:  # 完全内存转储
                mem_dump = phys_mem * 1024  # 物理内存大小转换为MiB
            else:
                mem_dump = self.mem_dump_combo.currentData()  # 获取选择的值
            
            fs_overhead = float(self.fs_overhead.text())  # MiB
            safety_margin = float(self.safety_margin.text())     # MiB
            raid_disks = int(self.raid_disks.text())     # 磁盘数量
            
            # 计算步骤
            steps = []
            
            # 1. 调整物理内存(减去为硬件保留的内存)
            adjusted_phys_mem = phys_mem - (hardware_reserved / 1024)  # MiB to GiB
            steps.append(f"1. 调整物理内存 = {phys_mem} GiB - {hardware_reserved} MiB = {adjusted_phys_mem:.2f} GiB")
            
            # 2. 计算目标虚拟内存 (GiB -> MiB)
            virtual_mem = (target_swap - adjusted_phys_mem) * 1024  # GiB to MiB
            steps.append(f"2. 目标虚拟内存 = {target_swap} GiB - {adjusted_phys_mem:.2f} GiB = {virtual_mem:.2f} MiB")
            
            # 3. 扣除 Windows 内存转储
            virtual_mem -= mem_dump
            steps.append(f"3. 扣除 Windows 内存转储 {mem_dump:.2f} MiB → 剩余 {virtual_mem:.2f} MiB")
            
            # 4. 添加 exFAT 开销和安全裕度
            total_with_overhead = virtual_mem + fs_overhead + safety_margin
            steps.append(
                f"4. 添加 exFAT 开销 {fs_overhead} MiB + 安全裕度 {safety_margin} MiB → "
                f"总计 {total_with_overhead:.2f} MiB"
            )
            
            # 5. 固定添加5MiB(Windows要求分区不能完全占满)
            total_with_overhead += 5
            steps.append(f"5. 添加Windows分区保留空间 5 MiB → 总计 {total_with_overhead:.2f} MiB")
            
            # 6. Raid 0 均分到各磁盘
            per_disk = total_with_overhead / raid_disks
            steps.append(
                f"6. Raid 0 均分到 {raid_disks} 块磁盘 → 每块磁盘 {per_disk:.2f} MiB"
            )
            
            # 7. 4K 对齐调整(确保是 4KiB 的整数倍)
            per_disk_kib = per_disk * 1024  # MiB -> KiB
            aligned_kib = int(per_disk_kib // 4) * 4  # 向下对齐到 4KiB
            aligned_mib = aligned_kib / 1024  # KiB -> MiB
            steps.append(
                f"7. 4K 对齐调整 → {aligned_mib:.2f} MiB (原始: {per_disk:.2f} MiB)"
            )
            
            # 显示结果
            result_text = "\n\n".join([
                "============================ 计算结果 ============================",
                f"每块硬盘的分区大小: {aligned_mib:.2f} MiB",
                "\n============================ 详细步骤 ============================",
                "\n".join(steps)
            ])
            self.result_display.setText(result_text)
            
        except ValueError as e:
            self.result_display.setText(f"输入错误: 请确保所有字段为有效数字！\n{str(e)}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = JimWindowsSwapCalculator()
    window.show()
    sys.exit(app.exec_())
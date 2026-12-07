import sys
from PyQt6.QtWidgets import (
    QApplication, QDialog, QVBoxLayout, QLabel, QTableWidget,
    QTableWidgetItem, QPushButton, QHBoxLayout, QHeaderView
)
import qdarkstyle
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCloseEvent

from laplace_server.utils.nic_utils import get_adapters


class AdapterSelectDialog(QDialog):
    """Dialog showing network adapters as a numbered table with
    exclusive checkboxes. Returns the chosen adapter name."""

    COL_CHECK, COL_INDEX, COL_NAME, COL_IP, COL_PREFIX = 0, 1, 2, 3, 4

    def __init__(self, adapters: dict):
        super().__init__()
        prompt = 'Please choose network adapter'
        self.setStyleSheet(qdarkstyle.load_stylesheet(qt_api='pyqt6'))
        self.setWindowTitle("Select Network Adapter")
        self.selected_adapter = None

        layout = QVBoxLayout(self)

        # Prompt text
        layout.addWidget(QLabel(prompt))

        # Adapter table
        self.table = QTableWidget(len(adapters), 5, self)
        self.table.setHorizontalHeaderLabels(["Select", "#", "Adapter", "IPv4 Address", "Prefix"])
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(self.COL_CHECK, 70)   # checkbox
        self.table.setColumnWidth(self.COL_INDEX, 50)   # row number
        self.table.setColumnWidth(self.COL_NAME, 150)   # adapter name
        self.table.setColumnWidth(self.COL_IP, 140)     # IPv4 address
        self.table.setColumnWidth(self.COL_PREFIX, 60)

        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)

        for row, (name, info) in enumerate(adapters.items()):
            check_item = QTableWidgetItem()
            check_item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            check_item.setCheckState(Qt.CheckState.Unchecked)
            self.table.setItem(row, self.COL_CHECK, check_item)

            index_item = QTableWidgetItem(str(row + 1))
            index_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row, self.COL_INDEX, index_item)

            self.table.setItem(row, self.COL_NAME, QTableWidgetItem(name))
            self.table.setItem(row, self.COL_IP, QTableWidgetItem(info.get("IPv4", "")))
            self.table.setItem(row, self.COL_PREFIX, QTableWidgetItem(str(info.get("prefix", ""))))

        layout.addWidget(self.table)

        # OK button — disabled until exactly one checkbox is checked
        buttons = QHBoxLayout()
        buttons.addStretch()
        self.ok_button = QPushButton("OK")
        self.ok_button.setFixedWidth(70)
        self.ok_button.setEnabled(False)
        self.ok_button.setDefault(True)
        self.ok_button.clicked.connect(self.accept)
        buttons.addWidget(self.ok_button)
        layout.addLayout(buttons)

        # Enforce exclusivity + OK enablement
        self.table.itemChanged.connect(self._on_item_changed)

        self.setFixedSize(498, 201)   # fixed width x height in pixels

    def _on_item_changed(self, item: QTableWidgetItem):
        if item.column() != self.COL_CHECK:
            return

        self.table.blockSignals(True)  # avoid recursive itemChanged events
        checked_count = 0
        for row in range(self.table.rowCount()):
            it = self.table.item(row, self.COL_CHECK)
            if it is item:
                if item.checkState() == Qt.CheckState.Checked:
                    checked_count += 1
            elif it.checkState() == Qt.CheckState.Checked:
                checked_count += 1

        # Exclusive behavior: checking one unchecks all others
        if item.checkState() == Qt.CheckState.Checked:
            for row in range(self.table.rowCount()):
                other = self.table.item(row, self.COL_CHECK)
                if other is not item:
                    other.setCheckState(Qt.CheckState.Unchecked)
            checked_count = 1
        self.table.blockSignals(False)

        self.ok_button.setEnabled(checked_count == 1)

    def accept(self):
        # Store the chosen adapter name before closing
        for row in range(self.table.rowCount()):
            if self.table.item(row, self.COL_CHECK).checkState() == Qt.CheckState.Checked:
                self.selected_adapter = {
                    'name': self.table.item(row, self.COL_NAME).text(),
                    'address': self.table.item(row, self.COL_IP).text(),
                }
                break
        super().accept()

    def closeEvent(self, event: QCloseEvent):
        # Treat clicking ✕ as choosing first adapter on the list
        self.selected_adapter = {
            'name': self.table.item(0, self.COL_NAME).text(),
            'address': self.table.item(0, self.COL_IP).text(),
        }
        self.setResult(QDialog.DialogCode.Rejected)
        event.accept()

    @staticmethod
    def get_adapter():
        """Return the chosen adapter as {'name': ..., 'address': ...}.

        If only one adapter is available, it is returned immediately
        without showing the dialog. Returns None if no adapters exist.
        """
        adapters = get_adapters()

        if not adapters:
            return None

        if len(adapters) == 1:
            name, info = next(iter(adapters.items()))
            return {'name': name, 'address': info.get("IPv4", "")}

        dlg = AdapterSelectDialog(adapters)
        dlg.exec()
        return dlg.selected_adapter

if __name__ == "__main__":
    app = QApplication(sys.argv)

    adapters = get_adapters()

    choice = AdapterSelectDialog.get_adapter()

    if choice is not None:
        print(f"Selected adapter: {choice}")
    else:
        print("No adapter selected (dialog cancelled).")
    sys.exit(0)
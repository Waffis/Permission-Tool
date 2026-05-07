from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLineEdit,QHBoxLayout,
    QPushButton, QListWidget, QComboBox, QMessageBox,QLabel
)
from PySide6.QtCore import Signal, QThread
from ps_def import show_all_groups, add_permission


class _Worker(QThread):
    done = Signal(object)
    def __init__(self, func, *args):
        super().__init__()
        self.func = func
        self.args = args
    def run(self):
        self.done.emit(self.func(*self.args))


class GroupsWindow(QWidget):
    selected_group = Signal(str)

    def __init__(self, path: str):
        super().__init__()
        self.path = path
        self._threads = []

        self.setWindowTitle("Groups")
        self.resize(800, 600)
        
        self.setStyleSheet("""
                                QWidget {
                                    background-color: #111318;
                                    color: #b0b8b4;
                                    font-size: 11pt;
                                    font-family: 'Segoe UI', sans-serif;
                                }

                                QPushButton {
                                    background-color: #1a2e28;
                                    color: #5abda0;
                                    border: 1px solid #2a4a3e;
                                    border-radius: 8px;
                                    padding: 8px 14px;
                                }

                                QPushButton:hover {
                                    background-color: #1e3830;
                                }

                                QPushButton:disabled {
                                    background-color: #161a18;
                                    color: #3a4a44;
                                    border-color: #1e2822;
                                }
                                QComboBox {
                                            background-color: #0c0e12;
                                            color: #6a9e8e;
                                            border: 1px solid #22252e;
                                            border-radius: 8px;
                                            padding: 6px 10px;
                                        }

                                QComboBox:hover {
                                    border-color: #2a4a3e;
                                }

                                QComboBox QAbstractItemView {
                                    background-color: #111318;
                                    color: #b0b8b4;
                                    border: 1px solid #22252e;
                                    selection-background-color: #1a2e28;
                                    selection-color: #5abda0;
                                }
                                
                                QTreeWidget, QListWidget {
    background-color: #0c0e12;
    border: 1px solid #22252e;
    border-radius: 10px;
    padding: 6px;
    outline: none;
}

QTreeWidget::item, QListWidget::item {
    padding: 5px 8px;
    border-radius: 6px;
    color: #707870;
}

QTreeWidget::item:hover, QListWidget::item:hover {
    background-color: #191c20;
    color: #a0aaa4;
}

QTreeWidget::item:selected, QListWidget::item:selected {
    background-color: #1a2e28;
    color: #5abda0;
}

                                """)
       

        self.group_search_entry = QLineEdit()
        self.group_search_entry.setPlaceholderText("Search Group")

        self.group_from_all_add_btn = QPushButton("Add")
        self.group_from_all_add_btn.setEnabled(False)  

        self.groups_all_list = QListWidget()

        self.permission_combo_text=QLabel("Select permission level:")
        self.permission_combo_text.setObjectName("permission_combo_text")
        # self.permission_combo_text.setStyleSheet(
        #                                     """color: #6363eb;
        #                                     font-size: 11pt;
        #                                     font-family: 'Segoe UI', sans-serif;
        #                                     border: 2px solid #5555bb;
                                            
        #                                     """
        #                                     )
        
        self.permission_combo = QComboBox()
        self.permission_combo.addItems(["Lesen", "Schreiben", "Ändern", "Vollzugriff"])
        self.permission_combo.setObjectName("permission_combo")
        # self.permission_combo.setStyleSheet("""
        #                                     color: #6363eb;
        #                                     font-size: 11pt;
        #                                     font-family: 'Segoe UI', sans-serif;
        #                                     border: 2px solid #5555bb;
                                            
        #                                     """)

        layout = QVBoxLayout(self)
        
        Layout_continer_combo= QHBoxLayout(self)
        Layout_continer_combo.addWidget(self.permission_combo_text)
        Layout_continer_combo.addWidget(self.permission_combo)
        
        
        layout.addWidget(self.group_search_entry)
        layout.addWidget(self.groups_all_list)
        layout.addLayout(Layout_continer_combo)
        layout.addWidget(self.group_from_all_add_btn)

        self.group_search_entry.textChanged.connect(self.filter_groups)
        self.group_from_all_add_btn.clicked.connect(self.show_selected_group)

      
        self.groups_all_list.addItem("⏳ Loading...")
        w = _Worker(show_all_groups)
        w.done.connect(self._on_groups_loaded)
        self._threads.append(w)
        w.start()

    def _on_groups_loaded(self, groups):
        self.groups_all_list.clear()
        for g in groups:
            self.groups_all_list.addItem(g)
        self.group_from_all_add_btn.setEnabled(True)

    def show_selected_group(self):
        item = self.groups_all_list.currentItem()
        if not item:
            return

        group = item.text()
        permission = self.permission_combo.currentText()

        self.group_from_all_add_btn.setEnabled(False)
        self.group_from_all_add_btn.setText("⏳")
        
       
        
        reply = QMessageBox.question(
                                    self, "Confirm Action",
                                    f"Grant '{group}' the selected permission (permission) on folder  {self.path.split('\\')[-1]} ?",
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No
                                     )
        if reply == QMessageBox.No:
            self.group_from_all_add_btn.setEnabled(True)
            self.group_from_all_add_btn.setText("Add")
            return

        w = _Worker(add_permission, self.path, group, permission)
        w.done.connect(lambda result: self._on_done(result, group, permission))
        self._threads.append(w)
        w.start()

    def _on_done(self, result, group, permission):
        self.group_from_all_add_btn.setEnabled(True)
        self.group_from_all_add_btn.setText("Add")

      
        has_error = any("error" in r.lower() for r in result) if isinstance(result, list) else True

        if not has_error:
            QMessageBox.information(self, "Success", f"✅ Permission '{permission}' added to '{group}'")
            self.selected_group.emit(group)
            self.close()
        else:
            QMessageBox.warning(self, "Error", str(result))

    def filter_groups(self):
        text = self.group_search_entry.text().lower()
        for i in range(self.groups_all_list.count()):
            item = self.groups_all_list.item(i)
            item.setHidden(text not in item.text().lower())

    def get_permmsion_item(self):
        return self.permission_combo.currentText()
    
    
    
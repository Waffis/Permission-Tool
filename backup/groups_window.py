from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLineEdit,
    QPushButton,
    QListWidget,
    QComboBox
)
from PySide6.QtCore import Signal

from ps_def import show_all_groups,add_permission

class GroupsWindow(QWidget):
    selected_group= Signal(str)
    def __init__(self,path: str):
        super().__init__()
        #!VAR
        self.path= path

        self.setWindowTitle("Groups")
        self.resize(800, 600)
        
        #!wedgits
        #search widget:
        self.group_search_entry = QLineEdit()
        self.group_search_entry.setPlaceholderText("search Group")
        
        #add widget:
        self.group_from_all_add_btn=QPushButton("Add")
        
        # list widget
        self.groups_all_list = QListWidget()
        
        # combox widget
        self.permission_combo= QComboBox()
        self.permission_combo.addItems([
                                        "Lesen",
                                        "Schreiben", 
                                        "Ändern",
                                        "Vollzugriff"
                                        ] )
        
         #* layout
        groups_layout2 = QVBoxLayout(self)
        groups_layout2.addWidget(self.group_search_entry)
        
        groups_layout2.addWidget(self.groups_all_list)
        groups_layout2.addWidget(self.permission_combo)
        groups_layout2.addWidget(self.group_from_all_add_btn)
        
        # load groups
        allgroups = show_all_groups()

        for group in allgroups:
            self.groups_all_list.addItem(group)
            
        #!VAR
        self.current_group_all_list =""   

        #! connect
        self.group_search_entry.textChanged.connect(
            self.filter_groups
        )

        self.group_from_all_add_btn.clicked.connect(
            self.show_selected_group
        )
        self.permission_combo.currentTextChanged.connect(
            self.get_permmsion_item
        )
    # ======================
    
    def show_selected_group(self):

        item = self.groups_all_list.currentItem()
        if not item:
            return
        permmision = self.get_permmsion_item()
        if item:
            self.selected_group.emit(item.text())
            group=item.text()
            path=self.path
            permission= permmision
            result = add_permission(self.path, group, permission)
            
            output = " ".join(result).lower()
            if result and ("successfully" in output or "erfolgreich" in output):
                 from PySide6.QtWidgets import QMessageBox
                 QMessageBox.information(self, "Success", f"✅ Permission '{permission}' added to '{group}'")
            else:
                from PySide6.QtWidgets import QMessageBox
                QMessageBox.warning(self, "Result", f"{result}")  
      
        self.close()
        
    # ======================

    def filter_groups(self):

        search_text = self.group_search_entry.text().lower()

        for i in range(self.groups_all_list.count()):

            item = self.groups_all_list.item(i)

            item.setHidden(
                search_text not in item.text().lower()
            )
            
    def get_permmsion_item(self):
      
        itemtext =  self.permission_combo.currentText()
        return itemtext
        
    
    
    
        
    
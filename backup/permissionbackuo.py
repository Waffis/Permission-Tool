import sys
import time
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLineEdit, QPushButton,
    QListWidget, QHBoxLayout, QLabel, QTreeWidget,
    QTreeWidgetItem, QMessageBox, QListWidgetItem, QProgressBar
)
from PySide6.QtCore import QThread, Signal, QObject

from classes.groups_window import GroupsWindow
from ps_def import (
    show_floders, get_groups, get_users,
    add_user_to_group, control_user, remove_user_from_group,show_all_groups
)
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
#! ================== APP INIT ==================

app = QApplication(sys.argv)
window = QWidget()
window.setWindowTitle("AD Permissions Manager")
window.resize(1100, 650)

window.setStyleSheet("""
QWidget { background-color: #1e1e2e; color: white; font-size: 14px; }
QTreeWidget, QListWidget {
    background-color: #2e2e3e; border: 2px solid #555;
    border-radius: 8px; padding: 5px;
}
QPushButton {
    background-color: #5c7cfa; color: white;
    border-radius: 8px; padding: 8px;
}
QPushButton:hover { background-color: #748ffc; }
QLabel#title { font-size: 15px; font-weight: bold; color: #748ffc; }
""")

main_layout = QHBoxLayout(window)
main_layout.setSpacing(15)
main_layout.setContentsMargins(15, 15, 15, 15)

#!progressbar
progress = QProgressBar()
progress.setRange(0, 0)
progress.hide()

def show_loading():
    progress.show()

def hide_loading():
    progress.hide()


#! ================== THREAD FIX (IMPORTANT) ==================

active_threads = []

class Worker(QThread):
    finished = Signal(object)

    def __init__(self, func, *args):
        super().__init__()
        self.func = func
        self.args = args

    def run(self):
        result = self.func(*self.args)
        self.finished.emit(result)

    # 🔥 FIX: keep thread alive until finished safely
    def start(self):
        active_threads.append(self)
        super().start()

    def _cleanup(self):
        if self in active_threads:
            active_threads.remove(self)


#! ================== LEFT (Folders) ==================

left = QVBoxLayout()

left_title = QLabel("Folders 📁")
left_title.setObjectName("title")

left_btn_entry_layout = QHBoxLayout()
left_path_entry = QLineEdit()
left_path_entry.setPlaceholderText("Enter the Path")

btn_submit = QPushButton("Submit")

left_btn_entry_layout.addWidget(left_path_entry)
left_btn_entry_layout.addWidget(btn_submit)

folder_tree = QTreeWidget()
folder_tree.setHeaderLabel("Path")

left.addWidget(left_title)
left.addLayout(left_btn_entry_layout)
left.addWidget(folder_tree)

folder_cache = {}

def folders():
    path = left_path_entry.text()

    if not path:
        QMessageBox.critical(window, "Error", "Please enter a path!")
        return

    result = show_floders(path)
    folder_tree.clear()

    if not result:
        QMessageBox.critical(window, "Error", "Invalid path!")
        return

    root = QTreeWidgetItem(folder_tree)
    root.setText(0, path)

    for folder in result:
        child = QTreeWidgetItem(root)
        child.setText(0, f"📁 {folder.split('\\')[-1]}")
        child.setData(0, 32, folder)
        child.addChild(QTreeWidgetItem())

    folder_tree.expandItem(root)


def load_subfolder(item):
    path = item.data(0, 32)

    if not path:
        return

    if item.childCount() == 1 and not item.child(0).data(0, 32):

        item.takeChildren()

        if path in folder_cache:
            subfolder = folder_cache[path]
        else:
            subfolder = show_floders(path)
            folder_cache[path] = subfolder

        for folder in subfolder:
            child = QTreeWidgetItem(item)
            child.setText(0, f"↳📂 {folder.split('\\')[-1]}")
            child.setData(0, 32, folder)
            child.addChild(QTreeWidgetItem())


btn_submit.clicked.connect(folders)
folder_tree.itemExpanded.connect(load_subfolder)

#! ================== GROUPS ==================

right = QVBoxLayout()

right_title = QLabel("Groups 👥")
right_title.setObjectName("title")

group_search=QLineEdit()
group_search.setPlaceholderText("🔍 Search groups...")
groups_list = QListWidget()

#*Add Group
groups_add_continer_widget=QWidget()
groups_add_continer= QHBoxLayout(groups_add_continer_widget) 
# groups_add_entry=QLineEdit()
# groups_add_entry.setPlaceholderText("Enter Group's name")
group_add_btn=QPushButton("➕ Choose Group")
group_add_btn.setStyleSheet(""" background-color:green;""")





# groups_add_continer.addWidget(groups_add_entry)
groups_add_continer.addWidget(group_add_btn)
groups_add_continer_widget.hide()

#!2. Screen


# selected_group_name = {"value": ""}
def open_groups_window():
    
    global groups_window

    # groups_window = GroupsWindow()
    # groups_window.selected_group.connect(lambda group: selected_group_name.update({"value": group}))
    selected_items = folder_tree.selectedItems()
    if not selected_items:
        QMessageBox.warning(window, "Error", "Please select a folder first")
        return
    path=selected_items[0].data(0,32)
    if not path:
        path = selected_items[0].text(0)
    groups_window = GroupsWindow(path)
    groups_window.show()
    


group_add_btn.clicked.connect(open_groups_window)


# def test():
#   print (selected_group_name["value"])
    
# group_add_btn_test.clicked.connect(test)

right.addWidget(right_title)
right.addWidget(group_search)
right.addWidget(groups_list)

right.addWidget(groups_add_continer_widget)



groups_cache = {}

#! fILTER def
def filter_group(text):
    for i in range (groups_list.count()):
       groups_list.item(i).setHidden(text.lower() not in groups_list.item(i).text().lower())

group_search.textChanged.connect(filter_group)
def show_groups(item):
    path = item.data(0, 32)

    if not path:
        return

    groups_list.clear()

    if path in groups_cache:
        groups = groups_cache[path]
    else:
        groups = get_groups(path)
        groups_cache[path] = groups

    if not groups:
        groups_list.addItem("No groups found")
        return

    for group in groups:
        groups_list.addItem(group)
    groups_add_continer_widget.show()   

folder_tree.itemClicked.connect(show_groups)

#! ================== USERS ==================

far_right = QVBoxLayout()

far_right_title = QLabel("Users 👤")
far_right_title.setObjectName("title")

user_list = QListWidget()

add_user_continer = QWidget()
add_user_layout = QHBoxLayout(add_user_continer)

user_search=QLineEdit()
user_search.setPlaceholderText("🔍 Search User...")




add_user_entry = QLineEdit()
add_user_entry.setPlaceholderText("Enter a Username")

add_user_btn = QPushButton("➕ Add User")

add_user_layout.addWidget(add_user_entry)
add_user_layout.addWidget(add_user_btn)

add_user_continer.hide()

far_right.addWidget(far_right_title)
far_right.addWidget(user_search)
far_right.addWidget(user_list)
far_right.addWidget(add_user_continer)

#! ================== USERS LOGIC ==================
#! fILTER def
def filter_users(text):
    for i in range(user_list.count()):
        item = user_list.item(i)
      
        widget = user_list.itemWidget(item)
        if widget:
            label = widget.findChild(QLabel)
            item.setHidden(text.lower() not in label.text().lower())
        else:
            item.setHidden(text.lower() not in (item.text() or "").lower())

user_search.textChanged.connect(filter_users)

users_cache = {}
curren_groupname = {"name": ""}

def create_user_item(username):
    widget = QWidget()
    layout = QHBoxLayout(widget)
    layout.setContentsMargins(5, 2, 5, 2)

    label = QLabel(f"👤 {username}")

    btn = QPushButton("❌")
    btn.setFixedWidth(35)
    btn.setStyleSheet("background-color:#e03131;")

    btn.clicked.connect(lambda: remove_user_direct(username, btn))

    layout.addWidget(label)
    layout.addStretch()
    layout.addWidget(btn)

    item = QListWidgetItem()
    item.setSizeHint(widget.sizeHint())

    user_list.addItem(item)
    user_list.setItemWidget(item, widget)

def show_users(item):
    group_name = item.text()
    group_name = group_name.split("|")[0].strip()
    group_name = group_name.split("\\")[-1].strip()

    curren_groupname["name"] = group_name
    user_list.clear()

    if group_name in users_cache:
        users = users_cache[group_name]
    else:
        users = get_users(group_name)
        users_cache[group_name] = users

    if not users:
        user_list.addItem("No users found")
        return

    for user in users:
        create_user_item(user)

    add_user_continer.show()

def reload_users(group_name):
    user_list.clear()

    users = get_users(group_name)
    users_cache[group_name] = users

    for user in users:
        create_user_item(user)

#! ================== ADD USER ==================

def add_user():
    username = add_user_entry.text().strip()
    group_name = curren_groupname["name"]

    if not username:
        QMessageBox.warning(window, "Error", "Enter username")
        return

    if not group_name:
        QMessageBox.warning(window, "Error", "Select group first")
        return

    show_loading()

    worker = Worker(add_user_to_group, group_name, username)

    def after_add(_):
        check_worker = Worker(control_user, group_name, username)

        def after_check(check):
            hide_loading()

            if 'gefunden' in check:
                QMessageBox.information(window, "Success", "User added successfully")
                add_user_entry.clear()
                users_cache.pop(group_name, None)
                reload_users(group_name)
            else:
                QMessageBox.warning(window, "Error", "Failed to add user")

        check_worker.finished.connect(after_check)
        check_worker.start()

    worker.finished.connect(after_add)
    worker.start()

#! ================== REMOVE USER ==================

def remove_user_direct(username, button):
    group_name = curren_groupname["name"]

    if not group_name:
        QMessageBox.warning(window, "Error", "Please select a group first")
        return

    reply = QMessageBox.question(
        window,
        "Confirm Removal",
        f"Remove '{username}' from group?",
        QMessageBox.Yes | QMessageBox.No,
        QMessageBox.No
    )

    if reply == QMessageBox.No:
        return

    button.setText("⏳")
    button.setEnabled(False)

    show_loading()

    worker = Worker(remove_user_from_group, group_name, username)

    def after_remove(_):
        check_worker = Worker(control_user, group_name, username)

        def after_check(check):
            hide_loading()

            if 'gefunden' not in check:
                QMessageBox.information(window, "Success", f"{username} removed successfully")
                users_cache.pop(group_name, None)
                reload_users(group_name)
            else:
                QMessageBox.warning(window, "Error", "Failed to remove")
                button.setText("❌")
                button.setEnabled(True)

        check_worker.finished.connect(after_check)
        check_worker.start()

    worker.finished.connect(after_remove)
    worker.start()

#! ================== SIGNALS ==================

groups_list.itemClicked.connect(show_users)
add_user_btn.clicked.connect(add_user)

#! ================== FINAL LAYOUT ==================

main_layout.addLayout(left, 1)
main_layout.addLayout(right, 1)
main_layout.addLayout(far_right, 1)

window.show()
sys.exit(app.exec())
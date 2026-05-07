import sys
import time
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLineEdit, QPushButton,
    QListWidget, QHBoxLayout, QLabel, QTreeWidget,
    QTreeWidgetItem, QMessageBox, QListWidgetItem, QProgressBar
)
from PySide6.QtCore import QThread, Signal, QObject,Qt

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
QWidget {
    background-color: #111318;
    color: #b0b8b4;
    font-size: 11pt;
    font-family: 'Segoe UI', sans-serif;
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

QScrollBar:vertical {
    background: #0c0e12;
    width: 5px;
    border-radius: 3px;
}

QScrollBar::handle:vertical {
    background: #2a2e2c;
    border-radius: 3px;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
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
    color: #7ad4bc;
    border-color: #3a6a58;
}

QPushButton:pressed {
    background-color: #152420;
}

QPushButton:disabled {
    background-color: #161a18;
    color: #3a4a44;
    border-color: #1e2822;
}

QLineEdit {
    background-color: #0c0e12;
    color: #b0b8b4;
    border: 1px solid #22252e;
    border-radius: 8px;
    padding: 6px 10px;
    selection-background-color: #1a2e28;
}

QLineEdit:focus {
    border: 1px solid #2a4a3e;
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

QLabel#title {
    font-size: 13pt;
    font-weight: bold;
    color: #4a7c6f;
    letter-spacing: 1px;
}
""")

main_layout = QHBoxLayout(window)
main_layout.setSpacing(15)
main_layout.setContentsMargins(15, 15, 15, 15)

#!progressbar
# progress = QProgressBar()
# progress.setRange(0, 0)
# progress.hide()

# def show_loading():
#     progress.show()

# def hide_loading():
#     progress.hide()

overlay = QLabel("⏳  Loading...", window)
overlay.setStyleSheet("""
    background-color: rgba(15,15,25,200);
    color: #748ffc;
    font-size: 16px;
    border-radius: 12px;
    padding: 20px 40px;
""")
overlay.setAlignment(Qt.AlignCenter)
overlay.hide()

def show_loading(msg="⏳  Loading..."):
    overlay.setText(msg)
    overlay.adjustSize()
    overlay.move(
        (window.width() - overlay.width()) // 2,
        (window.height() - overlay.height()) // 2
    )
    overlay.raise_()
    overlay.show()

def hide_loading():
    overlay.hide()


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
        QMessageBox.critical(window, "Error", "Please enter a folder path.")
        return

    result = show_floders(path)
    folder_tree.clear()

    if not result:
        QMessageBox.critical(window, "Error", "Path not found or inaccessible.")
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

#! ================== Right- GROUPS ==================

right_widget=QWidget()
right = QVBoxLayout(right_widget)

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
right_widget.hide()

#!2. Screen


# selected_group_name = {"value": ""}
def open_groups_window():
    
    global groups_window

    # groups_window = GroupsWindow()
    # groups_window.selected_group.connect(lambda group: selected_group_name.update({"value": group}))
    selected_items = folder_tree.selectedItems()
    if not selected_items:
        QMessageBox.warning(window, "Error", "Please select a folder from the tree first.t")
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
    far_right_widget.hide()   # ← reset Users لما نغير المجلد
    user_list.clear()
    show_loading()

    def after_load(groups):
        groups_cache[path] = groups
        if not groups:
            groups_list.addItem("No groups found")
        else:
            for group in groups:
                groups_list.addItem(group)
            groups_add_continer_widget.show()
        right_widget.show()
        hide_loading()

    if path in groups_cache:
        after_load(groups_cache[path])
    else:
        worker = Worker(get_groups, path)
        worker.finished.connect(after_load)
        worker.start()

folder_tree.itemClicked.connect(show_groups)

#! ================== USERS ==================
far_right_widget=QWidget()
far_right = QVBoxLayout(far_right_widget)

far_right_title = QLabel("Users 👤")
far_right_title.setObjectName("title")

user_list = QListWidget()

add_user_continer = QWidget()
add_user_layout = QHBoxLayout(add_user_continer)

user_search=QLineEdit()
user_search.setPlaceholderText("🔍 Search User...")




add_user_entry = QLineEdit()
add_user_entry.setPlaceholderText("Enter Name (e.g. w.saad)")

add_user_btn = QPushButton("➕ Add User")

add_user_layout.addWidget(add_user_entry)
add_user_layout.addWidget(add_user_btn)

add_user_continer.hide()

far_right.addWidget(far_right_title)
far_right.addWidget(user_search)
far_right.addWidget(user_list)
far_right.addWidget(add_user_continer)
far_right_widget.hide()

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

def create_user_item(raw):
    # raw = "Saad, Waffi|SAM|w.saad"
    if "|SAM|" in raw:
        display_name, sam = raw.split("|SAM|")
    else:
        display_name, sam = raw, raw

    widget = QWidget()
    layout = QHBoxLayout(widget)
    layout.setContentsMargins(5, 2, 5, 2)

    label = QLabel(f"👤 {display_name.strip()}")

    btn = QPushButton("❌")
    btn.setFixedWidth(35)
    btn.setStyleSheet("background-color:#e03131;")
    btn.clicked.connect(lambda: remove_user_direct(display_name.strip(), sam.strip(), btn))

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
    show_loading()

    def after_load(users):
        users_cache[group_name] = users
        if not users:
            user_list.addItem("No users found")
        else:
            for user in users:
                create_user_item(user)
            add_user_continer.show()
        far_right_widget.show()
        hide_loading()

    if group_name in users_cache:
        after_load(users_cache[group_name])
    else:
        worker = Worker(get_users, group_name)
        worker.finished.connect(after_load)
        worker.start()

def reload_users(group_name):
    user_list.clear()

    worker = Worker(get_users, group_name)

    def after_reload(users):
        users_cache[group_name] = users
        for user in users:
            create_user_item(user)

    worker.finished.connect(after_reload)
    worker.start()

#! ================== ADD USER ==================

def add_user():
    username = add_user_entry.text().strip()
    group_name = curren_groupname["name"]

    if not username:
        QMessageBox.warning(window, "Error", "Please enter a username (e.g. w.saad).")
        return

    if not group_name:
        QMessageBox.warning(window, "Error", "Please select a group before adding a user.")
        return

    show_loading()

    worker = Worker(add_user_to_group, group_name, username)

    def after_add(_):
        check_worker = Worker(control_user, group_name, username)

        def after_check(check):
            hide_loading()

            if 'gefunden' in check:
                QMessageBox.information(window, "Success", "User was added to the group successfully.")
                add_user_entry.clear()
                users_cache.pop(group_name, None)
                reload_users(group_name)
            else:
                QMessageBox.warning(window, "Error", "Could not add user. Check the username and try again.")

        check_worker.finished.connect(after_check)
        check_worker.start()

    worker.finished.connect(after_add)
    worker.start()

#! ================== REMOVE USER ==================

def remove_user_direct(display_name, sam, button):
    group_name = curren_groupname["name"]

    reply = QMessageBox.question(
        window, "Confirm User Removal",
        f"Are you sure you want to remove '{display_name}' from this group?",
        QMessageBox.Yes | QMessageBox.No, QMessageBox.No
    )
    if reply == QMessageBox.No:
        return
        
    button.setText("⏳")
    button.setEnabled(False)
    show_loading()

    worker = Worker(remove_user_from_group, group_name, sam)

    def after_remove(_):
        check_worker = Worker(control_user, group_name, sam)

        def after_check(check):
            hide_loading()
            if 'gefunden' not in check:
                QMessageBox.information(window, "Success", f"{display_name} removed successfully")
                users_cache.pop(group_name, None)
                reload_users(group_name)
            else:
                QMessageBox.warning(window, "Error", "Could not remove user. Please try again.")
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
main_layout.addWidget(right_widget, 1)
main_layout.addWidget(far_right_widget, 1)

window.show()
sys.exit(app.exec())
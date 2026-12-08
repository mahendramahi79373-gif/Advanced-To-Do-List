import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date, datetime
import json
import csv
import os

APP_TITLE = "Advanced To-Do List"
DATA_FILE = "tasks.json"
DATE_FORMAT = "%Y-%m-%d"

# -------------------- Colors / Theme --------------------
LIGHT = {
    "bg": "#F3F6FB", "panel": "#FFFFFF", "text": "#1F2937",
    "muted": "#64748B", "entry": "#FFFFFF", "list": "#FFFFFF",
    "select": "#CFE3FF", "button": "#2563EB", "button_text": "#FFFFFF",
    "border": "#D9E2EF"
}
DARK = {
    "bg": "#151B26", "panel": "#202938", "text": "#E5EAF2",
    "muted": "#AAB6C8", "entry": "#293548", "list": "#202938",
    "select": "#354D70", "button": "#3978D8", "button_text": "#FFFFFF",
    "border": "#3B485B"
}

tasks = []
dark_mode = False
current_theme = LIGHT

# -------------------- Data handling --------------------
def load_tasks():
    """Load saved tasks. Older simple To-Do JSON records are supported."""
    global tasks
    if not os.path.exists(DATA_FILE):
        tasks = []
        return

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            saved = json.load(file)
        if not isinstance(saved, list):
            raise ValueError("Task data must be a list.")

        tasks = []
        for item in saved:
            if not isinstance(item, dict):
                continue
            tasks.append({
                "title": str(item.get("title", "Untitled task")),
                "completed": bool(item.get("completed", False)),
                "priority": item.get("priority", "Medium"),
                "due_date": item.get("due_date", ""),
                "category": item.get("category", "Personal"),
                "created_at": item.get("created_at", "")
            })
    except (OSError, json.JSONDecodeError, ValueError) as error:
        messagebox.showwarning(
            "Could not load tasks",
            f"The saved task file could not be read. Starting with an empty list.\n\n{error}"
        )
        tasks = []


def save_tasks():
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as file:
            json.dump(tasks, file, indent=4, ensure_ascii=False)
    except OSError as error:
        messagebox.showerror("Save error", f"Could not save tasks:\n{error}")


def is_overdue(task):
    if task["completed"] or not task["due_date"]:
        return False
    try:
        return datetime.strptime(task["due_date"], DATE_FORMAT).date() < date.today()
    except ValueError:
        return False


# -------------------- Task actions --------------------
def add_task():
    title = title_var.get().strip()
    due = due_var.get().strip()

    if not title:
        messagebox.showwarning("Missing task", "Please enter a task title.")
        title_entry.focus_set()
        return

    if due:
        try:
            datetime.strptime(due, DATE_FORMAT)
        except ValueError:
            messagebox.showwarning(
                "Invalid date", "Enter the due date as YYYY-MM-DD, for example 2026-12-31."
            )
            due_entry.focus_set()
            return

    tasks.append({
        "title": title,
        "completed": False,
        "priority": priority_var.get(),
        "due_date": due,
        "category": category_var.get(),
        "created_at": date.today().isoformat()
    })
    save_tasks()
    clear_form()
    refresh_all()


def selected_task_index():
    selected = task_tree.selection()
    if not selected:
        messagebox.showinfo("Select a task", "Please select a task from the list first.")
        return None
    try:
        return int(selected[0])
    except (ValueError, TypeError):
        return None


def edit_task():
    index = selected_task_index()
    if index is None:
        return

    task = tasks[index]
    title = title_var.get().strip()
    due = due_var.get().strip()

    if not title:
        messagebox.showwarning("Missing task", "Please enter a task title.")
        return

    if due:
        try:
            datetime.strptime(due, DATE_FORMAT)
        except ValueError:
            messagebox.showwarning(
                "Invalid date", "Enter the due date as YYYY-MM-DD, for example 2026-12-31."
            )
            return

    task["title"] = title
    task["priority"] = priority_var.get()
    task["due_date"] = due
    task["category"] = category_var.get()
    save_tasks()
    clear_form()
    refresh_all()


def load_selected_into_form(event=None):
    index = selected_task_index_without_message()
    if index is None:
        return
    task = tasks[index]
    title_var.set(task["title"])
    priority_var.set(task["priority"])
    due_var.set(task["due_date"])
    category_var.set(task["category"])


def selected_task_index_without_message():
    selected = task_tree.selection()
    if not selected:
        return None
    try:
        return int(selected[0])
    except (ValueError, TypeError):
        return None


def toggle_complete():
    index = selected_task_index()
    if index is None:
        return
    tasks[index]["completed"] = not tasks[index]["completed"]
    save_tasks()
    refresh_all()


def delete_task():
    index = selected_task_index()
    if index is None:
        return
    if messagebox.askyesno("Confirm deletion", f"Delete '{tasks[index]['title']}'?"):
        tasks.pop(index)
        save_tasks()
        clear_form()
        refresh_all()


def clear_form():
    title_var.set("")
    priority_var.set("Medium")
    due_var.set("")
    category_var.set("Personal")
    task_tree.selection_remove(task_tree.selection())
    title_entry.focus_set()


def clear_all_tasks():
    if not tasks:
        messagebox.showinfo("No tasks", "There are no tasks to clear.")
        return
    if messagebox.askyesno("Confirm", "Delete every task? This cannot be undone."):
        tasks.clear()
        save_tasks()
        clear_form()
        refresh_all()


# -------------------- Search, filters, sorting --------------------
def get_visible_tasks():
    query = search_var.get().strip().lower()
    status_filter = status_var.get()
    category_filter = filter_category_var.get()
    priority_filter = filter_priority_var.get()
    sort_by = sort_var.get()

    visible = []
    for index, task in enumerate(tasks):
        if query and query not in task["title"].lower():
            continue
        if status_filter == "Pending" and task["completed"]:
            continue
        if status_filter == "Completed" and not task["completed"]:
            continue
        if status_filter == "Overdue" and not is_overdue(task):
            continue
        if category_filter != "All" and task["category"] != category_filter:
            continue
        if priority_filter != "All" and task["priority"] != priority_filter:
            continue
        visible.append((index, task))

    priority_order = {"High": 0, "Medium": 1, "Low": 2}
    if sort_by == "Priority (High to Low)":
        visible.sort(key=lambda pair: priority_order.get(pair[1]["priority"], 1))
    elif sort_by == "Due Date (Soonest)":
        visible.sort(key=lambda pair: pair[1]["due_date"] or "9999-12-31")
    elif sort_by == "Category":
        visible.sort(key=lambda pair: pair[1]["category"].lower())
    elif sort_by == "Name":
        visible.sort(key=lambda pair: pair[1]["title"].lower())
    elif sort_by == "Newest First":
        visible.sort(key=lambda pair: pair[1].get("created_at", ""), reverse=True)

    return visible


def refresh_tasks():
    for item in task_tree.get_children():
        task_tree.delete(item)

    for index, task in get_visible_tasks():
        status = "Completed" if task["completed"] else ("Overdue" if is_overdue(task) else "Pending")
        task_tree.insert(
            "", "end", iid=str(index),
            values=(
                task["title"], task["category"], task["priority"],
                task["due_date"] or "—", status
            ),
            tags=(status.lower(), task["priority"].lower())
        )

    theme = current_theme
    task_tree.tag_configure("completed", foreground="#16A34A")
    task_tree.tag_configure("overdue", foreground="#DC2626")
    task_tree.tag_configure("pending", foreground=theme["text"])
    task_tree.tag_configure("high", background="#FCE7E7" if not dark_mode else "#4A3038")
    task_tree.tag_configure("medium", background="#FFF7DB" if not dark_mode else "#4A432D")
    task_tree.tag_configure("low", background="#E7F6EC" if not dark_mode else "#294338")


def refresh_dashboard():
    total = len(tasks)
    completed = sum(1 for task in tasks if task["completed"])
    pending = total - completed
    overdue = sum(1 for task in tasks if is_overdue(task))
    completion = round((completed / total) * 100) if total else 0

    total_value.config(text=str(total))
    completed_value.config(text=str(completed))
    pending_value.config(text=str(pending))
    overdue_value.config(text=str(overdue))
    progress_value.config(text=f"{completion}% completed")


def refresh_all():
    refresh_tasks()
    refresh_dashboard()


def on_filter_change(*args):
    refresh_tasks()


# -------------------- Export --------------------
def export_csv():
    if not tasks:
        messagebox.showinfo("Nothing to export", "Add some tasks before exporting.")
        return

    filepath = filedialog.asksaveasfilename(
        title="Export tasks to CSV",
        defaultextension=".csv",
        filetypes=[("CSV files", "*.csv")],
        initialfile="my_tasks.csv"
    )
    if not filepath:
        return

    try:
        with open(filepath, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=["title", "category", "priority", "due_date", "completed", "created_at"]
            )
            writer.writeheader()
            for task in tasks:
                writer.writerow(task)
        messagebox.showinfo("Export complete", f"Tasks exported successfully:\n{filepath}")
    except OSError as error:
        messagebox.showerror("Export error", f"Could not export tasks:\n{error}")


# -------------------- Theme --------------------
def apply_theme():
    global current_theme
    current_theme = DARK if dark_mode else LIGHT
    colors = current_theme

    root.configure(bg=colors["bg"])
    for widget in (header_frame, form_frame, filter_frame, list_frame, dashboard_frame, footer_frame):
        widget.configure(bg=colors["bg"])

    for widget in root.winfo_children():
        if isinstance(widget, tk.Label):
            widget.configure(bg=colors["bg"], fg=colors["text"])

    for widget in (title_entry, due_entry):
        widget.configure(
            bg=colors["entry"], fg=colors["text"],
            insertbackground=colors["text"], highlightbackground=colors["border"]
        )

    for widget in (search_entry,):
        widget.configure(
            bg=colors["entry"], fg=colors["text"],
            insertbackground=colors["text"]
        )

    for widget in (form_frame, filter_frame, list_frame):
        for child in widget.winfo_children():
            if isinstance(child, tk.Label):
                child.configure(bg=colors["bg"], fg=colors["text"])
            elif isinstance(child, tk.Frame):
                child.configure(bg=colors["bg"])
                for sub in child.winfo_children():
                    if isinstance(sub, tk.Label):
                        sub.configure(bg=colors["bg"], fg=colors["text"])

    task_tree.tag_configure("high", background="#4A3038" if dark_mode else "#FCE7E7")
    task_tree.tag_configure("medium", background="#4A432D" if dark_mode else "#FFF7DB")
    task_tree.tag_configure("low", background="#294338" if dark_mode else "#E7F6EC")

    style = ttk.Style()
    style.theme_use("clam")
    style.configure(
        "Treeview",
        background=colors["list"], fieldbackground=colors["list"],
        foreground=colors["text"], rowheight=29,
        bordercolor=colors["border"]
    )
    style.configure(
        "Treeview.Heading", background=colors["panel"],
        foreground=colors["text"], font=("Arial", 10, "bold")
    )
    style.map("Treeview", background=[("selected", colors["select"])],
              foreground=[("selected", colors["text"])])
    style.configure("TCombobox", fieldbackground=colors["entry"], foreground=colors["text"])
    theme_button.config(text="Switch to Light Mode" if dark_mode else "Switch to Dark Mode")
    refresh_tasks()


def toggle_theme():
    global dark_mode
    dark_mode = not dark_mode
    apply_theme()


def show_overdue_alert():
    overdue_items = [task for task in tasks if is_overdue(task)]
    if overdue_items:
        messagebox.showwarning(
            "Overdue tasks",
            f"You have {len(overdue_items)} overdue task(s).\n"
            "Check the task list and update their due dates or mark them complete."
        )


# -------------------- UI --------------------
root = tk.Tk()
root.title(APP_TITLE)
root.geometry("1100x780")
root.minsize(900, 680)
root.configure(bg=LIGHT["bg"])

title_var = tk.StringVar()
priority_var = tk.StringVar(value="Medium")
due_var = tk.StringVar()
category_var = tk.StringVar(value="Personal")
search_var = tk.StringVar()
status_var = tk.StringVar(value="All")
filter_category_var = tk.StringVar(value="All")
filter_priority_var = tk.StringVar(value="All")
sort_var = tk.StringVar(value="Newest First")

header_frame = tk.Frame(root, bg=LIGHT["bg"])
header_frame.pack(fill="x", padx=24, pady=(18, 8))

heading = tk.Label(
    header_frame, text="MY TASK MANAGER",
    font=("Arial", 23, "bold"), bg=LIGHT["bg"], fg=LIGHT["text"]
)
heading.pack(side="left")

theme_button = tk.Button(
    header_frame, text="Switch to Dark Mode", command=toggle_theme,
    bg="#475569", fg="white", activebackground="#334155",
    activeforeground="white", relief="flat", padx=12, pady=7
)
theme_button.pack(side="right")

subtitle = tk.Label(
    root, text="Plan your work, track your progress, and stay organized.",
    font=("Arial", 10), bg=LIGHT["bg"], fg=LIGHT["muted"]
)
subtitle.pack(anchor="w", padx=26, pady=(0, 12))

# Dashboard cards
dashboard_frame = tk.Frame(root, bg=LIGHT["bg"])
dashboard_frame.pack(fill="x", padx=24, pady=5)

def make_stat_card(parent, caption, initial, accent):
    card = tk.Frame(parent, bg=LIGHT["panel"], highlightthickness=1,
                    highlightbackground=LIGHT["border"], padx=14, pady=9)
    card.pack(side="left", fill="x", expand=True, padx=5)
    label = tk.Label(card, text=caption, bg=LIGHT["panel"], fg=LIGHT["muted"],
                     font=("Arial", 9, "bold"))
    label.pack(anchor="w")
    value = tk.Label(card, text=initial, bg=LIGHT["panel"], fg=accent,
                     font=("Arial", 20, "bold"))
    value.pack(anchor="w")
    return value

total_value = make_stat_card(dashboard_frame, "TOTAL TASKS", "0", "#2563EB")
completed_value = make_stat_card(dashboard_frame, "COMPLETED", "0", "#16A34A")
pending_value = make_stat_card(dashboard_frame, "PENDING", "0", "#D97706")
overdue_value = make_stat_card(dashboard_frame, "OVERDUE", "0", "#DC2626")
progress_value = make_stat_card(dashboard_frame, "PROGRESS", "0%", "#7C3AED")

# Form
form_frame = tk.Frame(root, bg=LIGHT["bg"])
form_frame.pack(fill="x", padx=24, pady=(16, 8))

tk.Label(form_frame, text="Task title", bg=LIGHT["bg"], fg=LIGHT["text"],
         font=("Arial", 9, "bold")).grid(row=0, column=0, sticky="w", padx=5)
tk.Label(form_frame, text="Priority", bg=LIGHT["bg"], fg=LIGHT["text"],
         font=("Arial", 9, "bold")).grid(row=0, column=1, sticky="w", padx=5)
tk.Label(form_frame, text="Due date (YYYY-MM-DD)", bg=LIGHT["bg"], fg=LIGHT["text"],
         font=("Arial", 9, "bold")).grid(row=0, column=2, sticky="w", padx=5)
tk.Label(form_frame, text="Category", bg=LIGHT["bg"], fg=LIGHT["text"],
         font=("Arial", 9, "bold")).grid(row=0, column=3, sticky="w", padx=5)

title_entry = tk.Entry(form_frame, textvariable=title_var, font=("Arial", 10), width=31,
                       relief="solid", bd=1)
title_entry.grid(row=1, column=0, padx=5, pady=5, sticky="ew")

priority_box = ttk.Combobox(form_frame, textvariable=priority_var,
                            values=["High", "Medium", "Low"], state="readonly", width=12)
priority_box.grid(row=1, column=1, padx=5, pady=5, sticky="ew")

due_entry = tk.Entry(form_frame, textvariable=due_var, font=("Arial", 10), width=19,
                     relief="solid", bd=1)
due_entry.grid(row=1, column=2, padx=5, pady=5, sticky="ew")

category_box = ttk.Combobox(
    form_frame, textvariable=category_var,
    values=["Personal", "College", "Work", "Health", "Other"],
    state="readonly", width=14
)
category_box.grid(row=1, column=3, padx=5, pady=5, sticky="ew")

for column in range(4):
    form_frame.grid_columnconfigure(column, weight=1)

form_buttons = tk.Frame(root, bg=LIGHT["bg"])
form_buttons.pack(fill="x", padx=27, pady=(0, 10))

def make_button(parent, text, command, color):
    return tk.Button(
        parent, text=text, command=command, bg=color, fg="white",
        activebackground=color, activeforeground="white",
        relief="flat", padx=12, pady=7, font=("Arial", 9, "bold"),
        cursor="hand2"
    )

make_button(form_buttons, "Add Task", add_task, "#2563EB").pack(side="left", padx=4)
make_button(form_buttons, "Update Selected", edit_task, "#7C3AED").pack(side="left", padx=4)
make_button(form_buttons, "Complete / Undo", toggle_complete, "#15803D").pack(side="left", padx=4)
make_button(form_buttons, "Delete Selected", delete_task, "#DC2626").pack(side="left", padx=4)
make_button(form_buttons, "Clear Form", clear_form, "#64748B").pack(side="left", padx=4)

# Search and filters
filter_frame = tk.Frame(root, bg=LIGHT["bg"])
filter_frame.pack(fill="x", padx=24, pady=(5, 8))

tk.Label(filter_frame, text="Search", bg=LIGHT["bg"], fg=LIGHT["text"],
         font=("Arial", 9, "bold")).grid(row=0, column=0, sticky="w", padx=4)
search_entry = tk.Entry(filter_frame, textvariable=search_var, width=24, font=("Arial", 10))
search_entry.grid(row=1, column=0, padx=4, pady=4, sticky="ew")

def add_filter(label, variable, values, column):
    tk.Label(filter_frame, text=label, bg=LIGHT["bg"], fg=LIGHT["text"],
             font=("Arial", 9, "bold")).grid(row=0, column=column, sticky="w", padx=4)
    box = ttk.Combobox(filter_frame, textvariable=variable, values=values,
                       state="readonly", width=15)
    box.grid(row=1, column=column, padx=4, pady=4, sticky="ew")
    return box

add_filter("Status", status_var, ["All", "Pending", "Completed", "Overdue"], 1)
add_filter("Category", filter_category_var,
           ["All", "Personal", "College", "Work", "Health", "Other"], 2)
add_filter("Priority", filter_priority_var, ["All", "High", "Medium", "Low"], 3)
add_filter("Sort by", sort_var,
           ["Newest First", "Due Date (Soonest)", "Priority (High to Low)", "Category", "Name"], 4)

for col in range(5):
    filter_frame.grid_columnconfigure(col, weight=1)

# Task table
list_frame = tk.Frame(root, bg=LIGHT["bg"])
list_frame.pack(fill="both", expand=True, padx=24, pady=(4, 8))

columns = ("title", "category", "priority", "due_date", "status")
task_tree = ttk.Treeview(list_frame, columns=columns, show="headings", selectmode="browse")
task_tree.heading("title", text="TASK")
task_tree.heading("category", text="CATEGORY")
task_tree.heading("priority", text="PRIORITY")
task_tree.heading("due_date", text="DUE DATE")
task_tree.heading("status", text="STATUS")
task_tree.column("title", width=390, anchor="w")
task_tree.column("category", width=130, anchor="center")
task_tree.column("priority", width=110, anchor="center")
task_tree.column("due_date", width=140, anchor="center")
task_tree.column("status", width=130, anchor="center")

vertical_scroll = ttk.Scrollbar(list_frame, orient="vertical", command=task_tree.yview)
task_tree.configure(yscrollcommand=vertical_scroll.set)
task_tree.pack(side="left", fill="both", expand=True)
vertical_scroll.pack(side="right", fill="y")
task_tree.bind("<<TreeviewSelect>>", load_selected_into_form)

# Footer actions
footer_frame = tk.Frame(root, bg=LIGHT["bg"])
footer_frame.pack(fill="x", padx=24, pady=(0, 16))
make_button(footer_frame, "Export to CSV", export_csv, "#0F766E").pack(side="left", padx=4)
make_button(footer_frame, "Clear All Tasks", clear_all_tasks, "#B91C1C").pack(side="left", padx=4)
tk.Label(
    footer_frame, text="Tip: Select a task to edit, complete, or delete it.",
    bg=LIGHT["bg"], fg=LIGHT["muted"], font=("Arial", 9)
).pack(side="right", padx=5)

# Live search and filters
for variable in (search_var, status_var, filter_category_var, filter_priority_var, sort_var):
    variable.trace_add("write", on_filter_change)

load_tasks()
apply_theme()
refresh_all()
root.after(500, show_overdue_alert)
title_entry.focus_set()

root.mainloop()

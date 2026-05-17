import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

# ========== Модуль 1: Работа с базой данных ==========
def init_db():
    conn = sqlite3.connect('expenses.db')
    cur = conn.cursor()
    # Таблица категорий
    cur.execute('''CREATE TABLE IF NOT EXISTS categories
                   (id INTEGER PRIMARY KEY, name TEXT UNIQUE)''')
    # Таблица записей
    cur.execute('''CREATE TABLE IF NOT EXISTS expenses
                   (id INTEGER PRIMARY KEY,
                    amount REAL,
                    category_id INTEGER,
                    date TEXT,
                    comment TEXT,
                    FOREIGN KEY(category_id) REFERENCES categories(id))''')
    # Добавим категории по умолчанию
    for cat in ['Еда', 'Транспорт', 'Развлечения']:
        try:
            cur.execute("INSERT INTO categories (name) VALUES (?)", (cat,))
        except:
            pass
    conn.commit()
    conn.close()

# Модуль 1 (сохранение записи)
def add_expense(amount, category_name, comment):
    if not amount or amount <= 0:
        raise ValueError("Сумма должна быть положительным числом")
    conn = sqlite3.connect('expenses.db')
    cur = conn.cursor()
    # Найдём id категории
    cur.execute("SELECT id FROM categories WHERE name=?", (category_name,))
    cat_id = cur.fetchone()[0]
    date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute("INSERT INTO expenses (amount, category_id, date, comment) VALUES (?, ?, ?, ?)",
                (amount, cat_id, date_str, comment))
    conn.commit()
    last_id = cur.lastrowid
    conn.close()
    return last_id

# Модуль 2 (показать список записей)
def get_all_expenses():
    conn = sqlite3.connect('expenses.db')
    cur = conn.cursor()
    cur.execute('''SELECT expenses.id, expenses.amount, categories.name, expenses.date, expenses.comment
                   FROM expenses JOIN categories ON expenses.category_id = categories.id
                   ORDER BY expenses.date DESC''')
    rows = cur.fetchall()
    conn.close()
    return rows  # каждая строка: (id, сумма, категория, дата, комментарий)

# Модуль 3 (подсчёт итоговой суммы)
def get_total_sum():
    conn = sqlite3.connect('expenses.db')
    cur = conn.cursor()
    cur.execute("SELECT SUM(amount) FROM expenses")
    total = cur.fetchone()[0]
    conn.close()
    return total if total else 0

# Удаление записи
def delete_expense(expense_id):
    conn = sqlite3.connect('expenses.db')
    cur = conn.cursor()
    cur.execute("DELETE FROM expenses WHERE id=?", (expense_id,))
    conn.commit()
    conn.close()

# ========== Интерфейс (Tkinter) ==========
class ExpenseApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Личная книжка учёта расходов")
        self.root.geometry("700x500")

        # Верхняя панель: ввод данных
        frame_input = tk.Frame(root)
        frame_input.pack(pady=10)

        tk.Label(frame_input, text="Сумма:").grid(row=0, column=0)
        self.amount_entry = tk.Entry(frame_input, width=10)
        self.amount_entry.grid(row=0, column=1)

        tk.Label(frame_input, text="Категория:").grid(row=0, column=2)
        self.category_var = tk.StringVar()
        self.category_combo = ttk.Combobox(frame_input, textvariable=self.category_var, width=12)
        self.category_combo['values'] = self.get_categories()
        self.category_combo.grid(row=0, column=3)

        tk.Label(frame_input, text="Комментарий:").grid(row=0, column=4)
        self.comment_entry = tk.Entry(frame_input, width=20)
        self.comment_entry.grid(row=0, column=5)

        self.add_btn = tk.Button(frame_input, text="Добавить", command=self.add_click)
        self.add_btn.grid(row=0, column=6, padx=10)

        # Таблица для списка трат
        self.tree = ttk.Treeview(root, columns=('ID','Сумма','Категория','Дата','Комментарий'), show='headings')
        self.tree.heading('ID', text='ID')
        self.tree.heading('Сумма', text='Сумма (руб)')
        self.tree.heading('Категория', text='Категория')
        self.tree.heading('Дата', text='Дата')
        self.tree.heading('Комментарий', text='Комментарий')
        self.tree.column('ID', width=30)
        self.tree.column('Сумма', width=100)
        self.tree.column('Категория', width=100)
        self.tree.column('Дата', width=140)
        self.tree.column('Комментарий', width=200)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Кнопка удаления и метка итога
        frame_bottom = tk.Frame(root)
        frame_bottom.pack(pady=5)

        self.del_btn = tk.Button(frame_bottom, text="Удалить выбранную запись", command=self.delete_click)
        self.del_btn.pack(side=tk.LEFT, padx=5)

        self.total_label = tk.Label(frame_bottom, text="Общая сумма: 0 руб", font=('Arial', 12, 'bold'))
        self.total_label.pack(side=tk.LEFT, padx=30)

        # Кнопка показа статистики
        self.stats_btn = tk.Button(frame_bottom, text="Показать статистику", command=self.show_stats)
        self.stats_btn.pack(side=tk.LEFT, padx=5)

        # Загружаем данные
        self.refresh_list()

    def get_categories(self):
        conn = sqlite3.connect('expenses.db')
        cur = conn.cursor()
        cur.execute("SELECT name FROM categories")
        cats = [row[0] for row in cur.fetchall()]
        conn.close()
        return cats

    def refresh_list(self):
        # Очищаем таблицу
        for row in self.tree.get_children():
            self.tree.delete(row)
        # Загружаем из БД
        expenses = get_all_expenses()
        for exp in expenses:
            self.tree.insert('', tk.END, values=exp)
        # Обновляем итог
        total = get_total_sum()
        self.total_label.config(text=f"Общая сумма: {total} руб")

    def add_click(self):
        try:
            amount = float(self.amount_entry.get())
            category = self.category_var.get()
            comment = self.comment_entry.get()
            if amount <= 0:
                messagebox.showerror("Ошибка", "Сумма должна быть больше 0")
                return
            if not category:
                messagebox.showerror("Ошибка", "Выберите категорию")
                return
            add_expense(amount, category, comment)
            self.amount_entry.delete(0, tk.END)
            self.comment_entry.delete(0, tk.END)
            self.refresh_list()
        except ValueError as e:
            messagebox.showerror("Ошибка", f"Некорректная сумма: {e}")

    def delete_click(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите запись для удаления")
            return
        item = self.tree.item(selected[0])
        expense_id = item['values'][0]
        delete_expense(expense_id)
        self.refresh_list()

    def show_stats(self):
        conn = sqlite3.connect('expenses.db')
        cur = conn.cursor()
        # Статистика по категориям
        cur.execute('''SELECT categories.name, SUM(expenses.amount)
                       FROM expenses JOIN categories ON expenses.category_id = categories.id
                       GROUP BY categories.name''')
        stats = cur.fetchall()
        conn.close()
        stats_text = "Статистика расходов:\n\n"
        for cat, total in stats:
            stats_text += f"{cat}: {total} руб\n"
        messagebox.showinfo("Статистика", stats_text)

# Запуск программы
if __name__ == "__main__":
    init_db()
    root = tk.Tk()
    app = ExpenseApp(root)
    root.mainloop()

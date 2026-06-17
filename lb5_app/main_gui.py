import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import time
import os
import threading

# Импортируем функции из твоих модулей
from generator import generate_huge_csv
from external_sort import external_sort_py

class SortApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Внешняя сортировка — Успеваемость учащихся")
        self.root.geometry("600x650") # Увеличили окно для отображения результатов
        
        # Переменные интерфейса
        self.key_var = tk.StringVar(value="Дата")
        self.dir_var = tk.StringVar(value="По возрастанию")
        self.engine_var = tk.StringVar(value="C++")
        self.lines_to_show_var = tk.StringVar(value="10") # По умолчанию показывать 10 строк
        
        # --- БЛОК 1: ПОДГОТОВКА ДАННЫХ ---
        gen_frame = ttk.LabelFrame(root, text=" Подготовка данных ", padding=10)
        gen_frame.pack(fill="x", padx=15, pady=5)
        
        self.btn_gen = ttk.Button(gen_frame, text="Сгенерировать файл данных (data.csv)", command=self.start_generation)
        self.btn_gen.pack(fill="x")
        
        # --- БЛОК 2: НАСТРОЙКИ СОРТИРОВКИ ---
        frame = ttk.LabelFrame(root, text=" Настройки сортировки ", padding=10)
        frame.pack(fill="x", padx=15, pady=5)
        
        # Выбор критерия
        ttk.Label(frame, text="Критерий (Поле):").grid(row=0, column=0, sticky="w", pady=5)
        self.key_combo = ttk.Combobox(frame, textvariable=self.key_var, state="readonly", width=22)
        self.key_combo['values'] = ("Дата", "ID Студента", "Предмет", "Оценка")
        self.key_combo.grid(row=0, column=1, pady=5, padx=10)
        
        # Выбор направления
        ttk.Label(frame, text="Направление:").grid(row=1, column=0, sticky="w", pady=5)
        self.dir_combo = ttk.Combobox(frame, textvariable=self.dir_var, state="readonly", width=22)
        self.dir_combo['values'] = ("По возрастанию", "По убыванию")
        self.dir_combo.grid(row=1, column=1, pady=5, padx=10)
        
        # Выбор движка
        ttk.Label(frame, text="Движок выполнения:").grid(row=2, column=0, sticky="w", pady=5)
        engine_frame = ttk.Frame(frame)
        engine_frame.grid(row=2, column=1, sticky="w", padx=10, pady=5)
        ttk.Radiobutton(engine_frame, text="C++ (Быстрый)", variable=self.engine_var, value="C++").pack(side="left", padx=5)
        ttk.Radiobutton(engine_frame, text="Python", variable=self.engine_var, value="Python").pack(side="left", padx=5)

        # НАДСТРОЙКА: Количество строк для вывода
        ttk.Label(frame, text="Строк для отображения:").grid(row=3, column=0, sticky="w", pady=5)
        self.entry_lines = ttk.Entry(frame, textvariable=self.lines_to_show_var, width=10)
        self.entry_lines.grid(row=3, column=1, sticky="w", padx=10, pady=5)
        
        # Кнопка запуска сортировки
        self.btn_start = ttk.Button(root, text="Запустить внешнюю сортировку", command=self.run_sorting)
        self.btn_start.pack(pady=10, ipadx=10)
        
        # --- БЛОК 3: ЛОГИ И МЕТРИКИ ВРЕМЕНИ ---
        ttk.Label(root, text="Лог работы приложения:").pack(anchor="w", padx=15)
        self.txt_log = tk.Text(root, height=5, width=70, state="disabled", background="#f0f0f0")
        self.txt_log.pack(padx=15, pady=2)
        
        # --- БЛОК 4: ОТОБРАЖЕНИЕ ОРТСОРТИРОВАННЫХ СТРОК ---
        ttk.Label(root, text="Результат сортировки (первые строки из файла):").pack(anchor="w", padx=15, pady=(5, 0))
        
        # Используем текстовое поле скроллбаром для вывода таблицы/строк результатов
        res_frame = ttk.Frame(root)
        res_frame.pack(fill="both", expand=True, padx=15, pady=5)
        
        self.txt_result = tk.Text(res_frame, height=12, width=70, state="disabled", wrap="none", background="#ffffff")
        scrollbar_y = ttk.Scrollbar(res_frame, orient="vertical", command=self.txt_result.yview)
        scrollbar_x = ttk.Scrollbar(res_frame, orient="horizontal", command=self.txt_result.xview)
        self.txt_result.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        scrollbar_y.pack(side="right", fill="y")
        self.txt_result.pack(side="top", fill="both", expand=True)
        scrollbar_x.pack(side="bottom", fill="x")
        
    def log(self, text):
        self.txt_log.config(state="normal")
        self.txt_log.insert(tk.END, text + "\n")
        self.txt_log.see(tk.END)
        self.txt_log.config(state="disabled")
        self.root.update_idletasks()

    def display_sorted_lines(self, filename="sorted.txt"):
        """Считывает указанное пользователем количество строк и выводит в нижнее окно"""
        try:
            num_lines = int(self.lines_to_show_var.get())
            if num_lines <= 0:
                num_lines = 10
        except ValueError:
            self.log("Предупреждение: Некорректное число строк. Показываем 10 по умолчанию.")
            num_lines = 10

        self.txt_result.config(state="normal")
        self.txt_result.delete("1.0", tk.END) 
        
        if not os.path.exists(filename):
            self.txt_result.insert(tk.END, f"Файл результатов {filename} не найден.")
            self.txt_result.config(state="disabled")
            return

        # Добавляем красивую шапку таблицы для наглядности
        header = f"{'Дата (Unix)':<15} | {'ID Студента':<15} | {'Школьный Предмет':<20} | {'Оценка':<6}\n"
        separator = "-" * 65 + "\n"
        self.txt_result.insert(tk.END, header)
        self.txt_result.insert(tk.END, separator)

        # Читаем ровно num_lines строк из отсортированного CSV-файла
        count = 0
        with open(filename, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = line.split(',')
                if len(parts) == 4:
                    dt, sid, sub, grade = parts
                    # Форматируем строку в виде красивой таблицы с фиксированными отступами
                    formatted_line = f"{dt:<15} | {sid:<15} | {sub:<20} | {grade:<6}\n"
                    self.txt_result.insert(tk.END, formatted_line)
                else:
                    self.txt_result.insert(tk.END, line + "\n")
                
                count += 1
                if count >= num_lines:
                    break
                    
        self.txt_result.config(state="disabled")
        self.log(f"В окне успешно отображено {count} строк.")

    def start_generation(self):
        self.btn_gen.config(state="disabled")
        self.log("Запуск генерации файла успеваемости школьников...")
        
        def thread_target():
            try:
                # Генерируем небольшой чанк для тестов (~100 МБ)
                generate_huge_csv("data.csv", target_size_gb=0.1)
                self.log("Генерация успешно завершена! Файл 'data.csv' готов.")
            except Exception as e:
                self.log(f"Ошибка при генерации: {e}")
            finally:
                self.btn_gen.config(state="normal")
                
        threading.Thread(target=thread_target, daemon=True).start()

    def run_sorting(self):
        input_file = "data.csv"
        output_file = "sorted.txt"
        
        if not os.path.exists(input_file):
            messagebox.showerror("Ошибка", f"Файл {input_file} не найден! Нажмите кнопку генерации данных.")
            return
            
        key_mapping = {"Дата": 0, "ID Студента": 1, "Предмет": 2, "Оценка": 3}
        key_idx = key_mapping[self.key_var.get()]
        
        asc_param = 1 if self.dir_var.get() == "По возрастанию" else 0
        is_asc_bool = (asc_param == 1)
        
        self.log(f"--- Старт сортировки [{self.engine_var.get()}] ---")
        self.log(f"Поле: {self.key_var.get()} | Направление: {self.dir_var.get()}")
        
        if self.engine_var.get() == "C++":
            cmd = ["external_sort.exe", str(key_idx), str(asc_param), input_file, output_file]
            try:
                res = subprocess.run(cmd, capture_output=True, text=True, check=True)
                out_lines = res.stdout.strip().split("\n")
                metrics = [line for line in out_lines if line.startswith("SUCCESS;")]
                if metrics:
                    _, split_t, merge_t, total_t = metrics[0].split(";")
                    self.log(f"Фаза Split: {float(split_t):.3f} сек")
                    self.log(f"Фаза Merge: {float(merge_t):.3f} сек")
                    self.log(f"Общее время: {float(total_t):.3f} сек")
                else:
                    self.log("Сортировка завершена.")
                
                # Вызываем отображение строк после работы C++ движка
                self.display_sorted_lines(output_file)

            except Exception as e:
                messagebox.showerror("Ошибка С++", f"Не удалось выполнить С++ сортировку: {e}")
                
        else: # Движок Python
            start_t = time.time()
            try:
                external_sort_py(input_file, output_file, key_index=key_idx, ascending=is_asc_bool)
                total_t = time.time() - start_t
                self.log(f"Общее время (Python): {total_t:.3f} сек")
                
                # Вызываем отображение строк после работы Python движка
                self.display_sorted_lines(output_file)

            except Exception as e:
                messagebox.showerror("Ошибка Python", f"Ошибка в скрипте: {e}")
                
        self.log("Результат успешно сохранен в sorted.txt\n")

if __name__ == "__main__":
    root = tk.Tk()
    app = SortApp(root)
    root.mainloop()

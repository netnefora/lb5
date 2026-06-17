import csv
import random
import time

def generate_huge_csv(filename="data.csv", target_size_gb=1.05):
    # Фиксируем время начала генерации
    start_time = time.time()
    
    target_bytes = target_size_gb * 1024 * 1024 * 1024
    current_bytes = 0
    
    # Списки данных для новой предметной области "Школьные предметы"
    subjects = ["Математика", "Физика", "Химия", "История", "Литература", "Информатика", "Биология"]
    student_ids = [f"student_{random.randint(10000, 99999)}" for _ in range(5000)]
    
    print(f"Начало генерации файла {filename} объемом {target_size_gb} ГБ...")
    
    # Открываем файл с увеличенным буфером для ускорения записи (10 МБ)
    with open(filename, mode='w', newline='', encoding='utf-8', buffering=10*1024*1024) as f:
        writer = csv.writer(f)
        
        while current_bytes < target_bytes:
            chunk = []
            chunk_bytes = 0
            
            
            for _ in range(100000):
                # Поле 0: Дата (Date)
                dt = random.randint(1735680000, 1767225600)
                # Поле 1: ID Студента (StudentID)
                sid = random.choice(student_ids)
                # Поле 2: Предмет (SubjectName)
                sub = random.choice(subjects)
                # Поле 3: Оценка (Grade) от 2 до 5
                grade = random.randint(2, 5)
                
                row = [str(dt), sid, sub, str(grade)]
                chunk.append(row)
                
                # Считаем примерный размер строки в байтах (символы + запятые + перенос строки)
                chunk_bytes += len(",".join(row)) + 2
                
            writer.writerows(chunk)
            current_bytes += chunk_bytes
            
    end_time = time.time()
    print(f"Файл успешно сгенерирован! Размер: {current_bytes / (1024**3):.2f} GB.")
    print(f"Время генерации: {end_time - start_time:.2f} сек.")

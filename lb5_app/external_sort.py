import os
import heapq
import csv

def get_key_func(key_index):
    if key_index in (0, 3):
        return lambda row: int(row[key_index])
    return lambda row: row[key_index]

def external_sort_py(input_file, output_file, key_index=0, ascending=True, memory_limit_mb=100):
    key_func = get_key_func(key_index)
    memory_limit_bytes = memory_limit_mb * 1024 * 1024
    temp_files = []
    
    # Фаза 1: Разбиение
    with open(input_file, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        chunk = []
        current_bytes = 0
        chunk_idx = 0
        
        for row in reader:
            if not row:
                continue
            chunk.append(row)
            current_bytes += len(",".join(row)) + 2
            
            if current_bytes >= memory_limit_bytes:
                # Сортируем чанк с учетом направления
                chunk.sort(key=key_func, reverse=not ascending)
                tmp_name = f"temp_py_chunk_{chunk_idx}.csv"
                with open(tmp_name, 'w', newline='', encoding='utf-8') as tf:
                    writer = csv.writer(tf)
                    writer.writerows(chunk)
                temp_files.append(tmp_name)
                chunk = []
                current_bytes = 0
                chunk_idx += 1
                
        if chunk:
            chunk.sort(key=key_func, reverse=not ascending)
            tmp_name = f"temp_py_chunk_{chunk_idx}.csv"
            with open(tmp_name, 'w', newline='', encoding='utf-8') as tf:
                writer = csv.writer(tf)
                writer.writerows(chunk)
            temp_files.append(tmp_name)

    # Фаза 2: Слияние (Merge) через heapq
    # Обертка для корректного сравнения направления в куче Python
    class HeapElement:
        def __init__(self, row, file_idx):
            self.row = row
            self.file_idx = file_idx
            self.val = key_func(row)
        def __lt__(self, other):
            if ascending:
                return self.val < other.val
            return self.val > other.val

    handles = [open(tf, 'r', encoding='utf-8') for tf in temp_files]
    readers = [csv.reader(h) for h in handles]
    
    heap = []
    for i, r in enumerate(readers):
        try:
            row = next(r)
            if row:
                heapq.heappush(heap, HeapElement(row, i))
        except StopIteration:
            pass
            
    with open(output_file, 'w', newline='', encoding='utf-8') as out_f:
        writer = csv.writer(out_f)
        while heap:
            element = heapq.heappop(heap)
            writer.writerow(element.row)
            
            try:
                next_row = next(readers[element.file_idx])
                if next_row:
                    heapq.heappush(heap, HeapElement(next_row, element.file_idx))
            except StopIteration:
                pass

    for h in handles:
        h.close()
    for tf in temp_files:
        os.remove(tf)

#include <iostream>
#include <fstream>
#include <vector>
#include <string>
#include <algorithm>
#include <sstream>
#include <queue>
#include <chrono>

using namespace std;

// Структура данных под школьную успеваемость
struct SchoolGrade {
    long long date;          // Поле 0: Дата
    string studentId;        // Поле 1: ID учащегося
    string subjectName;      // Поле 2: Название предмета
    int grade;               // Поле 3: Оценка
    string originalLine;     // Исходная сырая строка
};

int sortKeyIdx = 0;      // Переключатель ключа (0, 1, 2, 3)
bool isAscending = true; // Направление: true - вверх (asc), false - вниз (desc)

// Компаратор для фазы разбиения чанков в RAM
bool compareGrades(const SchoolGrade& a, const SchoolGrade& b) {
    if (sortKeyIdx == 0) {
        return isAscending ? (a.date < b.date) : (a.date > b.date);
    }
    if (sortKeyIdx == 1) {
        return isAscending ? (a.studentId < b.studentId) : (a.studentId > b.studentId);
    }
    if (sortKeyIdx == 2) {
        return isAscending ? (a.subjectName < b.subjectName) : (a.subjectName > b.subjectName);
    }
    if (sortKeyIdx == 3) {
        return isAscending ? (a.grade < b.grade) : (a.grade > b.grade);
    }
    return isAscending ? (a.date < b.date) : (a.date > b.date);
}

// Структура узла минимальной/максимальной кучи для фазы слияния
struct HeapNode {
    SchoolGrade row;
    int fileIdx;
    bool operator>(const HeapNode& other) const {
        if (sortKeyIdx == 0) {
            return isAscending ? (row.date > other.row.date) : (row.date < other.row.date);
        }
        if (sortKeyIdx == 1) {
            return isAscending ? (row.studentId > other.row.studentId) : (row.studentId < other.row.studentId);
        }
        if (sortKeyIdx == 2) {
            return isAscending ? (row.subjectName > other.row.subjectName) : (row.subjectName < other.row.subjectName);
        }
        if (sortKeyIdx == 3) {
            return isAscending ? (row.grade > other.row.grade) : (row.grade < other.row.grade);
        }
        return isAscending ? (row.date > other.row.date) : (row.date < other.row.date);
    }
};

// Парсер CSV-строки
SchoolGrade parseCSV(const string& line) {
    SchoolGrade row; 
    row.originalLine = line;
    stringstream ss(line);
    string dt, sid, sub, gr;
    
    getline(ss, dt, ','); getline(ss, sid, ','); getline(ss, sub, ','); getline(ss, gr, ',');
    
    row.date = (dt.empty()) ? 0 : stoll(dt);
    row.studentId = sid;
    row.subjectName = sub;
    row.grade = (gr.empty()) ? 0 : stoi(gr);
    return row;
}

int main(int argc, char* argv[]) {
    string inFile = "data.csv"; 
    string outFile = "sorted.txt";
    
    // Чтение аргументов командной строки
    if (argc > 1) sortKeyIdx = atoi(argv[1]);
    if (argc > 2) isAscending = (atoi(argv[2]) == 1); // 1 - по возрастанию, 0 - по убыванию
    if (argc > 3) inFile = argv[3];
    if (argc > 4) outFile = argv[4];

    auto start_total = chrono::high_resolution_clock::now();
    auto start_split = chrono::high_resolution_clock::now();
    
    ifstream in(inFile);
    if (!in.is_open()) return 1;

    string line; 
    vector<string> tempFiles; 
    vector<SchoolGrade> chunk;
    size_t currentChunkSizeB = 0; 
    size_t memoryLimitB = 100 * 1024 * 1024; // 100 MB RAM limit
    int chunkIdx = 0;

    // Фаза 1: Разбиение
    while (getline(in, line)) {
        if (line.empty()) continue;
        chunk.push_back(parseCSV(line));
        currentChunkSizeB += line.size() + 2;
        
        if (currentChunkSizeB >= memoryLimitB) {
            sort(chunk.begin(), chunk.end(), compareGrades);
            string tmpName = "temp_cpp_chunk_" + to_string(chunkIdx++) + ".csv";
            ofstream outTmp(tmpName);
            for (const auto& row : chunk) outTmp << row.originalLine << "\n";
            tempFiles.push_back(tmpName); 
            chunk.clear(); 
            currentChunkSizeB = 0;
        }
    }
    if (!chunk.empty()) {
        sort(chunk.begin(), chunk.end(), compareGrades);
        string tmpName = "temp_cpp_chunk_" + to_string(chunkIdx++) + ".csv";
        ofstream outTmp(tmpName);
        for (const auto& row : chunk) outTmp << row.originalLine << "\n";
        tempFiles.push_back(tmpName);
    }
    in.close();
    auto end_split = chrono::high_resolution_clock::now();

    // Фаза 2: Слияние
    auto start_merge = chrono::high_resolution_clock::now();
    vector<ifstream*> files(tempFiles.size());
    priority_queue<HeapNode, vector<HeapNode>, greater<HeapNode>> pq;

    for (size_t i = 0; i < tempFiles.size(); ++i) {
        files[i] = new ifstream(tempFiles[i]);
        if (getline(*files[i], line)) {
            pq.push(HeapNode{parseCSV(line), static_cast<int>(i)});
        }
    }

    ofstream out(outFile);
    while (!pq.empty()) {
        HeapNode node = pq.top(); 
        pq.pop();
        out << node.row.originalLine << "\n";
        if (getline(*files[node.fileIdx], line)) {
            pq.push(HeapNode{parseCSV(line), node.fileIdx});
        }
    }
    out.close();

    for (size_t i = 0; i < tempFiles.size(); ++i) {
        files[i]->close(); delete files[i]; remove(tempFiles[i].c_str());
    }
    auto end_merge = chrono::high_resolution_clock::now();

    double split_t = chrono::duration<double>(end_split - start_split).count();
    double merge_t = chrono::duration<double>(end_merge - start_merge).count();
    double total_t = chrono::duration<double>(chrono::high_resolution_clock::now() - start_total).count();

    cout << "SUCCESS;" << split_t << ";" << merge_t << ";" << total_t << endl;
    return 0;
}
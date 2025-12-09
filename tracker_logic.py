import pandas as pd
import time
import os
from datetime import datetime

CSV_LOG_FILE = "data_monitor/activity_log.csv"
LIMIT_GAME_TIME = 1800 

current_state = "Unknown"
time_accumulator = {"Working": 0, "Gaming": 0, "Unknown": 0}

def khoi_tao_log_va_bo_dem():
    """Khởi tạo file CSV và tải log cũ."""
    global time_accumulator
    if not os.path.exists("data_monitor"):
        os.makedirs("data_monitor")
        
    if os.path.exists(CSV_LOG_FILE):
        try:
            df = pd.read_csv(CSV_LOG_FILE)
            if not df.empty:
                time_accumulator["Working"] = df[df['State'] == 'Working']['Duration_sec'].sum()
                time_accumulator["Gaming"] = df[df['State'] == 'Gaming']['Duration_sec'].sum()
            print(f"[*] Đã tải log cũ. W: {time_accumulator['Working'] // 60}m | G: {time_accumulator['Gaming'] // 60}m.")
        except Exception:
            print("[!] Lỗi đọc file CSV. Bắt đầu bộ đếm từ 0.")
    else:
        df_new = pd.DataFrame(columns=['Timestamp', 'State', 'Duration_sec'])
        df_new.to_csv(CSV_LOG_FILE, index=False)
        print("[*] Đã tạo file log CSV mới.")

def ghi_log_csv(state, duration):
    """Ghi một dòng log vào file CSV."""
    log_data = pd.DataFrame([{
        'Timestamp': datetime.now().timestamp(), 
        'State': state, 
        'Duration_sec': duration
    }])
    log_data.to_csv(CSV_LOG_FILE, mode='a', header=False, index=False)

def phan_loai_trang_thai(full_text):
    """Phân loại trạng thái (Working/Gaming/Unknown) dựa trên từ khóa OCR."""
    text_lower = full_text.lower()
    
    game_keywords = ['steam', 'epic games', 'dota 2', 'league of legends', 'valorant', 'game', 'gaming', 'battle.net']
    
    work_keywords = ['google docs', 'excel', 'word', 'visual studio code', 'pycharm', 'email', 'outlook', 'jira', 'slack', 'notion', 'report']
    
    is_working = any(keyword in text_lower for keyword in work_keywords)
    is_gaming = any(keyword in text_lower for keyword in game_keywords)

    if is_working and not is_gaming:
        return "Working"
    elif is_gaming and not is_working:
        return "Gaming"
    elif is_working and is_gaming:
        return "Working" 
    else:
        return "Unknown"

def cap_nhat_bo_dem(new_state, duration):
    """
    Cập nhật bộ đếm, ghi log trạng thái cũ nếu có thay đổi và kiểm tra cảnh báo.
    """
    global current_state, time_accumulator

    if new_state != current_state and current_state != "Unknown":
        if time_accumulator[current_state] > 0:
            ghi_log_csv(current_state, time_accumulator[current_state])
            time_accumulator[current_state] = 0 
        
        current_state = new_state
    
    elif current_state == "Unknown":
        current_state = new_state

    if current_state in time_accumulator:
        time_accumulator[current_state] += duration
    
    if current_state == "Gaming" and time_accumulator["Gaming"] > LIMIT_GAME_TIME:
        print("\n*** CẢNH BÁO: ĐÃ VƯỢT QUÁ GIỚI HẠN CHƠI GAME HÔM NAY! ***")
    
    return current_state, time_accumulator

def ket_thuc_chuong_trinh():
    """Lưu log lần cuối và in báo cáo."""
    global current_state, time_accumulator
    
    if current_state in time_accumulator and time_accumulator[current_state] > 0:
         ghi_log_csv(current_state, time_accumulator[current_state])
    
    print("\n[BÁO CÁO CUỐI CÙNG] -------------------------------")
    print(f"Tổng làm việc: {time_accumulator['Working'] // 60} phút")
    print(f"Tổng chơi game: {time_accumulator['Gaming'] // 60} phút")
    print("-----------------------------------------------------")
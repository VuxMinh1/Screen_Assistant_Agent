# monitor_agent.py

import time
import os
import sys
from datetime import datetime
from PIL import ImageGrab

# Tải các hàm từ hai file logic
# Giả sử hai file này nằm cùng thư mục với monitor_agent.py

# --- Tải từ aii.py ---
try:
    from aii import (
        pytesseract, 
        OUTPUT_FOLDER, LOG_FILE, INTERVAL, 
        xu_ly_anh_nang_cao, 
        phan_tich_vung_chu, 
        khoi_tao_he_thong, 
        luu_ket_qua
    )
except ImportError:
    print("Lỗi: Không tìm thấy file aii.py. Đảm bảo nó nằm trong cùng thư mục.")
    sys.exit(1)

# --- Tải từ tracker_logic.py ---
try:
    from tracker_logic import (
        CSV_LOG_FILE, LIMIT_GAME_TIME, 
        khoi_tao_log_va_bo_dem, 
        phan_loai_trang_thai, 
        cap_nhat_bo_dem, 
        ket_thuc_chuong_trinh,
        current_state, time_accumulator
    )
except ImportError:
    print("Lỗi: Không tìm thấy file tracker_logic.py. Đảm bảo nó nằm trong cùng thư mục.")
    sys.exit(1)

# Thiết lập giới hạn làm việc (Mới: để minh họa Cảnh báo làm việc)
# Ví dụ: 3 giờ = 10800 giây
LIMIT_WORK_TIME = 10800 

def clear_terminal():
    """Xóa màn hình terminal."""
    os.system('cls' if os.name == 'nt' else 'clear')

def draw_ui(current_time, current_state, acc_times, last_capture_info, alert_message=None):
    """
    Vẽ giao diện người dùng đơn giản trên terminal (Chỉ văn bản).
    """
    clear_terminal()
    
    # Định dạng thời gian tích lũy từ giây sang H:M:S
    def format_time(seconds):
        return time.strftime('%H:%M:%S', time.gmtime(seconds))

    working_time = format_time(acc_times['Working'])
    gaming_time = format_time(acc_times['Gaming'])
    
    # --- Tiêu đề và Thông tin chung ---
    print("###################################################")
    print("## SCREEN-AWARE AI MONITOR AGENT (TEXT-ONLY) ##")
    print("###################################################")
    print(f"| Thoi gian hien tai: {current_time}")
    print(f"| Chu ky theo doi: {INTERVAL} giay")
    print("---------------------------------------------------")
    
    # --- Trạng thái & Bộ đếm ---
    print(f"## TRANG THAI HIEN TAI: **{current_state.upper()}**")
    print(f"## THOI GIAN TICH LUY:")
    print(f"|   -> Lam viec (Working): {working_time}")
    print(f"|   -> Choi game (Gaming): {gaming_time}")
    print("---------------------------------------------------")

    # --- Thông tin chụp cuối cùng ---
    if last_capture_info:
        print("## HOAT DONG VUA GHI NHAN:")
        print(f"|   - Anh: {last_capture_info['file_saved']}")
        print(f"|   - Xu ly: {last_capture_info['process_time']:.2f}s")
        print(f"|   - Tim thay: {last_capture_info['count']} tu")
        print(f"|   - Vung: {last_capture_info['zone']}")
        print(f"|   - Noi dung (Trich): \"{last_capture_info['text'][:50]}...\"")
    print("---------------------------------------------------")
    
    # --- Cảnh báo (Alert) ---
    print("## CANH BAO / THONG BAO:")
    if alert_message:
        print(f"|   *** CANH BAO: {alert_message} ***")
    else:
        print("|   (Khong co canh bao hoat dong)")
        
    print("---------------------------------------------------")
    print("--- Nhấn Ctrl + C để dừng và xem Báo cáo cuối cùng ---")


def main_agent():
    # 1. Khởi tạo hệ thống (Tạo thư mục, tải log)
    khoi_tao_he_thong() # Từ aii.py
    khoi_tao_log_va_bo_dem() # Từ tracker_logic.py
    
    last_capture_info = None
    
    try:
        while True:
            start_process = time.time()
            
            # --- 2. Chụp màn hình và OCR ---
            screenshot = ImageGrab.grab()
            ocr_ready_img = xu_ly_anh_nang_cao(screenshot)
            
            custom_config = r'--oem 3 --psm 3' 
            data = pytesseract.image_to_data(ocr_ready_img, config=custom_config, output_type=pytesseract.Output.DICT)
            
            w, h = ocr_ready_img.size
            full_text, zone, count = phan_tich_vung_chu(data, w, h)
            
            # --- 3. Phân loại và Cập nhật bộ đếm ---
            new_state = phan_loai_trang_thai(full_text)
            
            end_process = time.time()
            thoi_gian_chay = end_process - start_process
            
            # Khoảng thời gian thực sự đã trôi qua kể từ lần chụp trước
            thoi_gian_ngu = max(0, INTERVAL - thoi_gian_chay)
            thoi_gian_thuc = INTERVAL # Giả định interval là thời gian chính xác giữa 2 lần chụp
            
            # Cập nhật bộ đếm và lấy trạng thái mới nhất
            current_state_updated, time_accumulator_updated = cap_nhat_bo_dem(new_state, thoi_gian_thuc)
            
            # --- 4. Lưu kết quả và Chuẩn bị thông tin UI ---
            file_saved = luu_ket_qua(screenshot, full_text, zone, count)
            
            last_capture_info = {
                'file_saved': file_saved,
                'process_time': thoi_gian_chay,
                'count': count,
                'zone': zone,
                'text': full_text
            }
            
            # --- 5. Kiểm tra Cảnh báo ---
            alert_msg = None
            if current_state_updated == "Gaming" and time_accumulator_updated["Gaming"] >= LIMIT_GAME_TIME:
                alert_msg = f"VUOT QUA GIOI HAN CHOI GAME: {LIMIT_GAME_TIME // 60} phut!"
            elif current_state_updated == "Working" and time_accumulator_updated["Working"] >= LIMIT_WORK_TIME:
                alert_msg = f"DA LAM VIEC LIEN TUC: Can nghi ngoi! (Dat {LIMIT_WORK_TIME // 60} phut)"


            # --- 6. Vẽ UI ---
            draw_ui(
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                current_state_updated,
                time_accumulator_updated,
                last_capture_info,
                alert_msg
            )
            
            time.sleep(thoi_gian_ngu)

    except KeyboardInterrupt:
        print("\n[!] Nguoi dung dung chuong trinh.")
        ket_thuc_chuong_trinh() # Từ tracker_logic.py
        
    except Exception as e:
        print(f"\n[!!!] Da xay ra loi nghiem trong: {e}")
        ket_thuc_chuong_trinh()

if __name__ == "__main__":
    main_agent()
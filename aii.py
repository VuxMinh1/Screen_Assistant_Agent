import time
import os
import cv2
import numpy as np
import pytesseract
from PIL import ImageGrab, Image
from pytesseract import Output
from datetime import datetime


pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

OUTPUT_FOLDER = "data_monitor"
LOG_FILE = "ocr_history.txt"
INTERVAL = 5 

def xu_ly_anh_nang_cao(pil_image):
    """
    Biến ảnh màn hình thành dạng 'dễ đọc nhất' cho máy.
    Giúp tăng độ chính xác mà không cần training lại model.
    """
    img_np = np.array(pil_image)
    img_cv = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)

    _, img_thresh = cv2.threshold(img_cv, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    return Image.fromarray(img_thresh)

def phan_tich_vung_chu(ocr_data, width, height):
    """
    Xác định xem chữ đang xuất hiện nhiều ở vùng nào trên màn hình.
    """
    n_boxes = len(ocr_data['level'])
    zones = [0, 0, 0, 0]
    mid_w, mid_h = width / 2, height / 2
    
    detected_words = []
    
    for i in range(n_boxes):
        text = ocr_data['text'][i].strip()
        conf = int(ocr_data['conf'][i])
        
        if conf > 40 and len(text) > 1:
            detected_words.append(text)
            x, y = ocr_data['left'][i], ocr_data['top'][i]
            
            if x < mid_w and y < mid_h: zones[0] += 1
            elif x >= mid_w and y < mid_h: zones[1] += 1
            elif x < mid_w and y >= mid_h: zones[2] += 1
            else: zones[3] += 1

    zone_names = ["Trái-Trên", "Phải-Trên", "Trái-Dưới", "Phải-Dưới"]
    max_zone_idx = zones.index(max(zones))
    
    full_text = " ".join(detected_words)
    return full_text, zone_names[max_zone_idx], len(detected_words)

def khoi_tao_he_thong():
    if not os.path.exists(OUTPUT_FOLDER):
        os.makedirs(OUTPUT_FOLDER)
        print(f"[*] Đã tạo thư mục lưu trữ: {OUTPUT_FOLDER}")

def luu_ket_qua(anh_goc, noi_dung, vung_hoat_dong, so_tu):
    timestamp = datetime.now()
    str_time = timestamp.strftime("%Y-%m-%d_%H-%M-%S")
    ten_anh = f"capture_{str_time}.png"
    path_anh = os.path.join(OUTPUT_FOLDER, ten_anh)
    anh_goc.save(path_anh)
    
    # 2. Ghi Log
    path_log = os.path.join(OUTPUT_FOLDER, LOG_FILE)
    
    log_entry = (
        f"[{str_time}] | Ảnh: {ten_anh} | "
        f"Vùng: {vung_hoat_dong} ({so_tu} từ) | "
        f"Nội dung: {noi_dung[:100]}...\n"
    )
    
    with open(path_log, "a", encoding="utf-8") as f:
        f.write(log_entry)
        
    return ten_anh


def main():
    khoi_tao_he_thong()
    print(f"--- SCREEN AWARE AI IS RUNNING (Interval: {INTERVAL}s) ---")
    print("--- Nhấn Ctrl + C để dừng chương trình ---")

    try:
        while True:
            start_process = time.time()
            
            screenshot = ImageGrab.grab()
            
            ocr_ready_img = xu_ly_anh_nang_cao(screenshot)
            
            custom_config = r'--oem 3 --psm 3' 
            data = pytesseract.image_to_data(ocr_ready_img, config=custom_config, output_type=Output.DICT)
            
            w, h = ocr_ready_img.size
            text, zone, count = phan_tich_vung_chu(data, w, h)
            
            file_saved = luu_ket_qua(screenshot, text, zone, count)
            
            end_process = time.time()
            thoi_gian_chay = end_process - start_process
            
            thoi_gian_ngu = max(0, INTERVAL - thoi_gian_chay)
            
            print(f"> [OK] {file_saved} | Xử lý: {thoi_gian_chay:.2f}s | Tìm thấy: {count} từ tại {zone}")
            
            time.sleep(thoi_gian_ngu)

    except KeyboardInterrupt:
        print("\n[!] Đã dừng chương trình an toàn.")

if __name__ == "__main__":
    main()
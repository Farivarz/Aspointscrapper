import pyautogui
import time
import os
from PIL import Image, ImageDraw

# تنظیمات
pyautogui.PAUSE = 1.0 # مکث بین دستورات برای دیدن دقیق
pyautogui.FAILSAFE = True

# مختصات ثابت شما (طبق عکس‌های کالیبره شده قبلی)
STAGE_1_SEARCH_INPUT = (747, 251)
STAGE_1_FIRST_ROW = (703, 392)
STAGE_1_MENU_AKTIVIEREN = (790, 449)

STAGE_2_TAB_ADRESS = (800, 199) # تب Adress-Segment
# فقط چند فیلد اول مرحله ۲ را برای تست لاگ می‌کنیم
STAGE_2_FIELDS = [
    ("Name 1", (801, 319)),
    ("Name 2", (801, 385)),
    ("Strasse", (800, 515)),
    ("Ort", (849, 580))
]

def debug_action(x, y, action_name, step_number):
    """
    1. موس را می‌برد روی نقطه
    2. اسکرین شات می‌گیرد
    3. روی عکس محل دقیق هدف را با دایره قرمز می‌کشد
    4. عکس را ذخیره می‌کند
    5. کلیک می‌کند
    """
    print(f"--- Step {step_number}: {action_name} ---")
    print(f"Target Coordinates: ({x}, {y})")
    
    # ۱. حرکت آرام موس به سمت هدف (برای اینکه با چشم ببینید)
    pyautogui.moveTo(x, y, duration=0.5)
    
    # ۲. گرفتن مختصات واقعی که موس الان آنجاست
    real_x, real_y = pyautogui.position()
    print(f"Actual Mouse Pos: ({real_x}, {real_y})")
    
    # ۳. گرفتن اسکرین‌شات قبل از کلیک
    screenshot = pyautogui.screenshot()
    
    # ۴. رسم دایره قرمز روی عکس (نقطه‌ای که ربات قصد زدنش را دارد)
    draw = ImageDraw.Draw(screenshot)
    r = 10 # شعاع دایره
    # دایره توخالی قرمز برای نشان دادن هدف
    draw.ellipse((x-r, y-r, x+r, y+r), outline="red", width=3)
    # یک نقطه کوچک وسطش
    draw.ellipse((x-2, y-2, x+2, y+2), fill="red")
    
    # ۵. ذخیره عکس برای بررسی بعدی
    filename = f"Log_{step_number:02d}_{action_name}.png"
    screenshot.save(filename)
    print(f"Saved Log Image: {filename}")
    
    # ۶. انجام کلیک واقعی
    pyautogui.click()
    time.sleep(0.5) # فرصت برای واکنش نرم‌افزار

def run_diagnostic(customer_id):
    print("شروع پروسه عیب‌یابی...")
    print(f"رزولوشن فعلی صفحه: {pyautogui.size()}")
    
    # --- مرحله ۱: ورود داده ---
    # کلیک روی سرچ
    debug_action(STAGE_1_SEARCH_INPUT[0], STAGE_1_SEARCH_INPUT[1], "Click_Search_Input", 1)
    pyautogui.press('backspace')
    pyautogui.write(customer_id)
    pyautogui.press('enter')
    time.sleep(2)
    
    # راست کلیک روی سطر
    print("--- Step 2: Right Click Row ---")
    pyautogui.moveTo(STAGE_1_FIRST_ROW[0], STAGE_1_FIRST_ROW[1], duration=0.5)
    pyautogui.rightClick()
    time.sleep(1)
    
    # انتخاب گزینه Aktivieren
    debug_action(STAGE_1_MENU_AKTIVIEREN[0], STAGE_1_MENU_AKTIVIEREN[1], "Click_Aktivieren", 3)
    
    print("Waiting 5 seconds for Page Load...")
    time.sleep(5) 
    
    # --- مرحله ۲: بررسی تعویض تب ---
    # این حیاتی‌ترین بخش است: آیا تب واقعا عوض می‌شود؟
    debug_action(STAGE_2_TAB_ADRESS[0], STAGE_2_TAB_ADRESS[1], "Click_Tab_AdressSegment", 4)
    time.sleep(2) # صبر برای لود شدن تب
    
    # --- مرحله ۳: بررسی فیلدها ---
    # حالا چند فیلد را چک می‌کنیم
    step_ctr = 5
    for field_name, (fx, fy) in STAGE_2_FIELDS:
        debug_action(fx, fy, f"Click_Field_{field_name}", step_ctr)
        step_ctr += 1

if __name__ == "__main__":
    # پاک کردن لاگ‌های قبلی
    for f in os.listdir():
        if f.startswith("Log_") and f.endswith(".png"):
            os.remove(f)
            
    print("لطفاً نرم‌افزار را باز کنید (Maximize). تا ۵ ثانیه دیگر شروع می‌شود.")
    time.sleep(5)
    run_diagnostic("1003003")
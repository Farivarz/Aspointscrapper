import pyautogui
import pyperclip
import time
import ctypes
from ctypes import wintypes

# =================================================================================
#  تنظیمات سطح پایین ویندوز (Engine)
#  دقیقاً همان ساختاری که شما دیباگ کردید و کار کرد
# =================================================================================

# 1. تنظیم DPI
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()

pyautogui.PAUSE = 0.5
pyautogui.FAILSAFE = True

# 2. تعاریف ارسال سیگنال سخت‌افزاری
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
SC_A = 0x1E
SC_C = 0x2E
SC_CTRL = 0x1D

# نوع ULONG_PTR متناسب با معماری سیستم
ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32

# --- ساختارهای حیاتی (اینها نباید حذف شوند چون سایز Union را تعیین میکنند) ---
class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD),
                ("wScan", wintypes.WORD),
                ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD),
                ("dwExtraInfo", ULONG_PTR)]

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG),
                ("dy", wintypes.LONG),
                ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD),
                ("dwExtraInfo", ULONG_PTR)]

class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wintypes.DWORD),
                ("wParamL", wintypes.WORD),
                ("wParamH", wintypes.WORD)]

class INPUT_I(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT),
                ("mi", MOUSEINPUT),
                ("hi", HARDWAREINPUT)]

class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD),
                ("ii", INPUT_I)]

def send_input(scancode, press=True):
    i = INPUT()
    i.type = INPUT_KEYBOARD
    i.ii.ki.wScan = scancode
    i.ii.ki.time = 0
    i.ii.ki.dwExtraInfo = 0
    flags = KEYEVENTF_SCANCODE
    if not press: flags |= KEYEVENTF_KEYUP
    i.ii.ki.dwFlags = flags
    ctypes.windll.user32.SendInput(1, ctypes.byref(i), ctypes.sizeof(i))

def hardware_ctrl_c():
    """ارسال Ctrl+C سخت‌افزاری"""
    send_input(SC_CTRL, True); time.sleep(0.01)
    send_input(SC_C, True); time.sleep(0.01)
    send_input(SC_C, False); time.sleep(0.01)
    send_input(SC_CTRL, False); time.sleep(0.01)

def hardware_select_all():
    """ارسال Ctrl+A سخت‌افزاری"""
    send_input(SC_CTRL, True); time.sleep(0.01)
    send_input(SC_A, True); time.sleep(0.01)
    send_input(SC_A, False); time.sleep(0.01)
    send_input(SC_CTRL, False); time.sleep(0.1)

# =================================================================================
#  تابع استخراج فیلد (با منطق دیباگ شده شما)
# =================================================================================

def extract_field(x, y, field_name):
    # افست 40 پیکسلی برای کلیک وسط فیلد
    target_x = x + 40
    target_y = y

    # پاکسازی کلیپ‌بورد
    pyperclip.copy("")
    
    # حرکت به موقعیت
    pyautogui.moveTo(target_x, target_y, duration=0.05)
    
    # متد اصلی: 3 بار کلیک (که در تست شما جواب داد)
    pyautogui.click(clicks=3, interval=0.01)
    time.sleep(0.1)
    
    # کپی
    hardware_ctrl_c()
    time.sleep(0.1)
    
    val = pyperclip.paste().strip()
    
    # متد دوم (Fallback): اگر خالی بود، کلیک ساده + Ctrl+A
    if not val:
        pyautogui.click(target_x, target_y)
        time.sleep(0.1)
        hardware_select_all()
        time.sleep(0.2) # زمان برای هایلایت شدن
        hardware_ctrl_c()
        time.sleep(0.1)
        val = pyperclip.paste().strip()

    status = val if val else "[EMPTY]"
    print(f"      > {field_name}: {status}")
    return val

# =================================================================================
#  پیکربندی مراحل (STEPS CONFIGURATION)
# =================================================================================

STEPS_CONFIG = {
    "Step 2 (Adress)": {
        "tab_click": None, 
        "fields": {
             "Name 1": (801, 349), "Name 2": (801, 385), "Name 3": (799, 417), "Name 4": (799, 450),
             "Strasse": (800, 515), "Postf.": (749, 549), "Ort": (849, 580), "Land": (672, 615),
             "Telefon": (849, 679), "Telefax": (800, 715), "Mobil": (799, 748), "e-mail": (799, 779),
             "WWW": (801, 815), "Ordner": (799, 847), "Matchcode": (1648, 351), "Kurzname": (1650, 383),
             "ILN": (1547, 448), "PLZ Str": (1600, 514), "PLZ PF": (1566, 549), "In/Ausland": (1549, 613),
             "Sprache": (1535, 676), "Sachbearb": (1542, 711)
        }
    },
    "Step 3 (Pflege Zusatz)": {
        "tab_click": (800, 199), 
        "fields": {
            "Rechnung EDI": (999, 317), "Lieferschein EDI": (999, 350), "NVE 2023": (998, 375)
        }
    },
    "Step 4 (EG-Segment)": {
        "tab_click": (749, 202),
        "fields": { 
            "Branche": (1198, 416), "Land": (777, 518), "ID-Nummer": (899, 547),
            "Lfd-Nummer": (789, 579), "Steuernummer": (849, 648), "Belegnummer": (948, 775), "Datum": (838, 815)
        }
    },
    "Step 5 (Versand-Segment)": {
        "tab_click": (1032, 199),
        "fields": { 
            "Fracht": (899, 313), "Fracht frei ab": (850, 348), "Fracht frei kg": (849, 382),
            "Vers.Tour": (824, 449), "Versandart": (831, 482), "Versandzeit": (800, 514),
            "Lieferbed": (837, 581), "Ausl-Lagerort": (879, 650), "Lagerhierarchie": (823, 675)
        }
    },
    "Step 6 (Zahlungsbed)": {
        "tab_click": (1172, 198),
        "fields": { 
            "Zahlungs-Bed": (961, 418), "Tage 1": (636, 583), "Skonto 1": (1224, 580),
            "Tage 2": (635, 614), "Skonto 2": (1221, 614), "Tage 3": (642, 645), "Skonto 3": (1222, 646)
        }
    },
    "Step 7 (WWS-Segment 1)": {
        "tab_click": (1309, 199),
        "fields": { 
            # کلیک 20 حذف شد
            "Verkaufsgebiet": (801, 285), "Hauptgruppe": (794, 319), "Untergruppe": (799, 350),
            "Zielgruppe": (800, 383), "Konditionsgr": (845, 418), "Statistik-Nr": (847, 456),
            "Verbandsnr": (917, 483), "Verb.Mitglied": (900, 514), "Artikellistung": (780, 551),
            "Haupt-Vertr": (797, 583), "Prov.Schlussel 1": (797, 613), "Tour 1": (792, 648),
            "Tour 1 Wert": (849, 651), "Unter-Vertr": (780, 678), "Prov.Schlussel 2": (776, 718),
            "Tour 2": (775, 747), "Tour 2 Wert": (849, 747), "Kundenart": (768, 779),
            "Sperr-Kz": (773, 813), "Anteil 1": (1730, 613), # Pflege Verkauf removed
            "Anteil 2": (1742, 718), "Ab": (1737, 811)
        }
    },
    "Step 8 (WWS-Segment 2)": {
        "tab_click": (1466, 200),
        "fields": { 
            "Ansprechpartner": (1049, 316), "Lief.Nr": (979, 349), "Wahrung": (1049, 383),
            "Mehrwertsteuer": (849, 416), "Bonitats": (846, 449), "Teillieferung": (850, 483),
            "Abrechnungsart": (847, 516), "Abrech.Periode": (851, 544), "Preishierarchie": (1047, 582),
            "Preisliste": (851, 619), "Zu/Absch": (851, 650), "Valutatage": (848, 672),
            "Konsignat": (997, 712), "Etikettenart": (853, 745), "Kreditlimit": (850, 817),
            "Kreditversich": (1101, 845), "Kreditvers 2": (1593, 846), 
            "Kreditvers 3": (851, 846), "Kundenlager": (1101, 845), "Kreditvers 4": (1584, 817) 
        }
    },
    "Step 9 (WWS-Segment 3)": {
        "tab_click": (1633, 197),
        "fields": { 
            "Versandadr": (952, 349), "Rechnungsadr": (950, 379), "Angebotsadr": (948, 416),
            "Auftragsbest": (950, 448), "Abweich": (947, 476), "Text-Schl": (1498, 478),
            "Kopien AN": (847, 577), "Kopien AB": (927, 582), "Kopien LI": (994, 576),
            "Kopien RE": (1066, 574), "Kopien GU": (1138, 576), "Verpack": (847, 680),
            "Frachtkost": (852, 713), "Bonustaffel": (1591, 612), "Festbonus": (1591, 648),
            "Wert 1": (816, 775), "Autom.Freigabe": (931, 808), "Grune Punkt": (1581, 679),
            "Maut": (1579, 725), "Menge 1": (1609, 776), "Menge 2": (1595, 811), "Menge 3": (1622, 837)
        }
    },
    "Step 10 (Kommunikation)": {
        "tab_click": (1743, 201),
        "fields": { 
            "Angebot": (1049, 379), "Auftragsbest": (1049, 415), "Proforma": (1048, 448),
            "Picking": (1049, 481), "Lieferschein": (1049, 549), "Rechnung": (1050, 675),
            "Edifact 1": (1549, 383), "Edifact 2": (1549, 415), "Edifact 3": (1547, 447),
            "Edifact 4": (1547, 486), "EdiLf": (1584, 547), "EdiRe": (1594, 672),
            "Fax 1": (1743, 377), "Fax 2": (1728, 423), "Fax 3": (1729, 449),
            "Fax 4": (1728, 482), "Fax 5": (1723, 544), "Fax 6": (1735, 678)
        }
    }
}

# =================================================================================
#  اجرای اصلی
# =================================================================================

def process_customer(customer_id):
    print(f"\n>>> شروع مشتری: {customer_id}")
    
    # --- Step 1: جستجو ---
    pyautogui.click(747, 251, clicks=2)
    pyautogui.press('backspace')
    pyautogui.write(customer_id)
    pyautogui.press('enter')
    time.sleep(2.5)

    pyautogui.rightClick(703, 392)
    time.sleep(0.5)
    pyautogui.click(790, 449) # Aktivieren
    print("    منتظر باز شدن فرم (۵ ثانیه)...")
    time.sleep(5)

    all_data = {}

    # --- حلقه مراحل 2 تا 10 ---
    for step_name, config in STEPS_CONFIG.items():
        print(f"    -> در حال انجام: {step_name}")
        
        # کلیک تب (اگر باشد)
        if config["tab_click"]:
            tx, ty = config["tab_click"]
            pyautogui.click(tx, ty)
            time.sleep(2) # افزایش زمان لود تب برای اطمینان
        
        # استخراج فیلدها
        step_data = {}
        for fname, (fx, fy) in config["fields"].items():
            step_data[fname] = extract_field(fx, fy, fname)
        
        all_data[step_name] = step_data

    # --- خروج (Cancel) ---
    print("    -> پایان. بستن پنجره...")
    pyautogui.click(1481, 924) 
    time.sleep(2)
    
    return all_data

if __name__ == "__main__":
    customers = ["1003003", "1004000"]
    print("برنامه ۵ ثانیه دیگر شروع می‌شود...")
    time.sleep(5)
    
    for cid in customers:
        try:
            data = process_customer(cid)
            # ذخیره فایل
            with open(f"FinalResult_{cid}.txt", "w", encoding="utf-8") as f:
                for step, content in data.items():
                    f.write(f"\n=== {step} ===\n")
                    for k, v in content.items():
                        f.write(f"{k}: {v}\n")
            print(f"*** داده‌های {cid} ذخیره شد. ***")
        except Exception as e:
            print(f"ERROR: {e}")
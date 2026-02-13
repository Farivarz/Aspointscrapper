import pyautogui
import pyperclip
import time
import ctypes
from ctypes import wintypes
import json
import os
from datetime import datetime
import csv
import threading

# =================================================================================
#  Windows‑Low‑Level‑Einstellungen (Engine)
#  Genau die Struktur, die Sie zuvor debuggt haben und die funktioniert hat
# =================================================================================

# 1. DPI‑Einstellung
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()

pyautogui.PAUSE = 0.01  # Reduced from 0.5 to 0.01 for faster execution
pyautogui.FAILSAFE = True

# 2. Definition der Hardware‑Signaleingabe
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
SC_A = 0x1E
SC_C = 0x2E
SC_CTRL = 0x1D

# ULONG_PTR‑Typ je nach Systemarchitektur
ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32

# --- Wichtige Strukturen (dürfen nicht entfernt werden, bestimmen die Größe der Union) ---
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

# =================================================================================
#  Maussteuerung und ESC‑Taste (Maus sperren + Stopp mit ESC)
# =================================================================================

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

WH_MOUSE_LL = 14
LLMHF_INJECTED = 0x00000001
VK_ESCAPE = 0x1B


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", wintypes.POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


LowLevelMouseProc = ctypes.WINFUNCTYPE(
    ctypes.c_long, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
)

mouse_hook = None
mouse_callback = None
stop_requested = False  # Wird True, wenn ESC gedrückt wurde
input_blocked = False   # Gibt an, ob BlockInput aktuell aktiv ist


def low_level_mouse_proc(nCode, wParam, lParam):
    """
    Low‑Level‑Maus‑Hook:
    - durch das System injizierte Ereignisse (SendInput/pyautogui) werden erlaubt
    - physische Benutzereingaben mit der Maus werden blockiert
    """
    global mouse_hook
    if nCode < 0:
        return user32.CallNextHookEx(mouse_hook, nCode, wParam, lParam)

    info = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents

    # Wenn das Ereignis injiziert (systemseitig) ist, durchlassen
    if info.flags & LLMHF_INJECTED:
        return user32.CallNextHookEx(mouse_hook, nCode, wParam, lParam)

    # Andernfalls das Mausereignis des Benutzers blockieren
    return 1


def mouse_and_hotkey_loop():
    """
    Separater Thread für:
    - Sperren der Maus (WH_MOUSE_LL‑Hook)
    - Ausführen der Message‑Loop, damit der Hook aktiv bleibt
    Wenn stop_requested=True wird, werden die Hooks wieder freigegeben.
    """
    global mouse_hook, mouse_callback, stop_requested

    mouse_callback = LowLevelMouseProc(low_level_mouse_proc)
    mouse_hook = user32.SetWindowsHookExW(
        WH_MOUSE_LL, mouse_callback, kernel32.GetModuleHandleW(None), 0
    )
    if not mouse_hook:
        print("WARNING: Konnte die Maus nicht sperren (SetWindowsHookEx fehlgeschlagen).")

    msg = wintypes.MSG()
    while not stop_requested:
        res = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
        if res == 0 or res == -1:
            break

        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))

    # آزاد کردن هوک و هات‌کی
    if mouse_hook:
        user32.UnhookWindowsHookEx(mouse_hook)
        mouse_hook = None


def set_input_blocked(block: bool) -> bool:
    """
    Aktiviert/deaktiviert BlockInput, um physische Maus‑/Tastatureingaben zu sperren.
    Gibt True zurück, wenn der Aufruf erfolgreich war.
    """
    global input_blocked
    try:
        if user32.BlockInput(bool(block)):
            input_blocked = block
            if block:
                print("BlockInput aktiviert: Physische Maus‑/Tastatureingaben werden gesperrt.")
            else:
                print("BlockInput deaktiviert: Steuerung wurde dem Benutzer zurückgegeben.")
            return True
        else:
            print("WARNING: BlockInput konnte nicht ausgeführt werden (Rückgabewert = 0).")
            return False
    except Exception as e:
        print(f"WARNING: BlockInput fehlgeschlagen: {e}")
        return False


def esc_stop_requested():
    """
    Prüft, ob der Benutzer ESC gedrückt hat.
    Falls ja, wird stop_requested auf True gesetzt.
    """
    global stop_requested
    if stop_requested:
        return True

    # Das höchste Bit ist 1, wenn die Taste im Zustand „down“ ist
    if user32.GetAsyncKeyState(VK_ESCAPE) & 0x8000:
        stop_requested = True
        print("ESC empfangen -> Skript wird gestoppt und die Maus freigegeben.")
        # Eingaben für den Benutzer wieder freigeben
        set_input_blocked(False)
        return True

    return False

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
    """Hardware‑Ctrl+C senden"""
    send_input(SC_CTRL, True)
    send_input(SC_C, True)
    send_input(SC_C, False)
    send_input(SC_CTRL, False)
    time.sleep(0.01)  # Single sleep after all inputs

def hardware_select_all():
    """Hardware‑Ctrl+A senden (Alles markieren)"""
    send_input(SC_CTRL, True)
    send_input(SC_A, True)
    send_input(SC_A, False)
    send_input(SC_CTRL, False)
    time.sleep(0.05)  # Reduced from 0.1 to 0.05

# =================================================================================
#  Feld‑Extraktionsfunktion (mit Ihrer bereits getesteten Logik)
# =================================================================================

def extract_field(x, y, field_name):
    # Verwendung der exakten übergebenen Position (kein Offset)
    target_x = x
    target_y = y

    # Zwischenablage leeren
    pyperclip.copy("")
    
    # Zur Position bewegen (schnelle Bewegung)
    pyautogui.moveTo(target_x, target_y, duration=0.01)
    
    # Hauptmethode: 3‑fach‑Klick (hat in Ihrem Test funktioniert)
    pyautogui.click(clicks=3, interval=0.005)
    time.sleep(0.03)  # Reduced from 0.1 to 0.03
    
    # Kopieren
    hardware_ctrl_c()
    time.sleep(0.02)  # Reduced from 0.1 to 0.02
    
    val = pyperclip.paste().strip()
    
    # Zweite Methode (Fallback): wenn leer, einfacher Klick + Ctrl+A
    if not val:
        pyautogui.click(target_x, target_y)
        time.sleep(0.02)  # Reduced from 0.1 to 0.02
        hardware_select_all()
        time.sleep(0.05)  # Reduced from 0.2 to 0.05
        hardware_ctrl_c()
        time.sleep(0.02)  # Reduced from 0.1 to 0.02
        val = pyperclip.paste().strip()

    # Nur den Wert zurückgeben; Feld‑Logs wurden entfernt, um das Terminal schlank zu halten
    return val

# =================================================================================
#  Schrittkonfiguration (STEPS CONFIGURATION)
# =================================================================================

STEPS_CONFIG = {
    # JSON‑Schritt 3: Haupt‑Adressseite
    "Step 3 (Adress)": {
        "tab_click": None,
        "fields": {
            "Name1": (796, 350),
            "Name2": (799, 384),
            "Name3": (799, 416),
            "Name4": (799, 449),
            "Strasse": (802, 515),
            "Postf": (765, 550),
            "Ort": (899, 579),
            "Land": (655, 616),
            "Telefon": (799, 683),
            "Fax": (801, 712),
            "Mobil": (794, 747),
            "Email": (791, 779),
            "WWW": (898, 813),
            "Ordner": (776, 848),
            "Matchcode": (1599, 350),
            "Kurzname": (1601, 383),
            "ILN": (1578, 448),
            "PLZ_Str": (1581, 517),
            "PLZ_PF": (1577, 550),
            "In_Ausland": (1546, 614),
            "Sprache": (1534, 678),
            "Sachbearb": (1535, 715),
        },
    },
    # JSON‑Schritt 4: Rechnung / Lieferschein EDI
    "Step 4 (Pflege Zusatz)": {
        # aus JSON‑Schritt 3 -> point_index 26 (nextstep)
        "tab_click": (599, 201),
        "fields": {
            "Rechnung_EDI_Nr": (999, 318),
            "Lieferschein_EDI_Nr": (994, 354),
        },
    },
    # JSON‑Schritt 5: EG‑Segment
    "Step 5 (EG-Segment)": {
        # aus JSON‑Schritt 4 -> point_index 29 (nextstep)
        "tab_click": (739, 200),
        "fields": {
            "Branche": (1200, 416),
            "Land": (771, 519),
            "ID_Nummer": (896, 549),
            "Lfd_Nummer": (778, 582),
            "Steuernummer": (919, 649),
        },
    },
    # JSON‑Schritt 6: Versand‑Segment
    "Step 6 (Versand-Segment)": {
        # aus JSON‑Schritt 5 -> point_index 35 (nextstep)
        "tab_click": (1015, 201),
        "fields": {
            "Versandart": (814, 483),
            "Lieferbed": (820, 583),
        },
    },
    # JSON‑Schritt 7: Zahlungsbedingungen
    "Step 7 (Zahlungsbed)": {
        # aus JSON‑Schritt 6 -> point_index 38 (nextstep)
        "tab_click": (1161, 202),
        "fields": {
            "Zahlungbed_Schluessel": (954, 415),
            "Tage1": (651, 582),
            "Skonto1": (1213, 582),
            "Tage2": (650, 615),
            "Skonto2": (1213, 615),
            "Tage3": (645, 648),
            "Skonto3": (1215, 649),
        },
    },
    # JSON‑Schritt 8: WWS‑Segment 1
    "Step 8 (WWS-Segment 1)": {
        # aus JSON‑Schritt 7 -> point_index 46 (nextstep)
        "tab_click": (1304, 199),
        "fields": {
            "Verkaufsgebiet": (774, 286),
            "Hauptgrupper": (773, 316),
            "Zielgruppe": (769, 383),
            "Konditionsgruppe": (766, 413),
            "Statistiknummer": (766, 449),
            "Artikellistung": (765, 549),
            "Haupt_Vert": (762, 584),
            "Prov_Schluessel": (762, 610),
            "Tour1": (760, 647),
            "Tour1_LfdNr": (843, 646),
            "Unter_Vert": (763, 678),
            "Prov_Schluessel2": (761, 716),
            "Tour2": (759, 749),
            "Tour2_LfdNr": (841, 747),
            "Kundenart": (762, 783),
            "Sperr_Kz": (764, 812),
            "Sperr_Kz_Datum": (1738, 811),
            "Prov1_Anteil": (1743, 617),
            "Prov2_Anteil": (1732, 710),
        },
    },
    # JSON‑Schritt 9: WWS‑Segment 2
    "Step 9 (WWS-Segment 2)": {
        # aus JSON‑Schritt 8 -> point_index 66 (nextstep)
        "tab_click": (1469, 198),
        "fields": {
            "Ansprechpartner": (924, 315),
            "Waehrung": (908, 381),
            "Mehrwertsteuer": (851, 418),
            "Teillieferung": (849, 486),
            "Abrechnungsart": (840, 520),
        },
    },
    # JSON‑Schritt 10: WWS‑Segment 3
    "Step 10 (WWS-Segment 3)": {
        # aus JSON‑Schritt 9 -> point_index 72 (nextstep)
        "tab_click": (1609, 200),
        "fields": {
            "Versandadresse": (920, 354),
            "Rechnungsadresse": (917, 385),
            "Angebotadresse": (913, 417),
            "Auftragsadresse": (907, 448),
            "Abweich_Debitor": (905, 483),
        },
    },
}

# =================================================================================
#  Hauptausführung
# =================================================================================

def process_customer(customer_id):
    # Wenn ESC gedrückt wurde, diesen Kunden überspringen
    if esc_stop_requested():
        return {}
    # --- Schritt 1: Suche (basierend auf JSON: Kundennummer) ---
    # JSON‑Schritt 1, point_index 1: x=749, y=250
    pyautogui.click(749, 250, clicks=2)
    pyautogui.press('backspace')
    pyautogui.write(customer_id)
    pyautogui.press('enter')
    time.sleep(1.0)  # Reduced from 2.5 to 1.0

    # JSON‑Schritt 2, point_index 2: Rechtsklick
    pyautogui.rightClick(700, 390)
    time.sleep(0.2)  # Reduced from 0.5 to 0.2
    # JSON‑Schritt 2, point_index 3: Anzeigen
    pyautogui.click(762, 448) # Anzeigen / Aktivieren
    time.sleep(2.0)  # Reduced from 5 to 2.0

    all_data = {}

    # --- Schleife über die Schritte 3 bis 10 ---
    for step_name, config in STEPS_CONFIG.items():
        if esc_stop_requested():
            break
        # Tab anklicken (falls vorhanden)
        if config["tab_click"]:
            tx, ty = config["tab_click"]
            pyautogui.click(tx, ty)
            time.sleep(0.5)  # Reduced from 2 to 0.5
        
        # Felder auslesen
        step_data = {}
        for fname, (fx, fy) in config["fields"].items():
            step_data[fname] = extract_field(fx, fy, fname)
        
        all_data[step_name] = step_data

    # --- Schließen (Cancel) ---
    pyautogui.click(1481, 924) 
    time.sleep(0.5)  # Reduced from 2 to 0.5
    
    return all_data

def append_customer_to_ndjson(file_path, customer_record):
    """
    Live‑Schreiben auf die Festplatte im JSON‑Lines‑Format (eine Zeile = ein Kunde).
    Diese Methode arbeitet ohne das komplette Einlesen der Datei in den RAM und eignet sich für sehr große Datenmengen.
    """
    with open(file_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(customer_record, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    # Pfad zur CSV‑Datei mit der Kundenliste
    csv_path = "customers.csv"

    if not os.path.exists(csv_path):
        print(f"ERROR: Datei {csv_path} wurde nicht gefunden. Bitte im Projektordner ablegen.")
        raise SystemExit(1)

    # Eindeutigen Ausgabeordner für diesen Lauf erzeugen
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_dir = os.path.join("journeys", f"analyzer_run_{timestamp}")
    os.makedirs(base_dir, exist_ok=True)

    final_json_path = os.path.join(base_dir, "final_data.jsonl")
    print("Das Programm startet in 5 Sekunden ...")
    print(f"Ausgabeverzeichnis: {base_dir}")
    print(f"Zieldatei (JSON Lines): {final_json_path}")
    print("Zum Anhalten bitte die ESC‑Taste drücken.")

    # Thread für Maussperre und Message‑Loop starten
    hooks_thread = threading.Thread(target=mouse_and_hotkey_loop, daemon=True)
    hooks_thread.start()

    # Physische Eingaben des Benutzers sperren (Maus + Tastatur)
    set_input_blocked(True)

    time.sleep(5)

    # Kunden zeilenweise aus der CSV‑Datei lesen (ohne alles in den RAM zu laden)
    with open(csv_path, newline="", encoding="utf-8-sig") as csvfile:
        reader = csv.DictReader(csvfile)

        if "customer_number" not in (reader.fieldnames or []):
            print("ERROR: Spalte 'customer_number' wurde in der Datei customers.csv nicht gefunden.")
            set_input_blocked(False)
            raise SystemExit(1)

        try:
            for idx, row in enumerate(reader, start=1):
                if esc_stop_requested():
                    print("ESC wurde bereits gedrückt. Verarbeitung der restlichen Kunden wird beendet.")
                    break

                cid = (row.get("customer_number") or "").strip()
                if not cid:
                    continue

                try:
                    data = process_customer(cid)

                    # Konstruktion des Kundendatensatzes für das Schreiben auf die Festplatte
                    customer_record = {
                        "customer_id": cid,
                        "steps": data,  # gleiche Struktur wie all_data
                    }

                    # Live‑Schreiben auf die Festplatte (ohne alle Kunden im RAM zu halten)
                    append_customer_to_ndjson(final_json_path, customer_record)
                    # nur eine Zeile pro Kunde im Terminal
                    print(f"--- customer {cid} done")

                    # Zwischenablage nach jedem Kunden leeren
                    pyperclip.copy("")

                except Exception as e:
                    print(f"--- customer {cid} error: {e}")
        finally:
            # Sicherheits‑Unblock, falls das Skript regulär oder per ESC endet
            set_input_blocked(False)
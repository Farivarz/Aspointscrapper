import pygetwindow as gw

def list_all_windows():
    print("--- List of Active Windows ---")
    windows = gw.getAllWindows()
    for count, win in enumerate(windows):
        if win.title:
            print(f"{count+1}. {win.title}")

if __name__ == "__main__":
    list_all_windows()
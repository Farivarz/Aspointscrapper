import tkinter as tk
from PIL import Image, ImageDraw, ImageFont, ImageGrab, ImageTk
import datetime
import os
import keyboard  # کتابخانه جدید برای گوش دادن به کیبورد
import time

class PointPicker:
    def __init__(self, image_path, start_offset):
        self.root = tk.Tk()
        self.root.title("محیط کالیبراسیون - پس از اتمام Enter بزنید")
        self.offset_x, self.offset_y = start_offset
        self.original_img = Image.open(image_path).convert("RGB")
        self.draw = ImageDraw.Draw(self.original_img)
        self.width, self.height = self.original_img.size
        
        self.draw_initial_grid()
        self.tk_img = ImageTk.PhotoImage(self.original_img)
        self.canvas = tk.Canvas(self.root, width=self.width, height=self.height)
        self.canvas.pack()
        self.canvas.create_image(0, 0, anchor="nw", image=self.tk_img)
        
        self.canvas.bind("<Button-1>", self.add_point)
        self.root.bind("<Return>", lambda e: self.save_and_exit())
        self.root.mainloop()

    def draw_initial_grid(self, step=50):
        try: font = ImageFont.truetype("arial.ttf", 12)
        except: font = ImageFont.load_default()
        for x in range(0, self.width, step):
            self.draw.line([(x, 0), (x, self.height)], fill=(60, 60, 60), width=1)
            self.draw_text_tag(f"{self.offset_x + x}", x, 2, font)
        for y in range(0, self.height, step):
            self.draw.line([(0, y), (self.width, y)], fill=(60, 60, 60), width=1)
            self.draw_text_tag(f"{self.offset_y + y}", 2, y, font)

    def draw_text_tag(self, text, x, y, font, bg="black", fg="white"):
        bbox = self.draw.textbbox((x, y), text, font=font)
        self.draw.rectangle(bbox, fill=bg)
        self.draw.text((x, y), text, fill=fg, font=font)

    def add_point(self, event):
        real_x, real_y = self.offset_x + event.x, self.offset_y + event.y
        r = 4
        self.draw.ellipse([(event.x-r, event.y-r), (event.x+r, event.y+r)], fill="red", outline="white")
        try: font = ImageFont.truetype("arial.ttf", 14)
        except: font = ImageFont.load_default()
        self.draw_text_tag(f"({real_x}, {real_y})", event.x + 8, event.y - 8, font, bg="yellow", fg="black")
        self.tk_img = ImageTk.PhotoImage(self.original_img)
        self.canvas.create_image(0, 0, anchor="nw", image=self.tk_img)
        print(f"نقطه ثبت شد: {real_x}, {real_y}")

    def save_and_exit(self):
        out = f"manual_calib_{datetime.datetime.now().strftime('%H%M%S')}.png"
        self.original_img.save(out)
        print(f"ذخیره شد: {out}")
        self.root.destroy()

def capture_with_hotkey():
    print("--- سیستم آماده است ---")
    print("۱. به نرم افزار pioERP بروید.")
    print("۲. هر منو یا راست‌کلیکی که لازم است باز کنید.")
    print("۳. وقتی آماده بودید، کلید [ F8 ] را فشار دهید.")
    
    # منتظر ماندن برای فشردن کلید F8
    keyboard.wait('f8')
    
    print("در حال گرفتن اسکرین‌شات از تمام صفحه...")
    # گرفتن اسکرین شات از کل صفحه (چون نمیخواهیم درگیری با درگ کردن موس منو را ببندد)
    screenshot = ImageGrab.grab()
    temp_file = "temp_full_screen.png"
    screenshot.save(temp_file)
    
    # اجرای محیط کالیبراسیون (با آفست 0,0 چون از کل صفحه گرفتیم)
    PointPicker(temp_file, (0, 0))
    if os.path.exists(temp_file): os.remove(temp_file)

if __name__ == "__main__":
    capture_with_hotkey()
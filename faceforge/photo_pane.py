"""A large photo beside the 3D view, to compare while working: half the middle area each.

The photo is the one the view already uses ("Photo in the corner", "Other photo"); nothing is changed."""
import tkinter as tk

from PIL import ImageTk


class PhotoPane:
    def __init__(self, view, photo, empty_text):
        """`view` is the 3D canvas, `photo` its ViewportPhoto."""
        self.view, self.photo, self.empty_text = view, photo, empty_text
        self.canvas = tk.Canvas(view.master, bg=view.cget('background'), highlightthickness=0, width=1)
        self.folder = self.drawn = self.picture = None
        self.canvas.bind('<Configure>', lambda _e: self.draw())
        view.bind('<Configure>', lambda _e: self.balance(), add='+')

    @property
    def shown(self):
        return bool(self.canvas.winfo_manager())

    def toggle(self, on):
        if on:
            self.canvas.configure(width=max(1, self.view.winfo_width() // 2))
            self.canvas.pack(side='left', fill='y', before=self.view)
            self.drawn = None
            self.draw()
        else:
            self.canvas.pack_forget()

    def balance(self):
        """Give photo and view the same width again after the window changed."""
        if not self.shown:
            return
        half = (self.canvas.winfo_width() + self.view.winfo_width()) // 2
        if half > 1 and abs(half - self.canvas.winfo_width()) > 4:
            self.canvas.configure(width=half)

    def show(self, folder):
        self.folder = folder
        if self.shown:
            self.draw()

    def draw(self):
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        if not self.folder or width < 20 or height < 20:
            return
        image = self.photo.load(self.folder)
        state = (self.photo.key, width, height)
        if state == self.drawn:                      # the view renders often; the photo rarely changes
            return
        self.drawn = state
        self.canvas.delete('all')
        if image is None:
            self.canvas.create_text(width // 2, height // 2, text=self.empty_text, fill='#aaaaaa', width=width - 20)
            return
        fitted = image.copy()
        fitted.thumbnail((width - 8, height - 8))
        self.picture = ImageTk.PhotoImage(fitted, master=self.canvas)
        self.canvas.create_image(width // 2, height // 2, image=self.picture)

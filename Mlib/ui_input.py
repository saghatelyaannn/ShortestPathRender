import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk


class RouteUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("A* Walking Route Finder")
        self.root.geometry("800x720")
        self.root.minsize(400, 560)

        self.result = None

        # Background canvas
        self.canvas = tk.Canvas(
            self.root,
            highlightthickness=0,
            bd=0
        )
        self.canvas.pack(fill="both", expand=True)

        # Load background image
        try:
            self.original_image = Image.open(
                "./Mlib/map_bg.jpg"
            ).convert("RGB")

            self.bg_photo = ImageTk.PhotoImage(
                self.original_image
            )

            self.bg_image_id = self.canvas.create_image(
                0, 0,
                image=self.bg_photo,
                anchor="nw"
            )

            self.canvas.bind("<Configure>", self.resize_background)

        except FileNotFoundError:
            self.original_image = None
            self.canvas.configure(bg="#172554")
            print("Warning: ./Mlib/map_bg.jpg not found.")

        # Title
        self.title_id = self.canvas.create_text(
            0.5, 0.10,
            text="WALKING ROUTE FINDER",
            font=("Arial", 21, "bold"),
            fill="white"
        )

        # City label
        self.city_label = self.canvas.create_text(
            0.20, 0.22,
            text="City",
            anchor="w",
            font=("Arial", 11, "bold"),
            fill="white"
        )

        # City entry
        self.city_entry = tk.Entry(
            self.root,
            font=("Arial", 12),
            relief="flat",
            bd=0,
            bg="white",
            fg="#172554",
            insertbackground="#172554"
        )
        self.city_entry.insert(0, "Maribor, Slovenia")

        self.city_window = self.canvas.create_window(
            0.5, 0.27,
            window=self.city_entry,
            width=400,
            height=34
        )

        # Starting address label
        self.start_label = self.canvas.create_text(
            0.20, 0.37,
            text="Starting address",
            anchor="w",
            font=("Arial", 11, "bold"),
            fill="white"
        )

        self.start_entry = tk.Entry(
            self.root,
            font=("Arial", 12),
            relief="flat",
            bd=0,
            bg="white",
            fg="#172554",
            insertbackground="#172554"
        )

        self.start_window = self.canvas.create_window(
            0.5, 0.42,
            window=self.start_entry,
            width=400,
            height=34
        )

        # A route can include one or more checkpoint addresses.
        self.checkpoint_label = self.canvas.create_text(
            0.20, 0.51,
            text="Checkpoint addresses (visit all)",
            anchor="w",
            font=("Arial", 11, "bold"),
            fill="white"
        )
        self.checkpoint_frame = tk.Frame(self.root, bg="#172554")
        self.checkpoint_entries = []
        self.add_checkpoint()
        self.checkpoint_window = self.canvas.create_window(
            0.5, 0.60, window=self.checkpoint_frame, width=400, height=42
        )
        self.add_button = tk.Button(
            self.root, text="+ Add checkpoint", command=self.add_checkpoint,
            font=("Arial", 10, "bold"), bg="white", fg="#172554",
            relief="flat", cursor="hand2"
        )
        self.add_button_window = self.canvas.create_window(
            0.5, 0.68, window=self.add_button, width=180, height=34
        )

        # Submit button
        self.submit_button = tk.Button(
            self.root,
            text="FIND WALKING ROUTE",
            command=self.submit,
            font=("Arial", 11, "bold"),
            bg="#2563EB",
            fg="#172554",
            activebackground="#1D4ED8",
            activeforeground="white",
            relief="flat",
            cursor="hand2"
        )

        self.button_window = self.canvas.create_window(
            0.5, 0.72,
            window=self.submit_button,
            width=260,
            height=44
        )

        self.root.protocol("WM_DELETE_WINDOW", self.close)

        # Position all widgets using relative coordinates
        self.root.after(100, lambda: self.update_layout())


    def resize_background(self, event):
        if self.original_image is None:
            return

        width = max(event.width, 1)
        height = max(event.height, 1)

        resized = self.original_image.resize(
            (width, height),
            Image.Resampling.LANCZOS
        )

        self.bg_photo = ImageTk.PhotoImage(resized)

        self.canvas.itemconfigure(
            self.bg_image_id,
            image=self.bg_photo
        )

        self.canvas.tag_lower(self.bg_image_id)

    def update_layout(self):
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        # Center the title
        self.canvas.coords(
            self.title_id,
            width * 0.5,
            height * 0.10
        )

        # Labels
        self.canvas.coords(
            self.city_label,
            width * 0.20,
            height * 0.22
        )

        self.canvas.coords(
            self.start_label,
            width * 0.20,
            height * 0.37
        )

        # Responsive entry widths: 60% of window, capped by margins
        entry_width = min(width * 0.60, width * 0.90)

        self.canvas.coords(
            self.city_window,
            width * 0.5,
            height * 0.27
        )
        self.canvas.itemconfigure(
            self.city_window,
            width=entry_width,
            height=max(28, height * 0.057)
        )

        self.canvas.coords(
            self.start_window,
            width * 0.5,
            height * 0.42
        )
        self.canvas.itemconfigure(
            self.start_window,
            width=entry_width,
            height=max(28, height * 0.057)
        )

        self.canvas.coords(self.checkpoint_label, width * 0.20, height * 0.51)
        row_height = max(34, min(42, height * 0.06))
        frame_height = max(row_height, len(self.checkpoint_entries) * row_height)
        self.canvas.coords(self.checkpoint_window, width * 0.5, height * 0.60)
        self.canvas.itemconfigure(
            self.checkpoint_window, width=entry_width, height=frame_height
        )
        for entry, remove_button in self.checkpoint_entries:
            entry.configure(width=max(20, int(entry_width / 10)))
            remove_button.configure(
                state="normal" if len(self.checkpoint_entries) > 1 else "disabled"
            )
        self.canvas.coords(
            self.add_button_window,
            width * 0.5,
            height * 0.60 + frame_height / 2 + 25
        )

        self.canvas.coords(
            self.button_window,
            width * 0.5,
            height * 0.88
        )
        self.canvas.itemconfigure(
            self.button_window,
            width=min(width * 0.40, width * 0.90),
            height=max(36, height * 0.073)
        )

        # Scale title font with window width
        title_size = max(12, min(21, int(width * 0.035)))
        self.canvas.itemconfigure(
            self.title_id,
            font=("Arial", title_size, "bold")
        )

    def submit(self):
        inner_city = self.city_entry.get().strip()
        inner_start = self.start_entry.get().strip()
        checkpoints = [entry.get().strip() for entry, _ in self.checkpoint_entries]
        checkpoints = [address for address in checkpoints if address]

        if not inner_city or not inner_start or not checkpoints:
            messagebox.showerror(
                "Missing information",
                "Enter the city, starting address, and at least one checkpoint.",
                parent=self.root
            )
            return

        self.result = (inner_city, inner_start, checkpoints)
        self.root.quit()

    def add_checkpoint(self):
        row = tk.Frame(self.checkpoint_frame, bg="#172554")
        entry = tk.Entry(
            row, font=("Arial", 12), relief="flat", bd=0,
            bg="white", fg="#172554", insertbackground="#172554"
        )
        entry.pack(side="left", fill="x", expand=True, ipady=7)
        remove_button = tk.Button(
            row, text="Remove", command=lambda: self.remove_checkpoint(row),
            font=("Arial", 9), bg="white", fg="#172554", relief="flat"
        )
        remove_button.pack(side="right", padx=(6, 0))
        row.pack(fill="x", pady=2)
        self.checkpoint_entries.append((entry, remove_button))
        if hasattr(self, "checkpoint_window"):
            self.root.after_idle(self.update_layout)

    def remove_checkpoint(self, row):
        self.checkpoint_entries = [
            item for item in self.checkpoint_entries if item[0].master is not row
        ]
        row.destroy()
        self.root.after_idle(self.update_layout)

    def close(self):
        self.result = None
        self.root.quit()

    def get_input(self):
        self.root.mainloop()
        self.root.destroy()
        return self.result


if __name__ == "__main__":
    ui = RouteUI()
    result = ui.get_input()

    if result:
        city, start, checkpoints = result
        print("City:", city)
        print("Start:", start)
        print("Checkpoints:", checkpoints)

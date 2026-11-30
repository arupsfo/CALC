import tkinter as tk
from decimal import Decimal, DecimalException
from operator import add, sub, mul, truediv
from tkinter import ttk
from typing import Callable, Optional


Operation = Callable[[Decimal, Decimal], Decimal]
OPERATIONS: dict[str, Operation] = {"+": add, "-": sub, "*": mul, "/": truediv}
ERROR = "Error"


class Calculator:
    def __init__(self, window: tk.Tk) -> None:
        self.window = window
        window.title("My First Calculator")
        window.minsize(360, 530)
        background = "#1C1F24"
        window.configure(background=background)
        self.display = tk.StringVar(master=window)
        self.clear()

        window.bind("<Key>", self.handle_key)
        window.bind("<Return>", lambda _event: self.press("="))
        window.bind("<KP_Enter>", lambda _event: self.press("="))
        window.bind("<BackSpace>", lambda _event: self.press("←"))
        window.bind("<Escape>", lambda _event: self.press("C"))

        style = ttk.Style(window)
        style.theme_use("clam")
        style.configure("Calculator.TFrame", background=background)
        style.configure(
            "Calculator.TEntry", foreground="#FFFFFF", fieldbackground="#121419",
            bordercolor="#3D444E", lightcolor="#121419", darkcolor="#121419",
            padding=(14, 12),
        )
        style.map("Calculator.TEntry", fieldbackground=[("readonly", "#121419")])

        button_colors = (
            ("Number", "#343A43", "#454D59", "#292E36"),
            ("Operator", "#245DA8", "#2C6AB8", "#1B4987"),
            ("Equals", "#20764E", "#24835A", "#195D3E"),
            ("Clear", "#A33541", "#B83F4C", "#852B35"),
        )
        for name, normal, hover, pressed in button_colors:
            button_style = f"{name}.TButton"
            style.configure(
                button_style, font=("Segoe UI", 16, "bold"), foreground="#FFFFFF",
                background=normal, bordercolor=normal, lightcolor=normal,
                darkcolor=normal, padding=(10, 12),
            )
            style.map(
                button_style,
                background=[("pressed", pressed), ("active", hover)],
                bordercolor=[("focus", "#B9C7D9"), ("!focus", normal)],
                lightcolor=[("pressed", pressed), ("active", hover)],
                darkcolor=[("pressed", pressed), ("active", hover)],
            )

        frame = ttk.Frame(window, padding=16, style="Calculator.TFrame")
        frame.pack(fill="both", expand=True)
        display = ttk.Entry(
            frame, textvariable=self.display, justify="right",
            font=("Segoe UI", 32), state="readonly", width=1,
            style="Calculator.TEntry",
        )
        display.grid(row=0, column=0, columnspan=4, sticky="ew", padx=5, pady=(5, 12))

        buttons = (
            ("C", "←", "±", "%"),
            ("7", "8", "9", "/"),
            ("4", "5", "6", "*"),
            ("1", "2", "3", "-"),
            ("0", ".", "", "+"),
        )
        for row, labels in enumerate(buttons, start=1):
            for column, label in enumerate(labels):
                if not label:
                    continue
                button_style = "Number.TButton"
                if label in OPERATIONS:
                    button_style = "Operator.TButton"
                elif label == "C":
                    button_style = "Clear.TButton"
                ttk.Button(
                    frame, text=label, style=button_style,
                    command=lambda key=label: self.press(key),
                ).grid(row=row, column=column, sticky="nsew", padx=5, pady=5)

        ttk.Button(
            frame, text="=", style="Equals.TButton",
            command=lambda: self.press("="),
        ).grid(row=6, column=0, columnspan=4, sticky="nsew", padx=5, pady=5)

        for column in range(4):
            frame.columnconfigure(column, weight=1, uniform="buttons")
        for row in range(1, 7):
            frame.rowconfigure(row, weight=1, minsize=64, uniform="buttons")

    def clear(self) -> None:
        self.display.set("0")
        self.first_number: Optional[Decimal] = None
        self.pending_operator: Optional[str] = None
        self.last_operator: Optional[str] = None
        self.last_operand: Optional[Decimal] = None
        self.start_new_number = True

    def handle_key(self, event: tk.Event) -> None:
        key = event.char
        if key in "0123456789.+-*/%":
            self.press(key)
        elif key.lower() == "c":
            self.press("C")
        elif key.lower() == "n":
            self.press("±")

    def press(self, key: str) -> None:
        if key == "C":
            self.clear()
        elif key == "←":
            self.backspace()
        elif key == "±":
            self.toggle_sign()
        elif key == "%":
            self.percent()
        elif key in OPERATIONS or key == "=":
            self.finish_calculation(key)
        elif key.isdigit() or key == ".":
            self.enter_digit(key)

    def enter_digit(self, key: str) -> None:
        if self.display.get() == ERROR:
            self.clear()
        current = "0" if self.start_new_number else self.display.get()
        self.start_new_number = False
        self.last_operator = None
        self.last_operand = None
        if key == ".":
            if "." not in current:
                self.display.set(current + ".")
        elif current == "0":
            self.display.set(key)
        else:
            self.display.set(current + key)

    def backspace(self) -> None:
        if self.display.get() == ERROR or self.start_new_number:
            return
        current = self.display.get()[:-1]
        self.display.set(current if current and current != "-" else "0")

    def toggle_sign(self) -> None:
        if self.display.get() == ERROR:
            return
        current = self.display.get()
        if current != "0":
            self.display.set(current[1:] if current.startswith("-") else "-" + current)

    def percent(self) -> None:
        if self.display.get() == ERROR:
            return
        try:
            self.display.set(self.format_number(Decimal(self.display.get()) / 100))
        except DecimalException:
            self.show_error()

    def finish_calculation(self, key: str) -> None:
        if self.display.get() == ERROR:
            return
        try:
            number = Decimal(self.display.get())
        except DecimalException:
            self.show_error()
            return

        if key == "=" and self.start_new_number and self.last_operator:
            if self.last_operator is None or self.last_operand is None:
                return
            try:
                number = OPERATIONS[self.last_operator](number, self.last_operand)
            except DecimalException:
                self.show_error()
                return
            self.display.set(self.format_number(number))
        elif self.pending_operator and not self.start_new_number:
            operand = number
            if self.first_number is None:
                self.show_error()
                return
            try:
                number = OPERATIONS[self.pending_operator](self.first_number, operand)
            except (DecimalException, TypeError):
                self.show_error()
                return
            self.display.set(self.format_number(number))

        if key == "=":
            if self.pending_operator and not self.start_new_number:
                self.last_operator = self.pending_operator
                self.last_operand = operand
            self.first_number = None
            self.pending_operator = None
        else:
            self.first_number = number
            self.pending_operator = key
            self.last_operator = None
            self.last_operand = None
        self.start_new_number = True

    @staticmethod
    def format_number(number: Decimal) -> str:
        if number == 0:
            return "0"
        result = format(number, "f") if -12 <= number.adjusted() < 0 else str(number)
        if "." in result and "E" not in result:
            result = result.rstrip("0").rstrip(".")
        return result

    def show_error(self) -> None:
        self.clear()
        self.display.set(ERROR)


if __name__ == "__main__":
    window = tk.Tk()
    Calculator(window)
    window.mainloop()

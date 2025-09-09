import tkinter as tk
from tkinter import ttk, messagebox
import ast
import operator

# Avaliação segura: permite apenas números e operações básicas
OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
    ast.Pow: operator.pow,  # se não quiser potência, remova esta linha e o caso correspondente
}

def safe_eval(expr: str) -> float:
    """
    Avalia uma expressão aritmética com segurança (sem eval).
    Suporta: +, -, *, /, **, parênteses e números decimais.
    """
    # troca vírgula por ponto (pt-BR -> padrão Python)
    expr = expr.replace(",", ".")
    node = ast.parse(expr, mode="eval")

    def _eval(n):
        if isinstance(n, ast.Expression):
            return _eval(n.body)
        if isinstance(n, ast.Num):  # Python <=3.7
            return n.n
        if isinstance(n, ast.Constant):  # Python 3.8+
            if isinstance(n.value, (int, float)):
                return n.value
            raise ValueError("Constante inválida")
        if isinstance(n, ast.UnaryOp) and type(n.op) in OPS:
            return OPS[type(n.op)](_eval(n.operand))
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            left = _eval(n.left)
            right = _eval(n.right)
            if isinstance(n.op, ast.Div) and right == 0:
                raise ZeroDivisionError("Divisão por zero")
            return OPS[type(n.op)](left, right)
        if isinstance(n, ast.Call):
            raise ValueError("Chamadas de função não são permitidas")
        if isinstance(n, ast.Name):
            raise ValueError("Variáveis não são permitidas")
        if isinstance(n, ast.Pow):
            raise ValueError("Operador inválido")
        if isinstance(n, ast.Subscript) or isinstance(n, ast.Attribute):
            raise ValueError("Expressão inválida")
        if isinstance(n, ast.Tuple) or isinstance(n, ast.List) or isinstance(n, ast.Dict):
            raise ValueError("Coleções não são permitidas")
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Pow):
            raise ValueError("Potência não permitida")
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mod):
            raise ValueError("Módulo (%) não permitido")
        # Permitir potência se OPS tiver ast.Pow (descomente a checagem acima se quiser bloquear)
        return None

    result = _eval(node)
    if not isinstance(result, (int, float)):
        raise ValueError("Expressão inválida")
    return result

class CalculatorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Calculadora (Tkinter)")
        self.resizable(False, False)

        # Estilo moderno
        try:
            self.call("tk", "scaling", 1.2)  # melhora DPI em algumas telas
        except tk.TclError:
            pass
        style = ttk.Style(self)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        elif "clam" in style.theme_names():
            style.theme_use("clam")

        # Frame principal
        container = ttk.Frame(self, padding=10)
        container.grid(row=0, column=0, sticky="nsew")

        # Visor (Entry de leitura/escrita)
        self.var = tk.StringVar(value="")
        self.entry = ttk.Entry(container, textvariable=self.var, font=("Consolas", 20), justify="right", width=18)
        self.entry.grid(row=0, column=0, columnspan=4, pady=(0, 10), sticky="ew")
        self.entry.focus_set()

        # Mapeamento de botões (linha por linha)
        # Observação: usamos símbolos × e ÷, mas internamente convertemos para * e /
        buttons = [
            [("CE", "ce"), ("C", "c"), ("⌫", "back"), ("÷", "/")],
            [("7", "7"), ("8", "8"), ("9", "9"), ("×", "*")],
            [("4", "4"), ("5", "5"), ("6", "6"), ("−", "-")],
            [("1", "1"), ("2", "2"), ("3", "3"), ("+", "+")],
            [(",", ","), ("0", "0"), (".", "."), ("=", "equals")],
        ]

        for r, row in enumerate(buttons, start=1):
            for c, (label, cmd) in enumerate(row):
                btn = ttk.Button(container, text=label, command=lambda v=cmd: self.on_press(v))
                btn.grid(row=r, column=c, padx=4, pady=4, ipadx=4, ipady=8, sticky="nsew")

        # Expand colunas/linhas
        for i in range(4):
            container.columnconfigure(i, weight=1)
        for i in range(1, 6):
            container.rowconfigure(i, weight=1)

        # Bind de teclado
        self.bind("<Key>", self.on_key)
        self.bind("<Return>", lambda e: self.on_press("equals"))
        self.bind("<KP_Enter>", lambda e: self.on_press("equals"))
        self.bind("<BackSpace>", lambda e: self.on_press("back"))
        self.bind("<Escape>", lambda e: self.on_press("ce"))

    def on_key(self, event: tk.Event):
        ch = event.char
        if not ch:
            return
        # Normaliza vírgula para ponto
        if ch == ",":
            ch = "."
        if ch in "0123456789.+-*/()":
            self.insert(ch)
        elif ch == "=":
            self.on_press("equals")

    def on_press(self, cmd: str):
        if cmd == "equals":
            self.calculate()
            return
        if cmd == "c":
            # Limpa tudo
            self.var.set("")
            return
        if cmd == "ce":
            # Limpa o visor (entrada atual)
            self.var.set("")
            return
        if cmd == "back":
            # Backspace
            cur = self.var.get()
            self.var.set(cur[:-1])
            return
        # Inserções normais
        if cmd == ",":
            self.insert(".")  # vírgula vira ponto
        else:
            self.insert(cmd)

    def insert(self, s: str):
        cur = self.var.get()
        self.var.set(cur + s)

    def calculate(self):
        expr = self.var.get().strip()
        if not expr:
            return
        # Converte símbolos de exibição para operadores Python
        expr = expr.replace("×", "*").replace("÷", "/").replace("−", "-")
        try:
            result = safe_eval(expr)
            # Exibe com remoção de .0 desnecessário (ex: 2.0 -> 2)
            if isinstance(result, float) and result.is_integer():
                result = int(result)
            self.var.set(str(result))
        except ZeroDivisionError:
            messagebox.showerror("Erro", "Divisão por zero não é permitida.")
        except Exception as e:
            messagebox.showerror("Erro", f"Expressão inválida.\n\nDetalhes: {e}")

if __name__ == "__main__":
    app = CalculatorApp()
    app.mainloop()

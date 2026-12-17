import time

STATES = ["WAIT", "PIN", "MENU", "CASH", "ERR"]
LABELS = {
    "WAIT": "Ожидание карты",
    "PIN": "Ввод ПИН",
    "MENU": "Выбор операции",
    "CASH": "Выдача наличных",
    "ERR": "Ошибка",
}

INPUTS = ["card", "pin_ok", "pin_bad", "cash", "take", "fault", "cancel", "reset"]

_TRANS = {
    ("WAIT", "card"): "PIN",
    ("PIN", "pin_ok"): "MENU",
    ("PIN", "pin_bad"): "ERR",
    ("PIN", "cancel"): "WAIT",
    ("MENU", "cash"): "CASH",
    ("MENU", "cancel"): "WAIT",
    ("CASH", "take"): "WAIT",
    ("CASH", "fault"): "ERR",
    ("ERR", "reset"): "WAIT",
}
DELTA = {(s, a): _TRANS.get((s, a), s) for s in STATES for a in INPUTS}

NOOP = "нет действия"

MOORE_OUT = {
    "WAIT": "показать приглашение вставить карту",
    "PIN": "запросить ПИН",
    "MENU": "показать меню операций",
    "CASH": "выдать наличные",
    "ERR": "показать ошибку, вернуть карту",
}

_MEALY_OUT = {
    ("WAIT", "card"): "запросить ПИН",
    ("PIN", "pin_ok"): "показать меню операций",
    ("PIN", "pin_bad"): "показать ошибку ПИН",
    ("PIN", "cancel"): "вернуть карту",
    ("MENU", "cash"): "выдать наличные",
    ("MENU", "cancel"): "вернуть карту",
    ("CASH", "take"): "завершить обслуживание",
    ("CASH", "fault"): "показать сбой, вернуть карту",
    ("ERR", "reset"): "показать приглашение вставить карту",
}
MEALY = {(s, a): (DELTA[(s, a)], _MEALY_OUT.get((s, a), NOOP))
         for s in STATES for a in INPUTS}


class MooreMachine:
    def __init__(self):
        self.state = "WAIT"

    def step(self, event):
        self.state = DELTA[(self.state, event)]

    def get_output(self):
        return MOORE_OUT[self.state]


class MealyMachine:
    def __init__(self):
        self.state = "WAIT"

    def process(self, event):
        self.state, out = MEALY[(self.state, event)]
        return out


SCENARIO = ["card", "pin_bad", "reset",
            "card", "pin_ok", "cash", "take",
            "card", "pin_ok", "cancel",
            "card", "pin_ok", "cash", "fault", "reset",
            "cash", "take"]
N = 10_000


def run_moore(n):
    m = MooreMachine()
    for _ in range(n):
        for e in SCENARIO:
            m.step(e)
            m.get_output()


def run_mealy(n):
    m = MealyMachine()
    for _ in range(n):
        for e in SCENARIO:
            m.process(e)


def best_time(func, n, repeats=7):
    best = float("inf")
    for _ in range(repeats):
        t0 = time.perf_counter()
        func(n)
        best = min(best, time.perf_counter() - t0)
    return best


def benchmark():
    t_moore = best_time(run_moore, N)
    t_mealy = best_time(run_mealy, N)
    print(f"Мур : {t_moore:.4f} с")
    print(f"Мили: {t_mealy:.4f} с")


IN_CODE = dict(zip(INPUTS, "cpbmtfxr"))
OUT_LIST = [NOOP] + sorted({v for v in _MEALY_OUT.values()})
OUT_CODE = {o: str(i) for i, o in enumerate(OUT_LIST)}
BLANK = "_"


class TuringMachine:
    def __init__(self, tape, start="WAIT"):
        self.tape = list(tape) + [BLANK]
        self.head = 0
        self.state = start
        self.rules = {}
        for (s, a), (t, out) in MEALY.items():
            self.rules[(s, IN_CODE[a])] = (t, OUT_CODE[out], +1)
        for s in STATES:
            self.rules[(s, BLANK)] = ("HALT", BLANK, 0)

    def step(self):
        symbol = self.tape[self.head]
        new_state, write, move = self.rules[(self.state, symbol)]
        self.tape[self.head] = write
        self.state = new_state
        self.head += move

    def run(self, trace=False):
        while self.state != "HALT":
            if trace:
                self.show()
            self.step()
        if trace:
            self.show()
        return "".join(self.tape).rstrip(BLANK)

    def show(self):
        line = "".join(self.tape)
        pointer = " " * self.head + "^"
        print(f"{self.state:<5} {line}\n      {pointer}")


if __name__ == "__main__":
    benchmark()

    print("\nМашина Тьюринга:")
    word = "".join(IN_CODE[e] for e in ["card", "pin_ok", "cash", "take"])
    print("Вход на ленте:", word)
    tm = TuringMachine(word)
    result = tm.run(trace=True)
    print("Результат на ленте (коды действий):", result)
    for code in result:
        print(f"  {code} = {OUT_LIST[int(code)]}")

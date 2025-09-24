#!/usr/bin/env python3
"""
Dial - A Reversible Dial Language

Machine:
  - Tape of decimal dials (digits 0–9), auto-extended with zeros.
  - Pointer starts at 0.
  - All arithmetic per dial is mod 10.

Primitives:
  +  increment current dial (mod 10)          inverse: -
  -  decrement current dial (mod 10)          inverse: +
  &  swap current and next dial               inverse: &
  >  move pointer right (extend tape)         inverse: <
  <  move pointer left (error if < 0)         inverse: >

Control Flow:
  [  if current dial == 0 jump forward to matching ]
  ]  if current dial != 0 jump back    to matching [

Reversal:
  Stores the executed primitive sequence; applies inverse primitives in reverse order.

REPL Commands:
  run <program>
  (program inline)
  rev
  show
  set <digits>
  reset
  trace on|off
  help
  quit / exit
"""

from dataclasses import dataclass, field
from typing import List, Dict

MAX_STEPS_DEFAULT = 1_000_000


class DialError(Exception):
    pass


@dataclass
class DialMachine:
    tape: List[int] = field(default_factory=lambda: [0])
    ptr: int = 0
    history: List[str] = field(default_factory=list)
    last_program: str | None = None
    trace: bool = False
    max_steps: int = MAX_STEPS_DEFAULT

    def _extend_to(self, index: int):
        if index >= len(self.tape):
            self.tape.extend([0] * (index - len(self.tape) + 1))

    def _exec_primitive(self, token: str):
        """Execute a token and append it to history."""
        if token == "+":
            old = self.tape[self.ptr]
            self.tape[self.ptr] = (self.tape[self.ptr] + 1) % 10
            if self.trace:
                print(f"[trace] + : {old} -> {self.tape[self.ptr]} at {self.ptr}")
        elif token == "-":
            old = self.tape[self.ptr]
            self.tape[self.ptr] = (self.tape[self.ptr] - 1) % 10
            if self.trace:
                print(f"[trace] - : {old} -> {self.tape[self.ptr]} at {self.ptr}")
        elif token == "&":
            self._extend_to(self.ptr + 1)
            if self.trace:
                print(
                    f"[trace] & : swap tape[{self.ptr}]={self.tape[self.ptr]} with tape[{self.ptr+1}]={self.tape[self.ptr+1]}"
                )
            self.tape[self.ptr], self.tape[self.ptr + 1] = (
                self.tape[self.ptr + 1],
                self.tape[self.ptr],
            )
        elif token == ">":
            self.ptr += 1
            self._extend_to(self.ptr)
            if self.trace:
                print(f"[trace] > : ptr -> {self.ptr}")
        elif token == "<":
            if self.ptr == 0:
                raise DialError("Pointer would become negative.")
            self.ptr -= 1
            if self.trace:
                print(f"[trace] < : ptr -> {self.ptr}")
        else:
            raise DialError(f"Unknown primitive token '{token}'")

        self.history.append(token)

    def _inverse(self, token: str):
        """Apply inverse of a primitive."""
        if token == "+":
            self.tape[self.ptr] = (self.tape[self.ptr] - 1) % 10
            if self.trace:
                print(f"[rev] inverse(+) -> {self.tape[self.ptr]} at {self.ptr}")
        elif token == "-":
            self.tape[self.ptr] = (self.tape[self.ptr] + 1) % 10
            if self.trace:
                print(f"[rev] inverse(-) -> {self.tape[self.ptr]} at {self.ptr}")
        elif token == "&":
            self._extend_to(self.ptr + 1)
            if self.trace:
                print(f"[rev] inverse(&) swap tape[{self.ptr}] with tape[{self.ptr+1}]")
            self.tape[self.ptr], self.tape[self.ptr + 1] = (
                self.tape[self.ptr + 1],
                self.tape[self.ptr],
            )
        elif token == ">":
            if self.ptr == 0:
                raise DialError("Reverse: pointer underflow on '>' inverse.")
            self.ptr -= 1
            if self.trace:
                print(f"[rev] inverse(>) (<) ptr -> {self.ptr}")
        elif token == "<":
            self.ptr += 1
            self._extend_to(self.ptr)
            if self.trace:
                print(f"[rev] inverse(<) (>) ptr -> {self.ptr}")
        else:
            raise DialError(f"Unknown primitive in reverse: '{token}'")

    def _clean_program(self, program: str) -> str:
        """Remove comments (# ...) and whitespace."""
        cleaned_lines = []
        for line in program.splitlines():
            line = line.split("#", 1)[0]
            cleaned_lines.append("".join(ch for ch in line if not ch.isspace()))
        return "".join(cleaned_lines)

    def _match_brackets(self, code: str) -> Dict[int, int]:
        stack: List[int] = []
        mapping: Dict[int, int] = {}
        for i, ch in enumerate(code):
            if ch == "[":
                stack.append(i)
            elif ch == "]":
                if not stack:
                    raise DialError(f"Unmatched ']' at position {i}")
                j = stack.pop()
                mapping[i] = j
                mapping[j] = i
        if stack:
            raise DialError(f"Unmatched '[' at position {stack[-1]}")
        return mapping

    def run(self, program: str):
        """Execute a program."""
        code = self._clean_program(program)
        self.last_program = code
        self.history = []

        bracket_map = self._match_brackets(code)
        i = 0
        steps = 0

        while i < len(code):
            if steps >= self.max_steps:
                raise DialError(
                    f"Aborted: exceeded max steps ({self.max_steps}). Possible infinite loop."
                )
            steps += 1

            ch = code[i]
            if ch in "+-<&>":
                self._exec_primitive(ch)
                i += 1
            elif ch == "[":
                if self.tape[self.ptr] == 0:
                    i = bracket_map[i] + 1
                else:
                    i += 1
            elif ch == "]":
                if self.tape[self.ptr] != 0:
                    # Jump to instruction after matching '['
                    i = bracket_map[i] + 1
                else:
                    i += 1
            else:
                raise DialError(f"Invalid character '{ch}' at position {i}")

        return self.state()

    def reverse(self):
        """Reverse the last run."""
        if not self.history:
            print("Nothing to reverse.")
            return self.state()
        if self.trace:
            print("[rev] Starting reverse...")
        for token in reversed(self.history):
            self._inverse(token)

        self.history.clear()
        return self.state()

    def state(self):
        """Return a trimmed snapshot."""
        last_nonzero = 0
        for idx, val in enumerate(self.tape):
            if val != 0:
                last_nonzero = idx
        last_nonzero = max(last_nonzero, self.ptr)
        view = self.tape[: last_nonzero + 1]
        return {"tape": view, "pointer": self.ptr}

    def pretty(self) -> str:
        st = self.state()
        tape = st["tape"]
        ptr = st["pointer"]
        parts = []
        for i, v in enumerate(tape):
            if i == ptr:
                parts.append(f"[{v}]")
            else:
                parts.append(str(v))
        return " ".join(parts)


HELP_TEXT = """Dial REPL Commands:
  run <program>   Execute a program
  (program)       Same as 'run <program>'
  rev             Reverse the last run
  show            Show current tape + pointer
  set <digits>    Replace tape with the given decimal digits (e.g. set 2031)
  reset           Reset machine to [0]
  trace on|off    Enable or disable tracing
  help            Show this help
  quit / exit     Leave the REPL
"""


def repl():
    machine = DialMachine()
    print("Welcome to Dial")
    print("Type 'help' for commands.")
    while True:
        try:
            line = input("dial> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue

        if line in ("quit", "exit"):
            break
        if line == "help":
            print(HELP_TEXT)
            continue
        if line == "show":
            print("Tape:", machine.pretty(), "(pointer shown in brackets)")
            continue
        if line.startswith("set "):
            digits = line[4:].strip()
            if not digits.isdigit():
                print("Error: set expects only digits 0-9 (no spaces).")
                continue
            machine.tape = [int(d) for d in digits]
            machine.ptr = 0
            machine.history.clear()
            print("OK")
            continue
        if line == "reset":
            machine.tape = [0]
            machine.ptr = 0
            machine.history.clear()
            print("OK")
            continue
        if line.startswith("trace "):
            arg = line.split(None, 1)[1].lower()
            if arg in ("on", "true", "1", "yes"):
                machine.trace = True
                print("Trace enabled.")
            elif arg in ("off", "false", "0", "no"):
                machine.trace = False
                print("Trace disabled.")
            else:
                print("Usage: trace on|off")
            continue
        if line == "rev":
            try:
                st = machine.reverse()
                print(f"Final (after reverse): {st['tape']}")
            except DialError as e:
                print(f"Reverse Error: {e}")
            continue

        if line.startswith("run "):
            program = line[4:].strip()
        else:
            program = line
        try:
            st = machine.run(program)
            print(f"Final: {st['tape']}")
        except DialError as e:
            print(f"Error: {e}")


def main():
    repl()


if __name__ == "__main__":
    main()

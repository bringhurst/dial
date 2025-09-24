# Dial

It's like if Brainfuck and a clock had a modular arithmetic baby.

Mostly just a little teaching tool to show how a reversible language works.

## Mental Model

- Tape: A list of decimal digits. Starts as `[0]`. Grows to the right with zeros.
- Pointer: Starts at index 0.
- Digits wrap mod 10: 9 + 1 → 0, 0 - 1 → 9.
- Five ops mutate state: `+ - & > <`
- `[` and `]` for loops.
- Comments are '#' until EOL.

## Instructions

| Instr | What                                                      | Inverse |
|-------|-----------------------------------------------------------|---------|
| `+`   | current dial = (dial + 1) mod 10                          | `-`     |
| `-`   | current dial = (dial - 1) mod 10                          | `+`     |
| `&`   | swap current dial with the next (creates next if missing) | `&`     |
| `>`   | move pointer right (creates new 0 if moving past end)     | `<`     |
| `<`   | move pointer left (error if already at 0)                 | `>`     |
| `[`   | if current dial == 0 jump forward to its matching `]`     | (flow)  |
| `]`   | if current dial != 0 jump back to its matching `[`        | (flow)  |

Run `help` for REPL command list.

## Quick Start

Enter the REPL:

```
python dial.py
```

Type:

```
+
```

Result: `[1]`.
You just incremented the first (and only) dial. Now reverse it:

```
rev
```

Back to `[0]`.

## Moving Around

Grow the tape by moving right:

```
run +>+>+
```

Step-by-step:

1. `+` → `[1]`
2. `>` → pointer moves to index 1, tape auto-expands: `[1,0]`
3. `+` → `[1,1]`
4. `>` → pointer=2, tape `[1,1,0]`
5. `+` → `[1,1,1]`

Reverse it:

```
rev
```

Returns to `[0]`.

## Swapping

```
set 34
run &
```

Swaps the first two digits → `[4,3]`. Reverse with `rev` → `[3,4]`.

## Loops

`[ ... ]` repeats as long as the current dial is non-zero at the matching `]`.

Copy a value from cell 0 to cell 1:

`[->+<]`

- `-` decrement source
- `>` move to target
- `+` increment target
- `<` go back
- Repeat until source hits 0 (and the loop ends)

Try it:

```
set 27
run [->+<]
# Final: [0, 9]
rev
# Final (after reverse): [2, 7]
```

## Another loop

Copy into two locations:

`[->+>+<<]`

Inside each loop iteration:
1. `-` take 1 from source
2. `>` go to first target
3. `+` deposit 1
4. `>` go to second target
5. `+` deposit 1
6. `<<` return to source

Try:

```
set 5
run [->+>+<<]
# Final: [0, 5, 5]
```

## Tracing

```
trace on
set 3
run [->+<]
rev
trace off
```

## Drain Chain

```
set 8
run [->+<] > [->+<]
# cell0 -> cell1 ; then (pointer at 1) drain cell1 -> cell2
Final: [0,0,8]
```

### Pulse Pattern

```
run +>+<-&
# Final: [1]
run +>+<-&
# Final: [1, 1]
run +>+<-&
# Final: [2, 1]
run +>+<-&
# Final: [2, 2]
run +>+<-&
# Final: [3, 2]
run +>+<-&
# Final: [3, 3]
```

### Nested Loop Trace

```
trace on
set 21
run [ - > [ - < + > ] < ]
trace off
```

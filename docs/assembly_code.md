# How to program
Describes how to write code
The code is assembly style language with some sugar coating.
The CPU is stack processor. 8bits opcodes. Most opcodes pop the stack, if they need operands.
Popping from empty stack,produces 0x3333 dummy value.
Usually code have .code suffix. The compil;ation is done in two stages. First translates it to actual assembly. (same location with .asm suffix) and then generated "out.lst" listing. This listing is used to fill the program ram.

## Lines
to add comment put "#" anywhere in the line, All chars after it are ingored.
### Variables declaration
all vairables are assumed global.
there are most 32 variables of any width, and total width is set by parameter (less than max).
- **var baudrate 16**  # defines variable baudrate width 16 bits.
- **var TxBit 8**  # defines variable of 8 bits.
- **var state 4**  # defines variable of width 4 bits.
- **var select 2**  # defines variable  of width 2 bits.
- **var flag 1**  # defines variable of width 1 bit.

### Thread declaration
    Threads are short pieces of code that run triggered by external events (or self triggered). They should be short. The CPU runs a thread until "yield" opcode. Shortness ensures no urgent thread is held back too much. Thread numbers double as priority.

- **thread 5**  # start defintion of thread 5. there is no "end" line. Just another thread definition will cut this one.
- **Lbl :**   #  label definition: token followed by ":" character. (Thread start also registered as label).

### more lines
-  **nop 1**  # Nop operation with small number, appears in waves as nop[2:0] bus. Just for reference of simulation.
-  **TxBit = (TxByte & 1)**  # this macro op, pushes TxByte variable, pushes literal 1, Ands them and pushes back the result, which is stored back into TxBit. The stack remains unchanged.
-  **= (TxByte & 1)**   # same, just stack remains with the result.
-  **if (Cond) goto Label**   # computes the Cond, leaves it on stack and jumpNotZero to Label. Cond can be ((A+B)>C) complex.
- **if (TxBit==0) {  several lines ... }**  # Macro sugar : computes condition and if true works till "}" next encountered.
- **if (Cond {  ... } else { ... }**  # Macro sugar : computes condition and selects which lines to execute. "} else {" should be on it's own line.
- **for (ii=0;ii<10;ii=ii+1) {**   # macro to facilitate for loop. loop closes on next found "}".


### lines by example

**thread 0**                    # start thread 0
    **apbrd param0**   # apb read of param0 register  and push on stack.
    **apbrd param0 baudrate**   # apb read of param0 register and store in "baudrate" var.
    **apbwr fifo1**             # store TOS (top of stack) to fifo1 register.
    **apbwr fifo1 varname**     # push variable, and then store TOS (top of stack) to fifo1 register.
    **force1 6**                # force now pin 6 to 1
    **force0 5**                # force now pin 5 to 0
    **io_catch 7**              # arm IO to catch changes in pin 7. it works only once. To catch again, execute thiss opcode again.
    **yield_nopc**              # yield without changing next PC of thread 0
    **yield Label**             # yield and update thread's PC to Label, so next invocation will start from there.
    **yeild PC**                # yield and update thread's PC to current PC (+1).
    **force0 6 baudrate**       # force pin 6 to 0 , but after "baudrate" clocks.
    **arm_self 0x100**          #  wake this thread after 256 clocks
    **arm_self baudrate**       #  wake this thread after "baudrate" clocks
    **arm_self baudrate>>1**    #  expressions will generally work too.
    **arm_task Task 0x100**     #  wake that thread after 256 clocks
    **read_pins 7**             # current value of pin 7 ti stack.
    **<< 7**                    # shift TOS left 7 bits
    **= RxByte**                # push value of RxByte to stack
    **|**                       # do bit OR between them.
    **RxByte =**                # pop TOS and write to RxByte.
    **cntrx = 8**               # push literal and pop and store to variable.
    **cntrx = cntrx - 1**       # compute Rside and store in Lside variable.
          operators can be - + << >> & && | || ^
    **reverse**                 # reverse bits of TOS.
    **>> 8**                    #  reverse works on 16 bits, this will bring the byte to lower part.
    **select**                  # pop 3 TOS, first one is condition, based on it's value either second or third is pushed backl.
    **select (Expr) (Yes) (No)** # Sugar: will push these three and then runs select.
    **goto Label**              # jump
    **mask Literal**            # bit and with (1<<Literal)
    **jump_stack**              # jump to PC by TOS.
    **exchange**                # swap TOS with second.


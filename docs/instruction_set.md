
# FPLP cpu instruction set datasheet
- Instructions are 8 bit wide.
- Stack is 16bits wide. 

| Opcode | first byte | second byte | third byte | explanations |
|---|---|---|---|--|
| NOP | nop imm[2:0] | none | none| does nothing, just marks itself in the simulation |
| YIELD | yield | back pc | none | yield and save back pc in next byte. Each thread has saved PC location. |
| YIELD_NOPC | yield_nopc | none | none | yield and dont save anything. |
| LOAD | load addr[8] | addr[7:0] | none | load variable from memory to stack. The address includes the size of the variable. |
| STORE | store addr[8] | addr[7:0] | none | pop value from stack and save it in memory. The address includes the size of the variable. |
| STORI | stori lit[3:0],addr[8] | addr[7:0] | none | store literal to memory. The address includes the size of the variable. |
| PC | pc | none | none | push current PC to stack. |
| LOADI8 | loadi8 | value[7:0] | none | read value in next byte and push it on stack |
| LOADI16 | loadi16 | value[7:0] | value[15:8] | read value in next two bytes and push 16bits to stack |
| LOADI   | LOADI lit[3:0] | none | none | push small literal onto stack |
| ADDI   | addi lit[3:0] | none | none | signed add to top of stack |
| ADD   | add | none | none | pop two top of stacks, add them and push result back. |
| SUB   | sub | none | none | pop two top of stacks, subtract them and push result back. |
| AND   | and | none | none | pop two top of stacks, bitwise "AND"  them and push result back. |
| OR   | or | none | none | pop two top of stacks, bitwise "OR"  them and push result back. |
| XOR   | xor | none | none | pop two top of stacks, bitwise "XOR"  them and push result back. |
| LAND   | land | none | none | pop two top of stacks, logical "AND"  them and push result back. result is one bit.|
| LOR   | lor | none | none | pop two top of stacks, logical "OR"  them and push result back. result is one bit.|
| SELECT | select | none | none | pop 3 stacks.  first popped will select: if not zero - the second one, else third one. and push result back |
| NEG | neg | none | none | negate all bits of top of stack and push back |
| NOT | not | none | none | pop top, if zero push back 1, otherwise push 0  |
| SHIFTL | shiftl indx[3:0] | none | none | shiftleft TOS by indx value |
| SHIFTR | shiftr indx[3:0] | none | none | shiftright TOS by indx value |
| MASMASK | mask indx[3:0] | none | none | set to zero all bits more significant than indx LSBs |
| GLOBAL_TIME | global_time | none | none | push to stack 16bit register value |
| THREAD_TIMING | thread_timing | none | none | push to stack 16bit current thread time |
| EXCHANGE | EXCHANGE | none | none | exchange TOS with second in stack |
| DUP | dup | none | none | duplicate top of stack (TOS) |
| REVERSE | reverse| none | none | reverse bits of top stack |
| SLEEP | sleep | none | none | pop TOS and sleep it's number of clocks |
| APBRD | apbrd addr[8] | addr[7:0] | none | read APB bus at addr[8:0] address and push on stack |
| APBWR | apbwr addr[8] | addr[7:0] | none | write APB bus at addr[8:0] address and pop data from TOS |
| JUMP | jump addr[8]|  addr[7:0] | none   | jump, address in the next byte |
| JUMP_STACK| jump_stack|  none | none  | pop stack to pc and jump |
| CPU_NOW_EVENT | cpu_now_event thread[3:0] | none | none | create cpu event, pc in next byte |
| CPU_FUTURE_EVENT | cpu_future_event thread[3:0] | none | none |create cpu event timing |
| IO_SET_PIN | io_set_pin pin[3:0]  | none | none | for opcodes requiring pin index |
| IO_CATCH_CHANGE | io_catch_change | none | none  | tell IO to catch input change on IO_SET_PIN and activate the corresponding thread |
| IO_CATCH_TIME_STACK | io_catch_time_stack|none | none | tell IO to sample pin in the future, delay pop from stack |
| IO_TRI_NOW | io_tri_now|none |none | set pin to tristate now |
| IO_FORCE_NOW | io_force_now val | none | none | force pin to driving and to value "val" |
| IO_FORCE_FUTURE_STACK | io_force_future_stack val  | none | none | force pin to "val" after clocks in popped stack |
| IO_TRI_FUTURE_STACK | io_tri_future_stack|none | none | set pin to tristate in the future (TOS clocks) |
| IO_TRI_FUTURE | io_tri_future|delay | none | set pin to tristate, the delay is in the next byte |
| IO_CATCH_TIME | io_catch_time|delay | none |sample pin after (stack) clocks and wake up the thread |
| IO_FORCE_FUTURE | io_force_future val | delay | none |force the pin to val after "delay" clocks |
| JUMPZERO | jumpzero addr[8] | addr[7:0] | none | jump if A==0, address in the next byte |
| JUMPNOTZERO | jumpnotzero addr[8] | addr[7:0] | none  | jump if A==0, address in the next byte |
| JUMPPOS | jumppos addr[8] | addr[7:0] | none  | jump if A>0, address in the next byte |
| JUMPNEG | jumpneg addr[8] | addr[7:0] | none  | jump if A<0, address in the next byte |
| JUMPGT | jumpgt addr[8] | addr[7:0] | none |  jump if A>B, address in the next byte |
| JUMPEQ | jumpeq addr[8] | addr[7:0] | none |  jump if A==B, address in the next byte |
| SKIPZERO | skipzero skip[1:0] | none | none  | skip ski[[1:0] bytes if TOS==0 |
| SKIPNOTZERO | skipnotzero skip[1:0] | none | none | skip if TOS!=0 |
| CONDITION | condition cond[2:0] | none | none | check condition according to code and push to stack |
| READ_PINS | read_pins | none | none |  read pin current value (0 or 1) and push it|



:



# Field Programmable Logic Processor
This challenge appeared on my LinkedIn feed. It came from Jane Street company.  Reading the goal, it reminded me of a project we were toying with years ago - FPLP.   it seems like a good fit to implement the goal.

.

## 1. The Challenge (as copied from Jane Street site)
###     Goal: Design an open-source, general-purpose protocol emulator ASIC.

--------------------------------------------
## 2. How we attack this challenge

### 2.1 Overview of our old idea, and why it can be more effective than FPGA
We started from IOT ASIC project. Internet of things. It encompasses a wide range of potential projects and devices.
First candidate could be an FPGA that could serve as a platform upon which multitude of applications can be realized.

Many IOT applications deal with physical world. In this domain the speed of events is not getting faster.
Motor control as example is limited in speed , same as audio and low def video. Driving displays, communicating over slow channels,
sampling sensors - all these examples are not getting faster over time because of physics.  also LIN and slow CAN  when serving opening doors and windows in vehicles.

Another important aspect of these applications is their complexity. Big amount of logic  is needed to implement something like CAN protocols.
So there is complex logic coupled with modest speed/performance requirements.

On the other hand FPGA transistors are getting more numerous (and expensive to implement), power hungry and faster.
In the end , giga hertz fpga transistor of finFet technology implements humble UART or timer or something similarly slow.

The point here is that interfacing to physical devices can be handled by different approach.
FPGA implements logic by assigning each transistor (inside LUT) to a specific function. Our approach calls for sharing these fast transistors among many different functions.

One  way to explain our implemention approach  - is by analogy to Hardware Verilog Simulator of TestBench code.
Assume we implement verilog simulator on a chip. Customer writes a  Verilog code that implements
the desired functionality. The code  is compiled (by special compiler for our special processor)  into a program RAM.
The "simulation processor" executes the functionality by fetching it from the RAM.
The processor keeps the exact delays as written in the verilog code.  The processor is timing aware. It is activated by ready-to-run threads. Think of a thread as "assign" or "always" statement in verilog.
The user's verilog code is unlike RTL, but rather "testbench" variety.

Idea is to debug the code in regular simulator, and then upload it to the "real" hardware.

We call the processor Field Programmable Logic Processor. It includes mechanisms for keeping the precise timing declared in verilog code.

### 2.2 Example of UART design in testbench verilog.

To show general idea of "TestBench verilog". This is receive part of UART. It is not RTL, dont try to synthesize it, but under certain constraints it will simulate  real UART. All timing is in system clock.

<img src="uart_rx.png" alt="image-20260916111829664" style="zoom:50%;" />

This TX part

<img src="uart_tx.png" alt="image-20260916112519764" style="zoom:50%;" />

What is left, is to show that other standards can be realized by this architecture. 🤦

### 2.3 System view

Conceptual diagram of system setup



![image-20260916122216850](system.png)





### 2.4  FPLP Design

Some parts of the design are pretty good clear. Some more fuzzy.   Some effort is needed to put the Block Diagram here.

### 2.4.1 Special time aware IO

The IO bits,  can generate event on input change, sample the input at requested clock cycle,  drive output to a new value at requested clock cycle. And be able to bunch several IO's to behave like a bus (same control on subset of IOs)

### 2.4.2 Threads timing wheel

Threads become ready to run when related trigger (either internal or external) happens. Scheduler module activates highest priority thread on next available processor.

### 2.4.3 Triggers driven, Thread running CPU

Processor waken up by trigger starts runniing the related thread. Threads are short and once finished, CPU is ready to accept next job.

### 2.4.4 Data Addressing : bit, 2bit, 4bit, 8bits variables

left empty on purpose

### 2.4.5 Program Addressing  and Width

TBD

## 3. Minimal Hardware : severe hardware constraints

With the  given process, achieving 100 mhz should not be very hard.  The challenge is to fit usable amount of logic into the allocated space. Building a reasonable RAM from flops or latches is also not trivial.

The original architecture calls for several processors working in parallel on all threads (like wondering threads) . This will cover more tight timed protocols, However to implement CAN for example, will require more program and data rams and possibly a host processor. Here we cannot accomodate another CPU (like RiscV), so to prove the concept, we will communicate through the UART (real one) interface to laptop running support software.





## How to test

1. communicate with the debugUart using UART, The protocol is defined in additional document.
2. fill the program ram.
3. fill the doorbells registers.
4. enable the run.
5. See the pins toggle happily.

Full protocol defined in accompanying document.

## External hardware

The host connects to the project by UART. The default BaudRate is 1Mhz. can be changed later.
Optional are 4 LEDS. Have no predefined job. Can be used by application.
Optional are 3 (On/Off) Switches. Have no defined job. Can be used by application.

## Actual implementation for this challenge
1. Testbench verilog is not compiled yet. Instead sugar coated assembly is defined.
2. limited to 16 concurrent threads. limited to 16 external pins, but in TinyTapeout only 8 IOs connected.
3. Global timer and thread timing are limited to 10 bits. Longer delays need to be counted by repeating thread.
4. Only one processor instantiated.
5. IO pins can hold only two future activations. This is enough from producing precise short pulses.
6.  Each thread has time of activation and delays generated by code of that thread computed from it.
7.  Global time counter is used by capture IO requests. For example if a thread activated by pin change it gets the pin exact change clock as thread timing.

## Register file (both HOST and CPU can read/write it).
CPU accesses it through apbwr and apbrd opcodes.
- empty location returns 0xdeadbeef
- reset is async
- width is 32 bits


|addr|reg   |field|pos|access|width|reset|desc|
|----|------|-----|---|------|-----|-----|----|
|0x0|version| | |ro|16| |"version number"|
|0x4|control| | |rw|3| |"general controls"|
| | |ctrl_operate|[0:0]| |1| |"operate"|
| | |ctrl_softreset|[1:1]| |1| |"operate"|
| | |ctrl_event_to_rgf|[2:2]| |1| |"operate"|
|0x8|status| | |ro|8| |"status, TBD"|
|0xc|global_time| | |ro|10| |"continious, global time counter"|
|0x10|bunched_ios| | |rw|4| |"busses, treat some LSB pins as a bus ", not debugged.|
|0x14|enable_in_neg| | |rw|12| |"catch inputs change on neg edges "|
|0x18|enable_in_pos| | |rw|12| |"catch inputs change on pos edges"|
|0x1c|enable_in_threads| | |rw|12| |"enable thread wakeup"|
|0x20|uart_command| | |rw_pulse|17| |"give command from uart"|
|0x24|pin_sampled| | |ro|12| |"values of pins"|
|0x28|io_events| | |ro_pulse|16| |"io events queue"|
|0x2c|io_events_count| | |ro|4| |"io events queue"|
|0x30|bus_value| | |rw|12| |"direct read of inputs status"|
|0x34|leds| | |rw|32| |"optional led"|
|0x38|switches| | |ro|3| |"optional switches"|
|0x3c|prog_data| | |rw_pulse|16| |"program the doorbells, entry includes prog_thread[3:0],prog_pc[11:0]"|
|0x40|param0| | |rw|16| |"param0 to comm with host"|
|0x44|param1| | |rw|16| |"param1 to comm with host"|
|0x48|param2| | |rw|16| |"param2 to comm with host"|
|0x4c|param3| | |rw|16| |"param3 to comm with host"|
|0x50|fifo0| | |rw_pulse|8| |"results fifo, messages to the host"|
|0x54|fifo0count| | |ro|8| |"fifo0 count"|
|0x58|fifo0out| | |ro_pulse|8| |"results fifo"|
|0x5c|fifo1| | |rw_pulse|8| |"results 0 fifo depth 4"|
|0x60|fifo1count| | |ro|8| |"fifo1 count"|
|0x64|fifo1out| | |ro_pulse|8| |""|
|0x68|ext_event| | |rw_pulse|4| |"external triggers"|
|0x6c|map0fifo| | |rw|4| |"thread where to map fifo0 not empty"|
|0x70|map1fifo| | |rw|4| |"thread where to map fifo1 not empty"|

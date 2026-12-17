# Talking to the design
It works through debug UART. The host operates by connecting to this UART.

## UART protocol.
To talk to and monitor the design, simple UART protocol is used. 
The incoming characters (all ASCII text) are parsed and translated into commands.
![debuguart0](media/debuguart.svg)
The commands are APB reads and writes and some support commands.

**letter case matters. hex values are lower case.**
The host talks with UART using text characters. 

- A23fa. <CRLF>   : set address to 0x23fa. Dot char commits the address, <CRLF> is for readability.
- Waa224455.  <CRLF>  : create write transaction with this data.
- r.                    : create read transaction with given address and increment the address. The result will be transmitted on TXD. 
- R.                    : create read transaction with given address and dont increment the address. The result will be transmitted on TXD. 
- B3344.  <CRLF>      : change baudrate to 0x3344 value. !Baudrate here is the clock divider factor! 
- N0.                   : echo off.  turn off auto echo of anything You type. Good for include scripts.
- N1.                   : echo on. 

Typical sequence can be: 

A100.R. <CRLF>    will print the value of register at address 0x100.

## DEBUG UART operation
Power on reset, DebugUart continiously transmits "TT Jane" string through the TXD.
Host laptop should receive it and it makes sure the BUADRATES are in sync.  Typing in any characters will stop the greeetng.
Adjustment of laptop baudrate is needed in case giberish characters arrive.
DebugUart is configured using it's RGF.
APB address range  0x10000 to 0x2000
Rates of "Microphones" and "Speakers" are adjusted using specific registers.

Boards microUSB is primary connections of the uart.

Python script "talk.py"  does the job and more (included in the package)



#! /usr/bin/env python3

import os,sys
import fplpx_asm_coding as asm
from fplp_rgf_defs import ADDR_MAP

# add_coding("load",0x3e,[('addr', 0, 1)],"","","second")

Listing = []
Defines = {}
Codings = {}
Vars = {}
Labels = {}
Threads = {}

for Key in ADDR_MAP:
    Defines[Key] = ADDR_MAP[Key]


def add_coding(Opcode,Base,Fields,_a,_b,_c):
    Codings[Opcode] = Base,Fields
asm.init_coding(add_coding)


def main():
    Fname = sys.argv[1]
    Oname = 'out.lst'
    if len(sys.argv)>2:
        Oname = sys.argv[2]
    run(Fname,Oname)

def run(Fname,Oname):
    File = open(Fname)
    Lines = File.readlines()
    for ind,line in enumerate(Lines):
        if '#' in line:
            line = line[:line.index('#')]
            Lines[ind] = line

    createRom(Lines)
    scanLabels(Lines)
    Fout = open(Oname,'w')
    for Thread in Threads:
        Fout.write('thread %s %s\n' % (Thread,hex(Threads[Thread])))
    LBLS = {}
    for Line in Listing:
        wrds = Line.split()
        if (len(wrds)>0) and (wrds[1] == 'label'):
            LBLS[wrds[2]] = int(wrds[0],16)
    for ind,Line in enumerate(Listing):
        wrds = Line.split()
        if wrds[1][0] == '|':
            Lbl = wrds[1][1:-1]
            Val = LBLS[Lbl]
            Val = Val & 0xff
            wrds[1] = '%02x' % Val
            Line = ' '.join(wrds)
            Listing[ind] = Line+' label %s\n' % Lbl
        if (len(wrds)>=3) and wrds[2].startswith('++'):
            Lbl = wrds[2][2:]
            Val = LBLS[Lbl]
            Val = (Val>>8) & 1
            Fix = int(wrds[1],16)+Val
            wrds[1] = '%02x' % Fix
            Line = ' '.join(wrds)
            Listing[ind] = Line+'\n'
        if (len(wrds)>=3) and wrds[1].startswith('++'):
            Str1 = wrds[1][2:]
            Ws = Str1.split('.')
            if len(Ws) == 2:
                Lbl = Ws[0]
                Val = LBLS[Lbl]
                if Ws[1] == 'high':
                    Val = Val>>8
                    wrds[1] = '%02x' % Val
                elif Ws[1] == 'low':
                    Val = Val & 0xff
                    wrds[1] = '%02x' % Val
                Line = ' '.join(wrds)
                Listing[ind] = Line+'\n'


    for List in Listing:
        Fout.write(List)
    Fout.close()

def expandMacros(Lines):
    ind = 0
    while ind<len(Lines):
        line = Lines[ind]
        expandM(ind,line,Lines)
        ind += 1

def expandM(ind,line,Lines):
    wrds = line.split()
    if len(wrds)>0:
        if (len(wrds)==3) and (wrds[1] == '<=') and isvar(wrds[0]):
            Dst = wrds[0]
            Src = wrds[2]
            make_push(ind,['<=',Src],line,Lines)  
            Nline = 'store %s   # aaaa\n' % Dst
            Lines.insert(ind+1,Nline)
        elif wrds[0] == '<=':
            make_push(ind,wrds,line,Lines)  



def make_push(ind,wrds,line,Lines):   
        Val = wrds[1]
        if isvar(Val):
            line = 'load %s   # %s\n' % (Val,line[:-1])
        else:
            Xval = xeval(Val)
            if Xval<16:
                line = 'loadi 0x%x   # %s\n' % (Xval,line[:-1])
            elif Xval<256:
                line = 'loadi8 0x%x   # %s\n' % (Xval,line[:-1])
            else: 
                line = 'loadi16 0x%x   # %s\n' % (Xval,line[:-1])
        Lines[ind] = line

def createRom(Lines):
    for ind,line in enumerate(Lines):
        justvars(ind,line)
    assignvars()
    expandMacros(Lines)
    for ind,line in enumerate(Lines):
#        print(ind,line[:-1])
        asmit(ind,line)

Simples = 'pc jump_stack yield_nopc dup condition io_force_future_stack io_catch_time_stack io_catch_change read_pins loadi sleep addi nop add sub and or land lor  xor neg not shiftr shiftl reverse mask global_time thread_timing'.split()
Doubles = 'yield load store loadi8'.split()
Addr = 0

Varwids = {1:[],2:[],4:[],8:[],16:[]}
def justvars(ind,line):
    wrds = line.split()
    if len(wrds)>0:
        if len(wrds)==0:
            pass
        elif (len(wrds)>=3) and( wrds[0] == 'var'):
            Wid = xeval(wrds[2])
            Var = wrds[1]
            if Wid not in Varwids:
                print('ERROR! var %s wid %d, is not in %s list' % (Var,Wid,list(Varwids.keys())))
            else:
                Varwids[Wid].append(Var)

def assignvars():
    Varfile = open('varsfile.v','w')
    Varfile.write('module varsfile();\n')
    Run = 0
    Pos = 0
    for Wid,Code in [(1,0),(2,1),(4,2),(8,3),(16,4)]:
        List = Varwids[Wid]

        Skip = Run % Wid
        if (Skip!=0):
            Pos += (Wid-Skip)
            Run += (Wid-Skip)

        for Var in List: 
            Off = Pos >> Code
            Addr = (Off<<3) + Code
            Vars[Var] = (Wid,Addr)
            Listing.append('var %s wid=%d addr=%03x pos=%d run=%d code=%d off=%d\n' % (Var,Wid,Addr,Pos,Run,Code,Off))

            Varfile.write('wire [%d:0] %s = tb.dut.fplp_cluster.cpu_cluster.cpu_top.variables.mem[%d:%d];\n' % (Wid-1,Var,Pos+Wid-1,Pos))
            Pos  += Wid
            Run += Wid
    Varfile.write('initial $dumpvars(0,varsfile);\n')
    Varfile.write('endmodule\n')
    Varfile.close()
            


def asmit(ind,line):
    global Addr,Thread
    wrds = line.split()
    if len(wrds)>0:
        if len(wrds)==0:
            pass
        elif (len(wrds)==2) and( wrds[1] == ':'):
            Label = wrds[0]
            Eline = '%02x label %s\n' % (Addr,Label)
            Listing.append(Eline)
        elif (len(wrds)>=3) and( wrds[0] == 'var'):
            pass
        elif (len(wrds)==2) and( wrds[0] == 'thread'):
            Thread = wrds[1]
            Labels['thread%s' % Thread] = Addr
            Threads[Thread] = Addr
        elif (wrds[0] in ['self_now','cpu_now_event']):
            Pc = xeval(wrds[1])
            wrds = ['cpu_now_event',Thread]
            Base,Fields = Codings['cpu_now_event']
            Code = use_asm(wrds,Base,Fields)
            Eline = '%02x %02x %s\n' % (Addr,Code,line[:-1])
            Listing.append(Eline)
            Addr += 1
            Eline = '%02x %02x     %s\n' % (Addr,Pc,'.word')
            Listing.append(Eline)
            Addr += 1
        elif (wrds[0] in ['self','cpu_future_event']):
            Base,Fields = Codings['cpu_future_event']
            wrds = ['cpu_future_event',Thread]
            Code = use_asm(wrds,Base,Fields)
            Eline = '%02x %02x %s\n' % (Addr,Code,line[:-1])
            Listing.append(Eline)
            Addr += 1
            Pc = Threads[Thread]
            Eline = '%02x %02x     %s\n' % (Addr,Pc,'.word')
            Listing.append(Eline)
            Addr += 1
        elif (wrds[0] in ['thread_now']):
            Base,Fields = Codings['cpu_now_event']
            Pc = xeval(wrds[2])
            wrds = ['cpu_now_event',wrds[1]]
            Code = use_asm(wrds,Base,Fields)
            Eline = '%02x %02x %s\n' % (Addr,Code,line[:-1])
            Listing.append(Eline)
            Addr += 1
            Eline = '%02x %02x     %s\n' % (Addr,Pc,'.word')
            Listing.append(Eline)
            Addr += 1

        elif (wrds[0] in ['thread']):
            Base,Fields = Codings['cpu_future_event']
            Pc = xeval(wrds[2])
            wrds = ['cpu_future_event',wrds[1]]
            Code = use_asm(wrds,Base,Fields)
            Eline = '%02x %02x %s\n' % (Addr,Code,line[:-1])
            Listing.append(Eline)
            Addr += 1
            Eline = '%02x %02x     %s\n' % (Addr,Pc,'.word')
            Listing.append(Eline)
            Addr += 1

        elif (wrds[0] in 'catch_change'):
            wrds[0] = 'io_catch_change'
            Base,Fields = Codings['io_catch_change']
            Code = use_asm(wrds,Base,Fields)
            Eline = '%02x %02x %s\n' % (Addr,Code,line[:-1])
            Listing.append(Eline)
            Addr += 1
        elif (wrds[0] in 'catch_time'):
            if len(wrds) == 3:
                wrds0 = ['io_set_pin',xeval(wrds[2])]
                Base,Fields = Codings[wrds0[0]]
                Code = use_asm(wrds0,Base,Fields)
                Eline = '%02x %02x     %s\n' % (Addr,Code,' '.join(['io_set_pin',wrds[2]]))
                Listing.append(Eline)
                Addr += 1

            if len(wrds)>=2:
                if isvar(wrds[1]):
                    Base,Fields = Codings['loadi8']
                    Code = use_asm(['load',wrds[1]] ,Base,Fields)
                    Eline = '%02x %02x     %s\n' % (Addr,Code,' '.join(['load',wrds[1]]))
                    Listing.append(Eline)
                    Addr += 1
                    wrds[0] = 'io_catch_time_stack'
                    Base,Fields = Codings['io_catch_time_stack']
                    Code = use_asm(wrds,Base,Fields)
                    Eline = '%02x %02x     %s  %s\n' % (Addr,Code,' '.join(wrds),line[:-1])
                    Listing.append(Eline)
                    Addr += 1
                else:
                    wrds[0] = 'io_catch_time'
                    Base,Fields = Codings['io_catch_time']
                    Code = use_asm(wrds,Base,Fields)
                    Eline = '%02x %02x      %s  %s\n' % (Addr,Code,' '.join(wrds),line[:-1])
                    Listing.append(Eline)
                    Addr += 1
                    Eline = '%02x %02x     %s\n' % (Addr,xeval(wrds[1]),'.word')
                    Listing.append(Eline)
                    Addr += 1
                
            if len(wrds) == 1:
                wrds[0] = 'io_catch_time_stack'
                Base,Fields = Codings['io_catch_time_stack']
                Code = use_asm(wrds,Base,Fields)
                Eline = '%02x %02x %s\n' % (Addr,Code,line[:-1])
                Listing.append(Eline)
                Addr += 1
        elif (wrds[0] in ['io_force_now', 'force_now']):
            wrds[0] = 'io_force_now'
            Base,Fields = Codings['io_force_now']
            Code = use_asm(wrds,Base,Fields)
            Eline = '%02x %02x %s\n' % (Addr,Code,line[:-1])
            Listing.append(Eline)
            Addr += 1
        elif (wrds[0] == 'io_tri_now'):
            Base,Fields = Codings['io_tri_now']
            Code = use_asm(wrds,Base,Fields)
            Eline = '%02x %02x %s\n' % (Addr,Code,line[:-1])
            Listing.append(Eline)
            Addr += 1
        elif (wrds[0] == 'tri_now'):
            if len(wrds) == 2:
                wrds0 = ['io_set_pin',xeval(wrds[1])]
                Base,Fields = Codings[wrds0[0]]
                Code = use_asm(wrds0,Base,Fields)
                Eline = '%02x %02x     %s\n' % (Addr,Code,' '.join(['io_set_pin',wrds[1]]))
                Listing.append(Eline)
                Addr += 1

            wrds[0] = 'io_tri_now'
            Base,Fields = Codings['io_tri_now']
            Code = use_asm(wrds,Base,Fields)
            Eline = '%02x %02x %s\n' % (Addr,Code,line[:-1])
            Listing.append(Eline)
            Addr += 1
        elif (wrds[0] == 'force'):
            if len(wrds) == 2:
                wrds[0] = 'io_force_future_stack'
                Base,Fields = Codings['io_force_future_stack']
                Code = use_asm(wrds,Base,Fields)
                Eline = '%02x %02x %s\n' % (Addr,Code,line[:-1])
                Listing.append(Eline)
                Addr += 1
            if len(wrds) == 4:
                wrds0 = ['io_set_pin',wrds[3]]
                Base,Fields = Codings[wrds0[0]]
                Code = use_asm(wrds0,Base,Fields)
                Eline = '%02x %02x %s\n' % (Addr,Code,' '.join(wrds0))
                Listing.append(Eline)
            if len(wrds) >= 3:
                if isvar(wrds[2]):
                    Base,Fields = Codings['loadi8']
                    Code = use_asm(['load',wrds[2]] ,Base,Fields)
                    Eline = '%02x %02x     %s\n' % (Addr,Code,' '.join(['load',wrds[2]]))
                    Listing.append(Eline)
                    Addr += 1
                    wrds[0] = 'io_force_future_stack'
                    Base,Fields = Codings['io_force_future_stack']
                    Code = use_asm(wrds,Base,Fields)
                    Eline = '%02x %02x     %s  %s\n' % (Addr,Code,' '.join(wrds),line[:-1])
                    Listing.append(Eline)
                    Addr += 1
                else:
                    wrds[0] = 'io_force_future_'
                    Base,Fields = Codings['io_force_future']
                    Code = use_asm(wrds,Base,Fields)
                    Eline = '%02x %02x      %s  %s\n' % (Addr,Code,' '.join(wrds),line[:-1])
                    Listing.append(Eline)
                    Addr += 1
                    Eline = '%02x %02x     %s\n' % (Addr,xeval(wrds[2]),'.word')
                    Listing.append(Eline)
                    Addr += 1


        elif (wrds[0] == 'tri'):
            if (len(wrds) == 3):
                wrds0 = ['io_set_pin',wrds[2]]
                Base,Fields = Codings[wrds0[0]]
                Code = use_asm(wrds0,Base,Fields)
                Eline = '%02x %02x %s\n' % (Addr,Code,' '.join(wrds0))
                Listing.append(Eline)
                Addr += 1

                if isvar(wrds[1]):
                    Base,Fields = Codings['loadi8']
                    Code = use_asm(['load',wrds[1]] ,Base,Fields)
                    Eline = '%02x %02x     %s\n' % (Addr,Code,' '.join(['load',wrds[2]]))
                    Listing.append(Eline)
                    Addr += 1
                    wrds[0] = 'io_tri_future_stack'
                    Base,Fields = Codings['io_tri_future_stack']
                    Code = use_asm(wrds,Base,Fields)
                    Eline = '%02x %02x     %s  %s\n' % (Addr,Code,' '.join(wrds),line[:-1])
                    Listing.append(Eline)
                    Addr += 1
                else:
                    wrds[0] = 'io_tri_future'
                    Base,Fields = Codings[wrds[0]]
                    Code = use_asm(wrds,Base,Fields)
                    Eline = '%02x %02x      %s  %s\n' % (Addr,Code,' '.join(wrds),line[:-1])
                    Listing.append(Eline)
                    Addr += 1
                    Eline = '%02x %02x     %s\n' % (Addr,xeval(wrds[1]),'.word')
                    Listing.append(Eline)
                    Addr += 1
        elif wrds[0] in Codings:
            
            Base,Fields = Codings[wrds[0]]
            if (wrds[0] in Simples):
                Code = use_asm(wrds,Base,Fields)
                Eline = '%02x %02x %s\n' % (Addr,Code,line[:-1])
                Listing.append(Eline)
                Addr += 1
            elif (wrds[0] in Doubles):
                Code = use_asm(wrds,Base,Fields)
                if (wrds[1] == 'PC'):
                    addr = Addr+2
                else:
                    addr = xeval(wrds[1])
                try:
                    Code |= (addr & 0x100)>>8
                    Eline = '%02x %02x %s\n' % (Addr,Code,line[:-1])
                    Listing.append(Eline)
                except:
                    Eline = '%02x %02x ++%s  %s\n' % (Addr,Code,wrds[1],line[:-1])
                    Listing.append(Eline)
                    addr = wrds[1]
                Addr += 1
                try:
                    Eline = '%02x %02x     %s\n' % (Addr,addr & 0xff,'.word')
                except:
                    Eline = '%02x |%s|     .word\n' % (Addr,wrds[1])
                Listing.append(Eline)
                Addr += 1
            elif (wrds[0] in 'loadi16'):
                Code = use_asm(wrds,Base,Fields)
                Data = xeval(wrds[1])

                Eline = '%02x %02x %s\n' % (Addr,Code,line[:-1])
                Addr += 1
                Listing.append(Eline)
                if type(Data) is str:
                    Eline = '%02x %s.high     .word\n' % (Addr,Data)
                    Addr += 1
                    Listing.append(Eline)
                    Eline = '%02x %s.low     .word\n' % (Addr,Data)
                    Addr += 1
                    Listing.append(Eline)
                else:                    
                    Eline = '%02x %02x     %s\n' % (Addr,Data & 0xff,'.word')
                    Listing.append(Eline)
                    Addr += 1
                    Eline = '%02x %02x     %s\n' % (Addr,(Data>>8) & 0xff,'.word')
                    Listing.append(Eline)
                    Addr += 1
            elif (wrds[0] == 'io_set_pin'):
                Code = use_asm(wrds,Base,Fields)
                Eline = '%02x %02x     %s\n' % (Addr,Code,line[:-1])
                Listing.append(Eline)
                Addr += 1
            elif (wrds[0] == 'stori'):
                Val = xeval(wrds[1])
                addr = xeval(wrds[2])
                Bit = (addr>>8) & 1
                addr2 = addr>>1
                wrds[2] = str(Bit)
                Code = use_asm(wrds,Base,Fields)
                Eline = '%02x %02x     %s\n' % (Addr,Code,line[:-1])
                Listing.append(Eline)
                Addr += 1
                word8(addr & 0xff,Addr)
                Addr += 1

            elif (wrds[0] in ['apbrd']):
                addr = xeval(wrds[1])
                Bit = (addr>>8) & 1
                addr2 = addr
                wrds[1] = str(Bit)
                Code = use_asm(wrds,Base,Fields)
                Eline = '%02x %02x    # 0x%02x  %s\n' % (Addr,Code,Base,line[:-1])
                Listing.append(Eline)
                Addr += 1
                word8(addr2,Addr)
                Addr += 1
                if len(wrds) == 3:
                    Addr = storevar(wrds[2],Addr)

            elif (wrds[0] in ['apbwr']):
                if len(wrds) == 3:
                    if isvar(wrds[2]):
                        Addr = loadvar(wrds[2],Addr)
                    else:
                        Val = xeval(wrds[2])
                        Addr = loadi8(Val,Addr)



                addr = xeval(wrds[1])
                Bit = (addr>>8) & 1
                addr2 = addr
                wrds[1] = str(Bit)
                Code = use_asm(wrds,Base,Fields)
                Eline = '%02x %02x     %s\n' % (Addr,Code,line[:-1])
                Listing.append(Eline)
                Addr += 1
                Eline = '%02x %02x     %s\n' % (Addr,addr2,'.word')
                Listing.append(Eline)
                Addr += 1

            elif (wrds[0] in ['jumpzero','jumpnotzero','jumppos','jumpneg','jumpgt','jumpeq','jump']):
                Label = wrds[1]
                wrds[1] = 0
                Code = use_asm(wrds,Base,Fields)
                Eline = '%02x %02x     %s\n' % (Addr,Code,line[:-1])
                Listing.append(Eline)
                Addr += 1
                Eline = '%02x %s     %s\n' % (Addr,Label,'.word')
                Listing.append(Eline)
                Addr += 1



            else:
                print(">>>>0 failed %s" % line)
        else:
            print(">>>>1 failed %s |%s|" % (line,wrds))

def xeval(Txt):
    if type(Txt) is str:
        if Txt in Vars: return varaddress(Txt)
        try:
            return eval(Txt,Defines | Labels)
        except:
#            print('ERROR EVAL failed on "%s" (%s)' % (Txt,Labels))
            return Txt
    else:
        return Txt

def use_asm(wrds,Base,Fields):
    Res = Base
    for ind,(Field,St,Wid) in enumerate(Fields):
        Mask = (1<<Wid)-1
        Stx = (1+St)-Wid
        if (Field != 'addr') and (len(wrds)>(ind+1)):
            Var = xeval(wrds[ind+1])
            Res += (Var & Mask)<<Stx
    return Res

def isvar(Txt): 
    return Txt in Vars

def loadi8(Val,Addr):
    if isvar(Val):
        return loadvar(Val,Addr)
    else:
        Xval = xeval(Val)
        if Xval<16:
            Base,Fields = Codings['loadi']
            Code = use_asm(['loadi',Val] ,Base,Fields)
            Eline = '%02x %02x     %s\n' % (Addr,Code,' '.join(['loadi',str(Val)]))
            Listing.append(Eline)
            return Addr+1
        elif Xval<256:
            Base,Fields = Codings['loadi8']
            Code = use_asm(['loadi8'] ,Base,Fields)
            Eline = '%02x %02x     %s\n' % (Addr,Code,' '.join(['loadi8',str(Val)]))
            Listing.append(Eline)
            word8(Val,Addr+1)
            return Addr+2
        else: 
            Base,Fields = Codings['loadi16']
            Code = use_asm(['loadi16'] ,Base,Fields)
            Eline = '%02x %02x     %s\n' % (Addr,Code,' '.join(['loadi16',str(Val)]))
            Listing.append(Eline)
            word8(Xval & 0xff,Addr+1)
            word8((Xval>>8)&0xff,Addr+2)
            return Addr+3



def loadvar(Var,Addr):
    addr = varaddress(Var)
    Base,Fields = Codings['load']
    Code = use_asm(['load',(addr>>8)&1] ,Base,Fields)
    Eline = '%02x %02x   # 0x%02x  %s\n' % (Addr,Code,Base,' '.join(['loadi8',str(Var)]))
    Listing.append(Eline)
    word8(addr & 0xff,Addr+1)
    return Addr+2

def storevar(Var,Addr):
    addr = varaddress(Var)
    Base,Fields = Codings['load']
    Code = use_asm(['store',(addr>>8)&1] ,Base,Fields)
    Eline = '%02x %02x   # 0x%02x  %s\n' % (Addr,Code,Base,' '.join(['store',str(Var)]))
    Listing.append(Eline)
    word8(addr & 0xff,Addr+1)
    return Addr+2

def word8(Wrd,Addr):
    Eline = '%02x %02x     %s\n' % (Addr,Wrd,'.word')
    Listing.append(Eline)
    
def  varaddress(Var):
    if Var not in Vars:
        print('ERROR! no var "%s"' % Var)
        return 0
    return Vars[Var][1]
        
def scanLabels(Lines):
    for ind,Line in enumerate(Listing):
        wrds = Line.split()
        if len(wrds)<2:
            pass
        elif wrds[1] == 'label':
            Label = wrds[2]
            Addr = int(wrds[0],16)
            Labels[Label] = Addr
    for ind,Line in enumerate(Listing):
        wrds = Line.split()
        if wrds[1] in Labels:
            wrds[1] = '%02x' % (Labels[wrds[1]])
            Line = ' '.join(wrds) + '\n'
            Listing[ind] = Line

if __name__ == '__main__':
    main()


#! /usr/bin/env python3

import os,sys




import logs

Vars = {}
Labels = {}
Listing = []
Opcodes = []
Defines = {}
import fplp_asm
def main():
    Fname = sys.argv[1]
    File = open(Fname)
    Lines = File.readlines()
    Lines = createSequence(Fname,Lines)
    
    cleanComments(Lines)
    Lines = expandSequences(Lines)
    getVars(Lines)
    getLabels(Lines)
    reworkForIfElse(Lines)
#    for ind,line in enumerate(Lines):
#        print('AAAA',ind,line[:-1])
    workLines(Lines)
    Oname = dumpCode(Fname)
    fplp_asm.run(Oname,'out.lst')
#     os.system(' ../llbin/fplp_asm.py  %s' % Oname)

def createSequence(Fname,Lines):
    w0 = Fname.split('/')
    w1 = w0[-1]
    w2 = w1.split('.')
    Fname = w2[0]
    state = 'idle'
    Codes = []
    Tb = []
    for line in Lines:
        wrds = line.split()
        if state == 'idle':
            if (len(wrds) == 1) and (wrds[0] == 'tb_sequence'):
                state = 'work'
            else:
                Codes.append(line)
        elif state == 'work':
            if (len(wrds) == 1) and (wrds[0] == 'end'):
                state = 'idle'
            else:
                Tb.append(line)
    if (Tb!=[]):
        Fout = open('%s.seq' % Fname,'w')
        for line in Tb:
            Fout.write(line)
        Fout.close()
    return Codes


def dumpCode(Fname):
    if Fname.endswith('.code'):
        Oname = Fname.replace('.code','.asm')
    elif Fname.endswith('.asm'):
        Oname = Fname.replace('.asm','.oasm')
    Fasm = open(Oname,'w')
    for line in Opcodes:
        if ('thread' not in line)and(':' not in line) : line = '    '+line
        Fasm.write('%s\n' % line)
    Fasm.close()
    return Oname

SEQUENCES = {}
def expandSequences(Lines):
    state = 'idle'
    Seq = ''
    News = []
    for line in Lines:
        wrds = line.split()
        if state == 'idle':
            if (len(wrds) == 2) and (wrds[0] == 'sequence'):
                Seq = wrds[1]
                SEQUENCES[Seq] = []
                state = 'sequence'
            else:
                News.append(line)
        elif state == 'sequence':
            if (len(wrds)>0) and (wrds[0] == 'end'):
                state = 'idle'
            else:
                SEQUENCES[Seq].append(line)
    Final = []
    for line in News:
        wrds = line.split()
        if (len(wrds) == 2) and (wrds[0] == 'include'):
            What = wrds[1]
            Final.extend(SEQUENCES[What])
        else:
            Final.append(line)
    return Final                




def reworkForIfElse(Lines):
    startOf = []
    Label = 0
    for ind,line in enumerate(Lines):
        wrds = openSpaces(line)
        if len(wrds)==0:
            pass
        elif (wrds[0] == 'if') and (wrds[-1] == '{'):
            startOf.append((ind,'if',[]))
        elif (wrds[0] == 'for') and (wrds[-1] == '{'):
            Str = ' '.join(wrds[2:-2])
            WW = Str.split(';')

            Lines[ind] = '%s ; label%d : ' % (WW[0],Label)
            startOf.append((ind,'for',[Label,WW[1],WW[2]]))
            Label += 1
        elif (len(wrds) >= 3) and (wrds[0] == '}')and(wrds[1] == 'else'):
            Last,Who,More = startOf.pop(-1)
            Lines[ind] = 'goto label%d ; label%d : ' % (Label+1,Label)
            Lines[Last] = Lines[Last].replace('{','ngoto label%s ' % Label)
            startOf.append((ind,'else',[Label+1]))
            Label += 2
        elif wrds[0] == '}':
            Last,Who,More = startOf.pop(-1)
            if Who == 'else':
                 Lines[ind] = 'label%d : ' % (More[0])
            elif Who == 'if':
                Lines[ind] = 'label%d : ' % Label
                Lines[Last] = Lines[Last].replace('{','ngoto label%s ' % Label)
                Label += 1
            elif Who == 'for':
                Lbl,Cond,Update = More
                Lines[ind] = '%s ; if (%s) goto label%d ' % (Update,Cond,Lbl)
            else:
                print('ERROR! in "}" in "%s" @line=%d' % (Lines[ind],lineNum))
    ind = 0
    while ind<len(Lines):
        line = Lines[ind]
        if ';' in line:
            ww = line.split(';')
            ww.reverse()
            Lines[ind] = ww[0]
            for part in ww[1:]:
                Lines.insert(ind,part)
        ind += 1


lineNum = 0
def workLines(Lines):
    global lineNum
    for ind,line in enumerate(Lines):
        lineNum = ind
        workLine(line)
CurrentThread = 0
def workLine(line):
    global CurrentThread
    ww = line.split()
    if len(ww)==0:
        pass
    elif ww[0] == 'thread':
        addOpcode('thread %s' % ww[1])
        CurrentThread = ww[1]
    elif ww[0] == 'arm_self':
        generateExpr(ww[1])
        addOpcode('cpu_future_event %s' % CurrentThread)
    elif ww[0] == 'arm_task':
        if len(ww) == 3:
            generateExpr(ww[2])
            addOpcode('cpu_future_event %s' % ww[1])
        else:
            addOpcode('cpu_now_event %s' % ww[1])
    elif ww[0] == 'io_catch':
        if len(ww) == 2:
            addOpcode('io_set_pin %s' % ww[1])
            addOpcode('io_catch_change')
        elif len(ww) == 3:
            addOpcode('io_set_pin %s' % ww[1])
            generateExpr(ww[2])
            addOpcode('io_catch_time_stack')
    elif ww[0] == 'force0':
        if len(ww) == 2:
            addOpcode('io_set_pin %s' % ww[1])
            addOpcode('io_force_now 0')
        elif len(ww) == 3:
            addOpcode('io_set_pin %s' % ww[1])
            generateExpr(ww[2])
            addOpcode('io_force_future_stack 0')
    elif ww[0] == 'force1':
        if len(ww) == 2:
            addOpcode('io_set_pin %s' % ww[1])
            addOpcode('io_force_now 1')
        elif len(ww) == 3:
            addOpcode('io_set_pin %s' % ww[1])
            generateExpr(ww[2])
            addOpcode('io_force_future_stack 1')


    elif ww[0] == 'tristate':
        if len(ww) == 2:
            addOpcode('io_set_pin %s' % ww[1])
            addOpcode('io_tri_now')
        elif len(ww) == 3:
            generateExpr(ww[2])
            addOpcode('io_tri_future_stack %s' % ww[1])
    elif ww[0] == 'global_time':
        addOpcode('global_time')
    elif ww[0] == 'goto':
        addOpcode('jump %s' % ww[1])
    elif ww[0] == 'read_pins':
        addOpcode('io_set_pin %s' % ww[1])
        addOpcode('read_pins')
    elif ww[0] == 'sleep':
        generateExpr(ww[1])
        addOpcode('sleep')
    elif ww[0] == 'dup':
        addOpcode('dup')
    elif ww[0] == 'if':
        if 'goto' in ww:
            Cond = ' '.join(ww[1:ww.index('goto')])
            Jump = ww[-1]
            generateExpr(Cond)
            addOpcode('jumpnotzero %s' % Jump)
            return
        elif 'ngoto' in ww:
            Cond = ' '.join(ww[1:ww.index('ngoto')])
            Jump = ww[-1]
            generateExprInvert(Cond)
            addOpcode('jumpnotzero %s' % Jump)
            return
        else:
            print('ERROR! "if" ignored %s line=%s' % (' '.join(ww),lineNum))
    elif ww[0] == '=':
        generateExpr(ww[1:])
    elif (len(ww)>1) and (ww[1] == ':'):
        addOpcode('%s :' % ww[0])
    elif (len(ww)>1) and (ww[1] == '='):
        if len(ww)>2:
            generateExpr(ww[2:])
        if (ww[0] == 'pc'):
            addOpcode('jump_stack')
        else:
            addOpcode('store %s' % ww[0])
    elif ww[0] == 'nop':
        if len(ww)>=2:
            Nop = evalx(ww[1])
        else:
            Nop = 0
        addOpcode('nop %s' % hex(Nop))
    elif ww[0] in ['add','+']:
        addOpcode('add')
    elif ww[0] in ['pc']:
        addOpcode('pc')
    elif ww[0] in ['jump_stack']:
        addOpcode('jump_stack')
    elif ww[0] in  ['sub','-']:
        addOpcode('sub')
    elif ww[0] == '&&':
        addOpcode('land')
    elif ww[0] == '&':
        addOpcode('and')
    elif ww[0] == '||':
        addOpcode('lor')
    elif ww[0] == '|':
        addOpcode('or')
    elif ww[0] == '^':
        addOpcode('xor')
    elif ww[0] == '==':
        addOpcode('condition 0')
    elif ww[0] == 'reverse':
        addOpcode('reverse')
    elif ww[0] == '!=':
        addOpcode('condition 1')
    elif ww[0] == '<':
        addOpcode('condition 2')
    elif ww[0] == '>':
        addOpcode('condition 3')
    elif ww[0] in ['<=','=<']:
        addOpcode('condition 4')
    elif ww[0] in ['>=','=>']:
        addOpcode('condition 5')
    elif ww[0] == '>>':
        addOpcode('shiftr %s' % ww[1])
    elif ww[0] == '<<':
        addOpcode('shiftl %s' % ww[1])
    elif ww[0] == 'yield_nopc':
        addOpcode('yield_nopc')
    elif ww[0] == 'yield':
        if len(ww) == 1:
            addOpcode('yield PC')
        else:
            addOpcode('yield %s' % ww[1])
    elif ww[0] == 'apbrd':
        addOpcode('apbrd %s' % ww[1])
        if len(ww) == 3:
            addOpcode('store %s' % ww[2])
    elif ww[0] == 'apbwr':
        if (len(ww) == 3): workLine('= %s' % ww[2])
        addOpcode('apbwr %s' % ww[1])
    elif ww[0] == 'var':
        pass
    else:
        logs.log_error('missing line "%s" line=%d' % (line,lineNum))

def joins(Expr):
    if type(Expr) is str: return Expr
    if type(Expr) is list:
        for ind,AA in enumerate(Expr):
            AA = joins(AA)
            Expr[ind] = AA
        Expr = ' '.join(Expr)
        return Expr

def openSpaces(Expr):
#    if type(Expr) is list:
#        print("XPR",Expr)
#        Expr = ' '.join(Expr)
    Expr = joins(Expr)
    for Chr in '-{};!+()><=&|' :
        Expr = Expr.replace(Chr,' %s ' % Chr)
    Expr = Expr.replace('  ',' ')
    Expr = Expr.replace('< <','<<')
    Expr = Expr.replace('& &','&&')
    Expr = Expr.replace('| |','||')
    Expr = Expr.replace('> >','>>')
    Expr = Expr.replace('> =','>=')
    Expr = Expr.replace('= =','==')
    Expr = Expr.replace('= <','=<')
    Expr = Expr.replace('< =','=<')
    Expr = Expr.replace('! <','!=')
    Expr = Expr.replace('& &','&&')
    Expr = Expr.replace('| |','||')
    wrds = Expr.split()
    return wrds
    
def generateExprInvert(Expr):
    if type(Expr) is str:
        wrds = openSpaces(Expr)
        stck = nest_parentheses(wrds)
    else:
        stck = Expr
    if len(stck) == 1:
        generateExprInvert(stck[0])
        return
    if len(stck)==2:
        generateExpr(stck[1])
        Invert = invertCond(stck[0])
        workLine(Invert)
        return
    if len(stck)==3:
        generateExpr(stck[0])
        generateExpr(stck[2])
        Cond = stck[1]
        Invert = invertCond(Cond)
        workLine(Invert)
        return
    print("ERROR! invert condition %s  %s line=%d" % (stck,Expr,lineNum))
        
def invertCond(Cond):
    if Cond == '<': return '>='
    if Cond == '>': return '=<'
    if Cond == '==': return '!='
    if Cond == '!=': return '=='
    if Cond == '>=': return '<'
    if Cond == '==': return '>'
    print('ERROR! invertCond got "%s" line=%d' % (Cond,lineNum))
    return Cond

def generateExpr(Expr):

    wrds = openSpaces(Expr)
    
    if len(wrds)==1:
        if wrds[0] == 'pc':
            addOpcode('pc')
            return 'none'
        if wrds[0] == 'global_time':
            addOpcode('global_time')
            return 'none'
        if wrds[0] == 'read_pins':
            addOpcode('read_pins')
            return 'none'
        if wrds[0] == '>>': 
            addOpcode('shiftr')
            return 'none'
        if wrds[0] == '<<': 
            addOpcode('shiftl')
            return 'none'
        if wrds[0] == '+':
            addOpcode('add')
            return 'none'
        if wrds[0] == '-':
            addOpcode('sub')
            return 'none'

        if wrds[0] == '==':
            addOpcode('condition 0')
            return '<'
        if wrds[0] == '!=':
            addOpcode('condition 1')
            return '<'
        if wrds[0] == '<':
            addOpcode('condition 2')
            return '>'
        if wrds[0] == '>':
            addOpcode('condition 3')
            return '>'
        if wrds[0] in ['<=','=<']:
            addOpcode('condition 4')
            return '>'
        if wrds[0] == '>=':
            addOpcode('condition 5')
            return '>'

        if isInt(wrds[0]):
            Int = evalx(wrds[0])
            if (Int<16):
                addOpcode('loadi %s' % Int)
                return 'none'
            elif (Int<256):
                addOpcode('loadi8 %s' % Int)
                return 'none'
            else:
                addOpcode('loadi16 %s' % Int)
                return 'none'
        if wrds[0] in Vars:
            addOpcode('load %s' % wrds[0])
            return 'none'
        if wrds[0] in Labels:
            addOpcode('loadi16 ++%s' % wrds[0])
            return 'none'
    if '(' in wrds: 
        stck = nest_parentheses(wrds)
#        print("stck",stck)
        if (len(stck)==1)and(type(stck) is list):
            stck = stck[0]
        if len(stck) == 3:
            generateExpr(stck[0])
            generateExpr(stck[2])
            workLine(stck[1])
            return stck[1]
        elif len(stck) == 2:
            generateExpr(stck[1])
            workLine(stck[0])
            return stck[0]
        logs.log_error('generateExprStck %s %s failed' % (stck,Expr))
    if len(wrds) == 3:
        Op = wrds[1]
        generateExpr(wrds[0])
        if Op in ['<<','>>']:
            return workLine('%s %s' % (Op,wrds[2]))
        else:
            generateExpr(wrds[2])
            return workLine(Op)
    if len(wrds) == 2:
        generateExpr(wrds[1])
        return workLine(wrds[0])

    logs.log_error('generateExpr  %s failed (%s)' % (Expr,wrds))
    return 'none'

def isInt(Expr):
    if not (type(Expr) is str): return False
    if Expr[0] in '0123456789': return True
    return False

def nest_parentheses(tokens):
    result = []
    stack = [result]

    for token in tokens:
        if token == "(":
            sublist = []
            stack[-1].append(sublist)
            stack.append(sublist)
        elif token == ")":
            if len(stack) == 1:
                raise ValueError("Unmatched closing parenthesis")
            stack.pop()
        else:
            stack[-1].append(token)

    if len(stack) != 1:
        raise ValueError("Unmatched opening parenthesis %s" % (str(stack)))

    return result
def parseCurses(wrds):
    stack = []
    current = []
    for wrd in wrds:
        if (wrd=='('):
            if current!=[]: stack.append(current[:])
            current = []
        elif (wrd==')'):
            if (stack==[]):
                Was = []
            else:
                Was = stack.pop(-1)
            Was += current[:]
        else:
            current.append(wrd)
    return current




def evalx(Expr):
    X =  eval(Expr,Defines)
    return X

def addOpcode(Code):
    Opcodes.append(Code)
    Listing.append(Code)

def cleanComments(Lines):
    for ind,line in enumerate(Lines):
        if '#' in line: 
            line = line[0:line.index('#')]
            Lines[ind] = line

def getLabels(Lines):
    for ind,line in enumerate(Lines):
        ww = line.split()
        if (len(ww)>1) and (ww[1] == ':'):
            Labels[ww[0]] = ind
        elif (len(ww)>1) and (ww[0] == 'thread'):
            Labels[ww[1]] = ind
    
def getVars(Lines):
    List = []
    for line in Lines:
        ww = line.split()
        if (len(ww)>=3)and (ww[0] == 'var'):
            Var = ww[1]
            Wid = int(ww[2])
            List.append((Wid,Var))
    List.sort()
    Run = 0
    Pos = 0
    for (Wid,Var) in List:
        Widcode = widCode(Wid)
        Skip = Run % Wid
        if (Skip!=0):
            Pos += (Wid-Skip)
            Run += (Wid-Skip)

        Off = Pos >> Widcode
        Addr = (Off<<3) + Widcode
        Vars[Var] = (Wid,Addr)
        Listing.append('var %s wid=%d addr=%03x pos=%d run=%d off=%d\n' % (Var,Wid,Addr,Pos,Run,Off))
        addOpcode('var %s %s' % (Var,Wid))

        Pos  += Wid
        Run += Wid


def widCode(Wid):
    Codes = {1:0,2:1,4:2,8:3,16:4}
    return Codes[Wid]

main()

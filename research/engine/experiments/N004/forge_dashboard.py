"""FORGE spectator: observed events only; no engine search or result authority."""
import json
import re
import sys
import threading
import time
from collections import deque
from pathlib import Path

N0 = 'LOBE-N004-N0'
PREFIX = 'LOBE-N004-'
START = re.compile(r'Started game (\d+) of \d+ \(([^()]+) vs ([^()]+)\)')
FINISH = re.compile(r'Finished game (\d+) \(([^()]+) vs ([^()]+)\):\s*(1/2-1/2|1-0|0-1)')
TRACE = re.compile(r'<\s*([^<>]+?)\s*>.*?\b(LOBE-N004-[A-Z0-9]+)\s+(<---|--->)\s+(.*)$')


def short(name):
    return name.removeprefix(PREFIX)


def clock(ms):
    return '--' if ms is None else f'{ms/1000:.1f}s'


def terminal_vt(stream):
    if not stream.isatty(): return False
    if sys.platform != 'win32': return True
    try:
        import ctypes
        k = ctypes.windll.kernel32
        k.GetStdHandle.restype = ctypes.c_void_p
        h = k.GetStdHandle(-11)
        mode = ctypes.c_uint()
        return bool(k.GetConsoleMode(ctypes.c_void_p(h), ctypes.byref(mode)) and
                    k.SetConsoleMode(ctypes.c_void_p(h), mode.value | 4))
    except Exception:
        return False


class Pair:
    def __init__(self, task, folder):
        self.variant = task['variant']; self.round = task['round']
        self.root = task['opening'].split()[:4]
        self.folder = Path(folder); self.trace = self.folder/'uci.log'
        self.offset = 0; self.partial = b''; self.searches = {}
        self.thread_colors = {}; self.color_threads = {}; self.invalid = set()
        self.games = {c:dict(state='Preparing',move=None,eval=None,depth=None,
                            wtime=None,btime=None,move_number=None,age=None)
                      for c in ('W','B')}

    def color(self, white, black):
        if (white,black)==(self.variant,N0): return 'W'
        if (white,black)==(N0,self.variant): return 'B'
        return None

    def manager(self,line):
        for pat,state in ((START,'Playing'),(FINISH,'Reported')):
            m=pat.search(line)
            if m:
                c=self.color(m[2],m[3]);
                if c is None: return None
                g=self.games[c]; g['state']=state
                if state=='Reported': g['result']=m[4]
                return f'{short(self.variant)} R{self.round:02d} {c}: '+(m[4]+' (awaiting validation)' if state=='Reported' else 'started')
        return None

    def invalidate(self,c):
        self.invalid.add(c)
        g=self.games[c]
        for k in ('move','eval','depth','wtime','btime','move_number','age'):g[k]=None

    def trace_line(self,line):
        m=TRACE.search(line)
        if not m:return
        tid,name,direction,msg=m.groups(); k=(tid,name)
        if name not in (self.variant,N0):return
        if direction=='<---' and msg.startswith('position fen '):
            self.searches.pop(k,None)
            p=msg.split(); fen=p[2:8]
            if len(fen)!=6 or fen[:4]!=self.root:return
            moves=p[9:] if len(p)>8 and p[8]=='moves' else []
            if len(p)>8 and p[8]!='moves':return
            if not all(re.fullmatch(r'[a-h][1-8][a-h][1-8][qrbn]?',x) for x in moves):return
            try: full=int(fen[5])
            except ValueError:return
            white=(fen[1]=='w') != bool(len(moves)%2)
            c='W' if white==(name==self.variant) else 'B'
            old=self.thread_colors.get(tid); other=self.color_threads.get(c)
            if (old is not None and old!=c) or (other is not None and other!=tid):
                self.invalidate(c)
                if old:self.invalidate(old)
                return
            self.thread_colors[tid]=c;self.color_threads[c]=tid
            if c in self.invalid:return
            self.searches[k]=dict(color=c,number=full+(len(moves)+(fen[1]=='b'))//2,white=white,go=False,info=None)
            return
        q=self.searches.get(k)
        if q is None or q['color'] in self.invalid:return
        g=self.games[q['color']]
        if g['state'] in ('Reported','Accepted','Failed'):return
        if direction=='<---' and msg.startswith('go '):
            w=re.search(r'\bwtime (\d+)\b',msg); b=re.search(r'\bbtime (\d+)\b',msg)
            if not w or not b:return
            q['go']=True;q['info']=None
            g.update(state='Playing',wtime=int(w[1]),btime=int(b[1]),age=time.monotonic())
        elif direction=='--->' and q['go']:
            if msg.startswith('info ') and 'lowerbound' not in msg and 'upperbound' not in msg:
                d=re.search(r'\bdepth (\d+)\b',msg); s=re.search(r'\bscore (cp|mate) (-?\d+)\b',msg); pv=re.search(r'\bpv (\S+)',msg)
                if d and s and pv:q['info']=(int(d[1]),s[1],int(s[2]),pv[1])
            elif msg.startswith('bestmove '):
                move=msg.split()[1];q['go']=False
                if not re.fullmatch(r'[a-h][1-8][a-h][1-8][qrbn]?',move):return
                g.update(move=move,move_number=q['number'],eval=None,depth=None,age=time.monotonic())
                if q['info'] and q['info'][3]==move:
                    d,kind,value,_=q['info']; value*=1 if name==self.variant else -1
                    g.update(depth=d,eval=f'{value/100:+.2f}' if kind=='cp' else f'M{value:+d}')

    def poll(self):
        try:
            with self.trace.open('rb') as f:
                f.seek(self.offset); block=f.read(262144);self.offset=f.tell()
        except OSError:return
        parts=(self.partial+block).split(b'\n');self.partial=parts.pop()
        if len(self.partial)>65536:self.partial=b''
        for line in parts:self.trace_line(line.decode('utf8',errors='replace'))


class Dashboard:
    def __init__(self,folder,workers,report,trace=True,stream=None):
        self.folder=Path(folder);self.workers=workers;self.report=report;self.trace=trace
        self.stream=stream or sys.stdout;self.vt=terminal_vt(self.stream)
        self.lock=threading.RLock();self.stop=threading.Event();self.pairs={};self.events=deque(maxlen=5)
        self.start=time.monotonic();self.thread=None;self.error=None

    def __enter__(self):
        self.thread=threading.Thread(target=self.loop,daemon=True);self.thread.start();return self

    def __exit__(self,*_):
        self.stop.set();self.thread.join()
        try:self.render()
        except Exception as e:self.error=str(e)
        return False

    def add(self,task,folder):
        with self.lock:self.pairs[(task['round'],task['variant'])]=Pair(task,folder)

    def line(self,task,line):
        with self.lock:
            p=self.pairs.get((task['round'],task['variant']))
            if p:
                e=p.manager(line)
                if e:self.events.append(e)

    def failed(self,task,error):
        with self.lock:
            self.pairs.pop((task['round'],task['variant']),None)
            self.events.append(f"FAILED {short(task['variant'])} R{task['round']:02d}: {str(error)[:100]}")

    def accepted(self,task,games,report):
        with self.lock:
            self.pairs.pop((task['round'],task['variant']),None);self.report=report
            for g in games:
                result={1:'WIN',.5:'DRAW',0:'LOSS'}[g['points']]
                self.events.append(f"{short(task['variant'])} R{task['round']:02d} {'W' if g['white'] else 'B'} {result} ({g['plies']} plies; {g['cause']})")

    def snapshot(self):
        with self.lock:
            rows=[]
            for p in self.pairs.values():
                if self.trace:p.poll()
                for c,g in p.games.items():
                    row=dict(g,variant=short(p.variant),round=p.round,color=c)
                    row['age']=None if g['age'] is None else round(time.monotonic()-g['age'],1)
                    rows.append(row)
            return dict(elapsed=round(time.monotonic()-self.start,1),workers=self.workers,games=rows,report=self.report,events=list(self.events),trace=self.trace)

    def render(self):
        s=self.snapshot(); r=s['report']; active=sum(g['state']=='Playing' for g in s['games'])
        lines=[f"THE FORGE | {r['completed_games']}/{r['planned_games']} accepted | {active}/{self.workers} playing | {s['elapsed']:.0f}s",'='*78,
               'ENGINE       RND SIDE STATE       MOVE       EVAL     D   W/B at go   Age']
        for g in s['games']:
            move=f"{g['move_number']}:{g['move']}" if g['move'] else '--'
            state=g['state'] if g['state']!='Reported' else g.get('result','?')+' pending'
            lines.append(f"{g['variant']:12} {g['round']:02d}  {g['color']}   {state:11} {move:10} {str(g['eval'] or '--'):8} {str(g['depth'] or '--'):3} {clock(g['wtime'])}/{clock(g['btime'])} {str(g['age'])+'s' if g['age'] is not None else '--'}")
        if not s['games']:lines.append('No active pair; scheduling or checkpointing.')
        lines+=['-'*78,'STANDINGS (accepted pairs only)        W/D/L       SCORE      Elo*']
        for v,x in r['variants'].items():
            score='--' if x['score'] is None else f"{x['score']:.1%}"
            elo='--' if x['descriptive_elo'] is None else f"{x['descriptive_elo']:+.1f}"
            lines.append(f"{short(v):13} {x['games']:2}/40                {x['wins']:2}/{x['draws']:2}/{x['losses']:2}     {score:>7}   {elo:>7}")
        lines+=['-'*78,'RECENT EVENTS',*s['events'],'UCI: last announced bestmove; eval challenger POV; clocks at last go.',
                'Unavailable/ambiguous telemetry = --. *Descriptive Elo only.',
                'Ctrl+C / STOP: drain active pairs. Raw logs saved separately.']
        try:
            tmp=self.folder/'live.json.tmp';tmp.write_text(json.dumps(s,allow_nan=False),encoding='utf8');tmp.replace(self.folder/'live.json')
        except OSError as e:self.error=str(e)
        if self.error:lines.append('Dashboard file warning: '+self.error)
        self.stream.write(('\x1b[2J\x1b[H' if self.vt else '\n')+'\n'.join(lines)+'\n');self.stream.flush()

    def loop(self):
        while not self.stop.is_set():
            try:self.render()
            except Exception as e:self.error=str(e)
            self.stop.wait(1 if self.vt else 10)

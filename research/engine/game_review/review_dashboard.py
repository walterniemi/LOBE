"""Offline FORGE spectator; reviews are not live matches."""
import json
import re
import sys
import threading
import time
from collections import Counter, deque
from pathlib import Path

POSITION = re.compile(r'^([^|]+?)\s*\| position (\d+)/(\d+) \| (.+?) D(\d+) \|')
GREAT = re.compile(r'^([^|]+?)\s*\| GREAT VERIFY ply (\d+) \| (.+?) D(\d+)')


def short(s):return s.removeprefix('LOBE-N004-')


class ReviewDashboard:
    def __init__(self,out,jobs,completed,workers,terminal_vt,stream=None):
        self.out=Path(out);self.jobs=jobs;self.completed=dict(completed);self.workers=workers
        self.stream=stream or sys.stdout;self.vt=terminal_vt(self.stream)
        self.active={};self.events=deque(maxlen=5);self.lock=threading.RLock()
        self.stop=threading.Event();self.start=time.monotonic();self.thread=None;self.log=None;self.error=None

    def __enter__(self):
        self.log=(self.out/'review-console.log').open('a',encoding='utf8')
        self.thread=threading.Thread(target=self.loop,daemon=True);self.thread.start();return self

    def __exit__(self,*_):
        self.stop.set();self.thread.join()
        try:self.render()
        except Exception as e:self.error=str(e)
        finally:self.log.close()
        return False

    def launch(self,j):
        with self.lock:
            self.active[j['id']]=dict(game=j['id'],variant=short(j['variant']),round=j['round'],color=j['color'],result=j['result'],points=j['points'],plies=j['plies'],stage='Loading',position=None,depth=None,status=None)

    def record(self,line):
        line=str(line)
        with self.lock:
            if self.log is not None:self.log.write(line+'\n');self.log.flush()
            m=POSITION.search(line)
            if m and m[1] in self.active:
                self.active[m[1]].update(stage='Position',position=int(m[2]),depth=int(m[5]),status=m[4]);return
            m=GREAT.search(line)
            if m and m[1] in self.active:
                self.active[m[1]].update(stage='Great check',position=int(m[2]),depth=int(m[4]),status=m[3])

    def finish(self,j,result=None,error=None):
        with self.lock:
            self.active.pop(j['id'],None)
            if result is not None:
                self.completed[j['id']]=result
                event=f"{j['id']} | {'REVIEWED' if result['complete'] else 'CHECKPOINT'} {result['positions']}/{result['total']} positions"
            else:event=f"{j['id']} | FAILED: {str(error)[:100]}"
            self.events.append(event)
            if self.log is not None:self.log.write(event+'\n');self.log.flush()

    def snapshot(self):
        with self.lock:
            variants={}
            for j in self.jobs:
                row=variants.setdefault(j['variant'],dict(games=0,wins=0,draws=0,losses=0,points=0,reviewed=0,ratings=[],accuracy=[]))
                row['games']+=1;row['points']+=j['points'];row[{1:'wins',.5:'draws',0:'losses'}[j['points']]]+=1
                r=self.completed.get(j['id'],{})
                if r.get('complete'):
                    row['reviewed']+=1
                    gr=r.get('game_rating') or {};p=gr.get(j['color']) or {};opp=gr.get('black' if j['color']=='white' else 'white') or {}
                    if p.get('rating') is not None and opp.get('rating') is not None:row['ratings'].append(p['rating']-opp['rating'])
                    if p.get('accuracy') is not None and opp.get('accuracy') is not None:row['accuracy'].append(p['accuracy']-opp['accuracy'])
            for row in variants.values():
                row['score']=row['points']/row['games'];row['rating_delta']=sum(row['ratings'])/len(row['ratings']) if row['ratings'] else None
                row['accuracy_delta']=sum(row['accuracy'])/len(row['accuracy']) if row['accuracy'] else None
                row['rated_games']=len(row.pop('ratings'));row.pop('accuracy')
            return dict(mode='offline review; no games playing',elapsed=round(time.monotonic()-self.start,1),workers=self.workers,accepted_games=len(self.jobs),reviewed=sum(bool(r.get('complete')) for r in self.completed.values()),checkpointed_positions=sum(r.get('positions',0) for r in self.completed.values()),active=[dict(x) for x in self.active.values()],variants=variants,events=list(self.events))

    def render(self):
        s=self.snapshot();lines=[f"THE FORGE | OFFLINE REVIEW | {s['reviewed']}/{s['accepted_games']} games reviewed | {len(s['active'])}/{self.workers} active | {s['elapsed']:.0f}s",'='*78,'No chess games are being played. Reviewing previously accepted games.','ENGINE       RND SIDE GAME RESULT  REVIEW STAGE       POSITION  DEPTH']
        for r in s['active']:
            result={1:'WIN',.5:'DRAW',0:'LOSS'}[r['points']]
            pos='--' if r['position'] is None else f"{r['position']}/{r['plies']}"
            lines.append(f"{r['variant']:12} {r['round']:02d}  {r['color'][0].upper()}    {result:11} {r['stage']:18} {pos:9} {r['depth'] or '--'}")
        if not s['active']:lines.append('No active review job; loading, checkpointing or finished.')
        lines+=['-'*78,'ORIGINAL MATCH RESULTS                   W/D/L     SCORE    REVIEWED  Rating delta']
        for v,r in s['variants'].items():
            delta='--' if r['rating_delta'] is None else f"{r['rating_delta']:+.1f} ({r['rated_games']} games)"
            lines.append(f"{short(v):13} {r['games']:2} games               {r['wins']:2}/{r['draws']:2}/{r['losses']:2}    {r['score']:6.1%}   {r['reviewed']:2}/{r['games']:2}    {delta}")
        lines+=['-'*78,'RECENT REVIEW EVENTS',*s['events'],f"Checkpointed positions: {s['checkpointed_positions']:,} | Rating delta is descriptive, not Elo.",'Ctrl+C: stop admissions and checkpoint. Raw evaluator logs: review-console.log']
        try:
            tmp=self.out/'review-live.json.tmp';tmp.write_text(json.dumps(s,allow_nan=False),encoding='utf8');tmp.replace(self.out/'review-live.json')
        except OSError as e:self.error=str(e)
        if self.error:lines.append('Dashboard warning: '+self.error)
        self.stream.write(('\x1b[2J\x1b[H' if self.vt else '\n')+'\n'.join(lines)+'\n');self.stream.flush()

    def loop(self):
        while not self.stop.is_set():
            try:self.render()
            except Exception as e:self.error=str(e)
            self.stop.wait(1 if self.vt else 10)

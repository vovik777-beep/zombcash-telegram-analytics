from pathlib import Path
import sqlite3
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
import io, csv

DB=Path(__file__).resolve().parent/"analytics.sqlite3"
app=FastAPI(title="ZombieCash Telegram Analytics",version="1.0.0")

def connect():
    if not DB.exists(): raise HTTPException(503,"No analytics database yet. Run collect.ps1 first.")
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

@app.get("/health")
def health(): return {"status":"ok","database_exists":DB.exists()}

@app.get("/summary")
def summary():
    c=connect()
    try:
        row=c.execute("SELECT COUNT(*) count,COALESCE(SUM(views),0) views,COALESCE(SUM(forwards),0) forwards,COALESCE(SUM(reactions),0) reactions,MAX(collected_at) last_collection FROM posts").fetchone()
        return dict(row)
    finally: c.close()

@app.get("/posts")
def posts(limit:int=100,offset:int=0):
    limit=max(1,min(limit,500)); offset=max(0,offset); c=connect()
    try: return [dict(r) for r in c.execute("SELECT * FROM posts ORDER BY date_utc DESC LIMIT ? OFFSET ?",(limit,offset))]
    finally: c.close()

@app.get("/post/{message_id}/history")
def history(message_id:int):
    c=connect()
    try:
        rows=c.execute("SELECT collected_at,views,forwards,reactions,graph_json FROM snapshots WHERE message_id=? ORDER BY collected_at",(message_id,)).fetchall()
        return [dict(r) for r in rows]
    finally: c.close()

@app.get("/export.csv")
def export():
    c=connect()
    try:
        rows=c.execute("SELECT message_id,date_utc,text,url,views,forwards,reactions,media_type,collected_at FROM posts ORDER BY date_utc DESC").fetchall()
        out=io.StringIO(); w=csv.writer(out); w.writerow(rows[0].keys() if rows else ["message_id","date_utc","text","url","views","forwards","reactions","media_type","collected_at"])
        w.writerows([tuple(r) for r in rows]); out.seek(0)
        return StreamingResponse(iter([out.getvalue()]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=posts_export.csv"})
    finally: c.close()

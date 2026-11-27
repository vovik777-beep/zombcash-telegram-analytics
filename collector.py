import os, asyncio, json, csv, sqlite3, argparse, logging
from datetime import datetime, timezone, timedelta
from pathlib import Path
from dotenv import load_dotenv
from telethon import TelegramClient, functions
from telethon.errors import FloodWaitError

ROOT=Path(__file__).resolve().parent
load_dotenv(ROOT/".env")
API_ID=int(os.getenv("TG_API_ID","0") or 0)
API_HASH=os.getenv("TG_API_HASH","")
CHANNEL=os.getenv("TG_CHANNEL","@ZOMBCASH")
SESSION=str(ROOT/"telegram_user_session")
DB=str(ROOT/"analytics.sqlite3")
logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
 handlers=[logging.FileHandler(ROOT/"collector.log",encoding="utf-8"),logging.StreamHandler()])
log=logging.getLogger("zombcash-telegram-analytics")

def database():
    c=sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS posts(
      message_id INTEGER PRIMARY KEY,date_utc TEXT,text TEXT,url TEXT,views INTEGER,
      forwards INTEGER,reactions INTEGER,media_type TEXT,collected_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS snapshots(
      id INTEGER PRIMARY KEY AUTOINCREMENT,message_id INTEGER,collected_at TEXT,
      views INTEGER,forwards INTEGER,reactions INTEGER,graph_json TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS channel_snapshots(
      id INTEGER PRIMARY KEY AUTOINCREMENT,collected_at TEXT,followers INTEGER,stats_json TEXT)""")
    c.commit()
    return c

def reaction_count(msg):
    reactions=getattr(msg,"reactions",None)
    return sum(int(x.count or 0) for x in reactions.results) if reactions else 0

def serialize(obj):
    try: return json.dumps(obj.to_dict(),ensure_ascii=False,default=str)
    except Exception: return json.dumps(str(obj),ensure_ascii=False)

async def collect(days=30,limit=80,since=None,graphs=False):
    if not API_ID or not API_HASH:
        raise RuntimeError("TG_API_ID and TG_API_HASH must be set in .env")
    client=TelegramClient(SESSION,API_ID,API_HASH)
    await client.start()
    conn=database()
    try:
        channel=await client.get_entity(CHANNEL)
        now=datetime.now(timezone.utc).isoformat()
        cutoff=datetime.fromisoformat(since.replace("Z","+00:00")) if since else datetime.now(timezone.utc)-timedelta(days=days)
        count=0
        async for msg in client.iter_messages(channel,limit=limit):
            if not msg.date: continue
            date=msg.date.astimezone(timezone.utc)
            if date<cutoff: break
            if not msg.message and not msg.media: continue
            views=int(msg.views or 0); forwards=int(msg.forwards or 0); reactions=reaction_count(msg)
            link=f"https://t.me/{CHANNEL.lstrip('@')}/{msg.id}" if CHANNEL.startswith("@") else ""
            media=type(msg.media).__name__ if msg.media else ""
            conn.execute("""INSERT INTO posts VALUES(?,?,?,?,?,?,?,?,?)
             ON CONFLICT(message_id) DO UPDATE SET date_utc=excluded.date_utc,text=excluded.text,
             url=excluded.url,views=excluded.views,forwards=excluded.forwards,reactions=excluded.reactions,
             media_type=excluded.media_type,collected_at=excluded.collected_at""",
             (msg.id,date.isoformat(),msg.message or "",link,views,forwards,reactions,media,now))
            graph=None
            if graphs:
                try: graph=serialize(await client.get_stats(channel,message=msg))
                except Exception as exc: graph=json.dumps({"unavailable":str(exc)})
            conn.execute("INSERT INTO snapshots(message_id,collected_at,views,forwards,reactions,graph_json) VALUES(?,?,?,?,?,?)",
                         (msg.id,now,views,forwards,reactions,graph))
            count+=1
        try:
            stats=await client.get_stats(channel)
            full=await client(functions.channels.GetFullChannelRequest(channel))
            followers=getattr(full.full_chat,"participants_count",None)
            conn.execute("INSERT INTO channel_snapshots(collected_at,followers,stats_json) VALUES(?,?,?)",
                         (now,followers,serialize(stats)))
        except Exception as exc: log.info("Channel-level statistics unavailable: %s",exc)
        conn.commit()
        log.info("Collected %s messages from %s",count,CHANNEL)
        return count
    finally:
        conn.close()
        await client.disconnect()

def export_csv():
    c=database()
    rows=c.execute("SELECT message_id,date_utc,text,url,views,forwards,reactions,media_type,collected_at FROM posts ORDER BY date_utc DESC").fetchall()
    out=ROOT/"posts_export.csv"
    with out.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f); w.writerow(["message_id","date_utc","text","url","views","forwards","reactions","media_type","collected_at"]); w.writerows(rows)
    c.close()
    print(f"Exported {len(rows)} rows to {out}")

async def main():
    p=argparse.ArgumentParser(description="Read-only Telegram analytics collector")
    p.add_argument("--days",type=int,default=30); p.add_argument("--limit",type=int,default=80)
    p.add_argument("--since"); p.add_argument("--graphs",action="store_true"); p.add_argument("--export",action="store_true")
    a=p.parse_args()
    if a.export: export_csv()
    else: await collect(a.days,a.limit,a.since,a.graphs)

if __name__=="__main__":
    try: asyncio.run(main())
    except KeyboardInterrupt: pass

"""Credential-free deterministic exchange fixture for the production paper workflow."""
from datetime import datetime,timedelta
from pathlib import Path
import tempfile
import pandas as pd
from app.paper_desk import PaperDesk
from app.paper_rules import IST, policy


def snapshot(now,ask=65,bid=64.95,healthy=True):
    t=now.replace(hour=9,minute=15,second=0)
    close=[24000,24012,24020,24033,24042,24055,24066]
    frame=pd.DataFrame(dict(open=close,high=[x+4 for x in close],low=[x-4 for x in close],close=close),
                       index=pd.date_range(t,periods=7,freq="3min"))
    return dict(frame=frame,healthy=healthy,quotes={
        "256265":dict(last=24066,stamp=now.isoformat()),
        "100":dict(last=ask,bid=bid,ask=ask,bid_qty=650,ask_qty=650,stamp=now.isoformat(),
                   symbol="SIM-NIFTY-24050-CE",side="CE",lot=65,tick=.05,strike=24050,
                   expiry="2026-12-29")})


def replay(folder):
    def start():
        return PaperDesk(folder/"replay.db",folder,policy())
    desk=start()
    now=datetime(2026,12,28,9,36,tzinfo=IST)
    desk.step(now-timedelta(minutes=66),{})
    desk.step(now,snapshot(now))
    desk.step(now,snapshot(now))
    assert len(desk.active("PENDING"))==1
    now+=timedelta(seconds=2)
    desk.step(now,snapshot(now))
    desk=start()
    assert len(desk.active("OPEN"))==1
    now+=timedelta(seconds=2)
    desk.step(now,snapshot(now,110,109.95))
    assert desk.closed()[0]["net"]>0
    for offset in (0,1):
        post=now.replace(hour=15,minute=40)+timedelta(days=offset)
        desk.step(post,{})
        desk.step(post,{})
    return desk.status()


if __name__=="__main__":
    folder=Path(tempfile.mkdtemp(prefix="paper-replay-"))
    result=replay(folder)
    print(folder,[a["code"] for a in result["alerts"]],result["closed"][0]["net"])

from datetime import datetime, timedelta, timezone
from typing import Optional
import os, secrets
import jwt
from pwdlib import PasswordHash
from fastapi import FastAPI, Depends, HTTPException, Response, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import create_engine, String, Boolean, DateTime, ForeignKey, Text, Integer, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session

DATABASE_URL=os.getenv("DATABASE_URL","sqlite:///./socialytea.db")
connect_args={"check_same_thread":False} if DATABASE_URL.startswith("sqlite") else {}
engine=create_engine(DATABASE_URL,pool_pre_ping=True,connect_args=connect_args)
SessionLocal=sessionmaker(bind=engine,autoflush=False,expire_on_commit=False)
SECRET=os.getenv("JWT_SECRET")
if not SECRET and os.getenv("ENVIRONMENT")=="production": raise RuntimeError("JWT_SECRET is required in production")
SECRET=SECRET or "dev-only-change-this-secret"
ALGORITHM="HS256"; password_hash=PasswordHash.recommended()
app=FastAPI(title="Socialytea API",version="0.1.0")
app.add_middleware(CORSMiddleware,allow_origins=os.getenv("CORS_ORIGINS","http://localhost:5173").split(","),allow_credentials=True,allow_methods=["GET","POST","PATCH","DELETE"],allow_headers=["Content-Type","X-CSRF-Token"])
class Base(DeclarativeBase): pass
class User(Base):
    __tablename__="users"
    id:Mapped[int]=mapped_column(primary_key=True)
    email:Mapped[str]=mapped_column(String(320),unique=True,index=True)
    username:Mapped[str]=mapped_column(String(32),unique=True,index=True)
    display_name:Mapped[str]=mapped_column(String(80))
    password_hash:Mapped[str]=mapped_column(String(255))
    bio:Mapped[str]=mapped_column(String(300),default="")
    is_owner:Mapped[bool]=mapped_column(Boolean,default=False)
    is_admin:Mapped[bool]=mapped_column(Boolean,default=False)
    is_banned:Mapped[bool]=mapped_column(Boolean,default=False)
    invited_by:Mapped[Optional[int]]=mapped_column(ForeignKey("users.id"),nullable=True,index=True)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class Invite(Base):
    __tablename__="invites"
    id:Mapped[int]=mapped_column(primary_key=True)
    code:Mapped[str]=mapped_column(String(32),unique=True,index=True)
    created_by:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
    used_by:Mapped[Optional[int]]=mapped_column(ForeignKey("users.id"),nullable=True)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
    used_at:Mapped[Optional[datetime]]=mapped_column(DateTime(timezone=True),nullable=True)
class Post(Base):
    __tablename__="posts"
    id:Mapped[int]=mapped_column(primary_key=True)
    author_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
    body:Mapped[str]=mapped_column(Text)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now(),index=True)
    removed:Mapped[bool]=mapped_column(Boolean,default=False)
class Follow(Base):
    __tablename__="follows"
    __table_args__=(UniqueConstraint("follower_id","following_id"),)
    id:Mapped[int]=mapped_column(primary_key=True)
    follower_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
    following_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
class Like(Base):
    __tablename__="likes"
    __table_args__=(UniqueConstraint("user_id","post_id"),)
    id:Mapped[int]=mapped_column(primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey("users.id"))
    post_id:Mapped[int]=mapped_column(ForeignKey("posts.id"),index=True)
class Comment(Base):
    __tablename__="comments"
    id:Mapped[int]=mapped_column(primary_key=True)
    post_id:Mapped[int]=mapped_column(ForeignKey("posts.id"),index=True)
    author_id:Mapped[int]=mapped_column(ForeignKey("users.id"))
    body:Mapped[str]=mapped_column(String(1000))
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
class Message(Base):
    __tablename__="messages"
    id:Mapped[int]=mapped_column(primary_key=True)
    sender_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
    recipient_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
    body:Mapped[str]=mapped_column(String(4000))
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now(),index=True)
class Report(Base):
    __tablename__="reports"
    id:Mapped[int]=mapped_column(primary_key=True)
    reporter_id:Mapped[int]=mapped_column(ForeignKey("users.id"))
    post_id:Mapped[Optional[int]]=mapped_column(ForeignKey("posts.id"),nullable=True)
    reason:Mapped[str]=mapped_column(String(500))
    status:Mapped[str]=mapped_column(String(20),default="open")
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now())
Base.metadata.create_all(engine)
def db():
    s=SessionLocal()
    try: yield s
    finally: s.close()
def token_for(u):
    return jwt.encode({"sub":str(u.id),"exp":datetime.now(timezone.utc)+timedelta(hours=12)},SECRET,algorithm=ALGORITHM)
def current_user(request:Request,db:Session=Depends(db),creds:HTTPAuthorizationCredentials|None=Depends(HTTPBearer(auto_error=False))):
    raw=creds.credentials if creds else request.cookies.get("access_token")
    if not raw: raise HTTPException(401,"Authentication required")
    try: uid=int(jwt.decode(raw,SECRET,algorithms=[ALGORITHM])["sub"])
    except Exception: raise HTTPException(401,"Invalid or expired session")
    u=db.get(User,uid)
    if not u or u.is_banned: raise HTTPException(401,"Account unavailable")
    return u
def owner(u=Depends(current_user)):
    if not u.is_owner: raise HTTPException(404,"Not found")
    return u
def public_user(u): return {"id":u.id,"username":u.username,"display_name":u.display_name,"bio":u.bio,"is_owner":u.is_owner}
def post_json(p,db,viewer):
    author=db.get(User,p.author_id)
    return {"id":p.id,"body":p.body,"created_at":p.created_at.isoformat(),"author":public_user(author),"likes":db.query(Like).filter_by(post_id=p.id).count(),"comments":db.query(Comment).filter_by(post_id=p.id).count(),"liked":db.query(Like).filter_by(post_id=p.id,user_id=viewer.id).first() is not None}
class RegisterIn(BaseModel):
    email:EmailStr; username:str=Field(min_length=3,max_length=32,pattern=r"^[a-zA-Z0-9_]+$")
    display_name:str=Field(min_length=1,max_length=80); password:str=Field(min_length=12,max_length=128); invite_code:str
class LoginIn(BaseModel): email:EmailStr; password:str
class PostIn(BaseModel): body:str=Field(min_length=1,max_length=5000)
class MessageIn(BaseModel): recipient_id:int; body:str=Field(min_length=1,max_length=4000)
class InviteIn(BaseModel): pass
@app.get("/health")
def health(): return {"status":"ok"}
@app.post("/auth/register")
def register(data:RegisterIn,response:Response,db:Session=Depends(db)):
    invite=db.query(Invite).filter_by(code=data.invite_code,used_by=None).with_for_update().first()
    if not invite: raise HTTPException(400,"A valid, unused invitation is required")
    if db.query(User).filter((User.email==data.email.lower())|(User.username==data.username.lower())).first(): raise HTTPException(409,"Email or username already registered")
    u=User(email=data.email.lower(),username=data.username.lower(),display_name=data.display_name,password_hash=password_hash.hash(data.password),invited_by=invite.created_by)
    db.add(u); db.flush(); invite.used_by=u.id; invite.used_at=datetime.now(timezone.utc); db.commit()
    response.set_cookie("access_token",token_for(u),httponly=True,secure=os.getenv("COOKIE_SECURE","false").lower()=="true",samesite="lax",max_age=43200)
    return {"user":public_user(u),"csrf_token":""}
@app.post("/auth/login")
def login(data:LoginIn,response:Response,db:Session=Depends(db)):
    u=db.query(User).filter_by(email=data.email.lower()).first()
    if not u or not password_hash.verify(data.password,u.password_hash) or u.is_banned: raise HTTPException(401,"Invalid email or password")
    response.set_cookie("access_token",token_for(u),httponly=True,secure=os.getenv("COOKIE_SECURE","false").lower()=="true",samesite="lax",max_age=43200)
    return {"user":public_user(u)}
@app.post("/auth/logout")
def logout(response:Response): response.delete_cookie("access_token"); return {"ok":True}
@app.get("/auth/me")
def me(u=Depends(current_user)): return public_user(u)
@app.post("/owner/invites")
def create_invite(u=Depends(owner),db:Session=Depends(db)):
    code=secrets.token_urlsafe(9)
    db.add(Invite(code=code,created_by=u.id)); db.commit()
    return {"code":code,"url":f"{os.getenv('PUBLIC_APP_URL','http://localhost:5173')}/register?invite={code}"}
@app.get("/invites/mine")
def my_invites(u=Depends(current_user),db:Session=Depends(db)):
    rows=db.query(Invite).filter_by(created_by=u.id).order_by(Invite.id.desc()).all()
    return [{"code":x.code,"used":x.used_by is not None,"created_at":x.created_at.isoformat()} for x in rows]
@app.post("/posts")
def create_post(data:PostIn,u=Depends(current_user),db:Session=Depends(db)):
    p=Post(author_id=u.id,body=data.body.strip())
    db.add(p); db.commit(); db.refresh(p); return post_json(p,db,u)
@app.get("/feed")
def feed(u=Depends(current_user),db:Session=Depends(db),limit:int=Field(default=40,ge=1,le=100)):
    followed=[x.following_id for x in db.query(Follow).filter_by(follower_id=u.id).all()]
    posts=db.query(Post).join(User,User.id==Post.author_id).filter(Post.removed.is_(False),User.is_banned.is_(False)).order_by(Post.created_at.desc()).limit(250).all()
    now=datetime.now(timezone.utc)
    def score(p):
        age=max(0,(now-p.created_at.replace(tzinfo=timezone.utc) if p.created_at.tzinfo is None else now-p.created_at).total_seconds()/3600)
        likes=db.query(Like).filter_by(post_id=p.id).count(); comments=db.query(Comment).filter_by(post_id=p.id).count()
        relation=5 if p.author_id==u.id else (3 if p.author_id in followed else 0)
        affinity=db.query(Like).join(Post,Like.post_id==Post.id).filter(Like.user_id==u.id,Post.author_id==p.author_id).count()
        return relation*2 + min(likes,100)*0.25 + min(comments,50)*0.6 + min(affinity,10)*0.8 + max(0,24-age)*0.5
    posts.sort(key=score,reverse=True)
    # Diversity cap: no more than 2 consecutive posts from the same author.
    out=[]; streak={}
    for p in posts:
        if streak.get(p.author_id,0)>=2: continue
        out.append(post_json(p,db,u)); streak[p.author_id]=streak.get(p.author_id,0)+1
        if len(out)>=limit: break
    return out
@app.post("/posts/{post_id}/like")
def like(post_id:int,u=Depends(current_user),db:Session=Depends(db)):
    p=db.get(Post,post_id)
    if not p or p.removed: raise HTTPException(404,"Post not found")
    row=db.query(Like).filter_by(user_id=u.id,post_id=post_id).first()
    if row: db.delete(row); liked=False
    else: db.add(Like(user_id=u.id,post_id=post_id)); liked=True
    db.commit(); return {"liked":liked}
@app.post("/posts/{post_id}/comments")
def comment(post_id:int,data:PostIn,u=Depends(current_user),db:Session=Depends(db)):
    if not db.get(Post,post_id): raise HTTPException(404,"Post not found")
    c=Comment(post_id=post_id,author_id=u.id,body=data.body[:1000]); db.add(c); db.commit(); return {"ok":True}
@app.post("/users/{user_id}/follow")
def follow(user_id:int,u=Depends(current_user),db:Session=Depends(db)):
    if user_id==u.id or not db.get(User,user_id): raise HTTPException(400,"Invalid user")
    row=db.query(Follow).filter_by(follower_id=u.id,following_id=user_id).first()
    if row: db.delete(row); following=False
    else: db.add(Follow(follower_id=u.id,following_id=user_id)); following=True
    db.commit(); return {"following":following}
@app.get("/users/{username}")
def profile(username:str,u=Depends(current_user),db:Session=Depends(db)):
    target=db.query(User).filter_by(username=username.lower(),is_banned=False).first()
    if not target: raise HTTPException(404,"User not found")
    posts=db.query(Post).filter_by(author_id=target.id,removed=False).order_by(Post.created_at.desc()).limit(30).all()
    return {"user":public_user(target),"followers":db.query(Follow).filter_by(following_id=target.id).count(),"following":db.query(Follow).filter_by(follower_id=target.id).count(),"posts":[post_json(p,db,u) for p in posts]}
@app.post("/messages")
def send_message(data:MessageIn,u=Depends(current_user),db:Session=Depends(db)):
    if data.recipient_id==u.id or not db.get(User,data.recipient_id): raise HTTPException(400,"Invalid recipient")
    m=Message(sender_id=u.id,recipient_id=data.recipient_id,body=data.body); db.add(m); db.commit(); db.refresh(m)
    return {"id":m.id,"sender_id":m.sender_id,"recipient_id":m.recipient_id,"body":m.body,"created_at":m.created_at.isoformat()}
@app.get("/messages/{other_user_id}")
def conversation(other_user_id:int,u=Depends(current_user),db:Session=Depends(db)):
    rows=db.query(Message).filter(((Message.sender_id==u.id)&(Message.recipient_id==other_user_id))|((Message.sender_id==other_user_id)&(Message.recipient_id==u.id))).order_by(Message.created_at.desc()).limit(100).all()
    return [{"id":m.id,"sender_id":m.sender_id,"recipient_id":m.recipient_id,"body":m.body,"created_at":m.created_at.isoformat()} for m in reversed(rows)]
@app.post("/reports")
def report(data:dict,u=Depends(current_user),db:Session=Depends(db)):
    reason=str(data.get("reason","")).strip()[:500]; post_id=data.get("post_id")
    if not reason: raise HTTPException(400,"Reason required")
    db.add(Report(reporter_id=u.id,post_id=post_id,reason=reason)); db.commit(); return {"ok":True}
@app.get("/owner/overview")
def owner_overview(u=Depends(owner),db:Session=Depends(db)):
    return {"users":db.query(User).count(),"posts":db.query(Post).filter_by(removed=False).count(),"invites":db.query(Invite).count(),"conversions":db.query(Invite).filter(Invite.used_by.is_not(None)).count(),"open_reports":db.query(Report).filter_by(status="open").count()}
@app.get("/owner/graph")
def owner_graph(u=Depends(owner),db:Session=Depends(db)):
    users=db.query(User).all()
    nodes=[{"id":x.id,"label":x.username,"owner":x.is_owner} for x in users]
    edges=[{"source":x.invited_by,"target":x.id} for x in users if x.invited_by]
    return {"nodes":nodes,"edges":edges}
@app.get("/owner/leaderboard")
def owner_leaderboard(u=Depends(owner),db:Session=Depends(db)):
    result=[]
    for x in db.query(User).all():
        sent=db.query(Invite).filter_by(created_by=x.id).count(); converted=db.query(Invite).filter(Invite.created_by==x.id,Invite.used_by.is_not(None)).count()
        invited=[r[0] for r in db.query(Invite.used_by).filter(Invite.created_by==x.id,Invite.used_by.is_not(None)).all()]
        activity=db.query(Post).filter(Post.author_id.in_(invited)).count() if invited else 0
        result.append({"user":x.username,"invites":sent,"conversions":converted,"invited_posts":activity,"score":round(converted*2+activity*0.5,2)})
    return sorted(result,key=lambda x:x["score"],reverse=True)[:25]
@app.get("/owner/reports")
def owner_reports(u=Depends(owner),db:Session=Depends(db)):
    return [{"id":r.id,"reporter":db.get(User,r.reporter_id).username,"post_id":r.post_id,"reason":r.reason,"status":r.status} for r in db.query(Report).order_by(Report.id.desc()).limit(100)]
@app.post("/owner/users/{user_id}/ban")
def ban_user(user_id:int,u=Depends(owner),db:Session=Depends(db)):
    target=db.get(User,user_id)
    if not target or target.is_owner: raise HTTPException(404,"User not found")
    target.is_banned=True; db.commit(); return {"ok":True}
@app.post("/owner/posts/{post_id}/remove")
def remove_post(post_id:int,u=Depends(owner),db:Session=Depends(db)):
    p=db.get(Post,post_id)
    if not p: raise HTTPException(404,"Post not found")
    p.removed=True; db.commit(); return {"ok":True}
@app.on_event("startup")
def bootstrap_owner():
    email=os.getenv("OWNER_EMAIL","").lower()
    if not email: return
    with SessionLocal() as s:
        user=s.query(User).filter_by(email=email).first()
        if user: user.is_owner=True; s.commit()

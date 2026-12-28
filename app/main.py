import csv, hashlib, hmac, io, os, secrets, time
from fastapi import FastAPI, Depends, HTTPException, UploadFile, Header, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .db import Base, engine, Session, User, Invoice
from .extract import extract, FIELDS
from .validate import validate

SECRET = (os.getenv("SECRET_KEY") or secrets.token_hex(32)).encode()
Base.metadata.create_all(engine)
app = FastAPI(title="GST Invoice Extractor")

def db():
    with Session() as s: yield s

class Login(BaseModel):
    email: str = Field(pattern=r"^\S+@\S+\.\S+$", max_length=200)
    password: str = Field(min_length=8, max_length=128)

def hashed(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + "$" + hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 600_000).hex()

def sign(msg): return hmac.new(SECRET, msg.encode(), "sha256").hexdigest()

def token(uid):
    msg = f"{uid}.{int(time.time()) + 86400}"
    return {"token": f"{msg}.{sign(msg)}"}

def user_id(authorization: str = Header("")):
    try:
        uid, exp, sig = authorization.removeprefix("Bearer ").split(".")
        if hmac.compare_digest(sig.encode(), sign(f"{uid}.{exp}").encode()) and int(exp) > time.time():
            return int(uid)
    except ValueError: pass
    raise HTTPException(401, "Please sign in again")

@app.post("/api/register")
def register(body: Login, s=Depends(db)):
    email = body.email.lower()
    if s.query(User).filter_by(email=email).first(): raise HTTPException(409, "Email already registered")
    u = User(email=email, password=hashed(body.password)); s.add(u); s.commit()
    return token(u.id)

@app.post("/api/login")
def login(body: Login, s=Depends(db)):
    u = s.query(User).filter_by(email=body.email.lower()).first()
    if not u or not hmac.compare_digest(hashed(body.password, u.password.split("$")[0]), u.password):
        raise HTTPException(401, "Wrong email or password")
    return token(u.id)

def key(d): return (d.get("gstin", "").strip().upper(), d.get("invoice_no", "").strip().upper())

def out(i, s):
    issues = validate(i.data)
    others = s.query(Invoice).filter(Invoice.user_id == i.user_id, Invoice.id != i.id)
    if all(key(i.data)) and any(key(o.data) == key(i.data) for o in others):
        issues.append({"field": "invoice_no", "message": "Possible duplicate: same GSTIN and invoice number already saved"})
    return {"id": i.id, "filename": i.filename, "data": i.data, "issues": issues}

def owned(s, iid, uid):
    i = s.get(Invoice, iid)
    if not i or i.user_id != uid: raise HTTPException(404, "Invoice not found")
    return i

@app.post("/api/invoices")
def upload(file: UploadFile, uid=Depends(user_id), s=Depends(db)):
    name = file.filename or ""
    if not name.lower().endswith((".pdf", ".png", ".jpg", ".jpeg")): raise HTTPException(400, "Upload a PDF, PNG or JPG")
    blob = file.file.read(8_000_001)
    if len(blob) > 8_000_000: raise HTTPException(413, "File is larger than 8 MB")
    try: data = extract(blob, name)
    except Exception as e:
        print("Extraction failed:", e)
        raise HTTPException(422, "Could not read this file. Try a clearer copy")
    i = Invoice(user_id=uid, filename=name[:300], data=data, original=data); s.add(i); s.commit()
    return out(i, s)

@app.get("/api/invoices")
def listing(uid=Depends(user_id), s=Depends(db)):
    return [out(i, s) for i in s.query(Invoice).filter_by(user_id=uid).order_by(Invoice.id.desc())]

@app.put("/api/invoices/{iid}")
def save(iid: int, data: dict, uid=Depends(user_id), s=Depends(db)):
    i = owned(s, iid, uid)
    items = data.get("items", [])
    if not isinstance(items, list) or not all(isinstance(x, dict) for x in items): raise HTTPException(400, "Bad items")
    i.data = {**{f: str(data.get(f, "")) for f in FIELDS}, "items": items, "method": i.data.get("method")}
    s.commit()
    return out(i, s)

@app.delete("/api/invoices/{iid}")
def delete(iid: int, uid=Depends(user_id), s=Depends(db)):
    s.delete(owned(s, iid, uid)); s.commit()
    return {"ok": True}

def safe(v):  # stop spreadsheet formula injection
    v = str(v)
    return "'" + v if v.startswith(("=", "+", "-", "@", "\t", "\r")) else v

@app.get("/api/export.csv")
def export(uid=Depends(user_id), s=Depends(db)):
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(FIELDS + ["items", "issues"])
    for i in s.query(Invoice).filter_by(user_id=uid):
        items = "; ".join(f"{x.get('name')} x{x.get('qty')} = {x.get('amount')}" for x in i.data.get("items", []))
        w.writerow([safe(i.data.get(f, "")) for f in FIELDS] + [safe(items), len(out(i, s)["issues"])])
    return Response(buf.getvalue(), media_type="text/csv")

app.mount("/", StaticFiles(directory="static", html=True))

import os
import base64
import binascii
import html
import re
from datetime import timedelta

from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, Field
from exchangelib import (
    Credentials,
    Account,
    Message,
    Mailbox,
    Configuration,
    DELEGATE,
    HTMLBody,
    FileAttachment,
    EWSDateTime,
    UTC,
)
from exchangelib.errors import UnauthorizedError, ErrorNonExistentMailbox

app = FastAPI(title="Mail Service (EWS - Exchange hosteado, no Microsoft 365)")

EWS_SERVER = os.environ.get("EWS_SERVER", "mail.example.invalid")
MAX_ATTACHMENT_BYTES = 25 * 1024 * 1024                                                    

security = HTTPBasic()


class Attachment(BaseModel):
    filename: str
    contentBase64: str


class SendMailRequest(BaseModel):
    to: list[str]
    subject: str
    bodyHtml: str
                                                                                       
    attachments: list[Attachment] | None = None
    cc: list[str] | None = None


class ReadMailRequest(BaseModel):
    fromAddress: str | None = None
    subjectContains: str | None = None
    sinceHours: int = Field(default=24, ge=1, le=720)
    unreadOnly: bool = False
    limit: int = Field(default=25, ge=1, le=200)
    bodyMaxChars: int = Field(default=4000, ge=100, le=50000)


def _to_text(body) -> str:
    """El buzon corre Exchange 2010 SP3, que no expone 'text_body' (ese campo
    solo existe desde Exchange 2013). Se pide 'body' y se aplana aca."""
    if body is None:
        return ""
    s = str(body)
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    s = re.sub(r"(?i)<br\s*/?>", "\n", s)
    s = re.sub(r"(?i)</(p|div|tr|h[1-6]|li)>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t\xa0]+", " ", s)
    s = re.sub(r"\n[ \t]*", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def _account(creds: HTTPBasicCredentials) -> Account:
    """Conecta directo contra el servidor conocido. Sin autodiscover: contra este
    proveedor solo agrega un timeout largo y termina fallando igual."""
    exch_creds = Credentials(username=creds.username, password=creds.password)
    config = Configuration(server=EWS_SERVER, credentials=exch_creds)
    return Account(
        primary_smtp_address=creds.username,
        config=config,
        autodiscover=False,
        access_type=DELEGATE,
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/send-mail")
def send_mail(req: SendMailRequest, creds: HTTPBasicCredentials = Depends(security)):
    if not req.to:
        raise HTTPException(status_code=400, detail="'to' no puede estar vacio")

                                                                                 
                                                                      
    decoded: list[tuple[str, bytes]] = []
    total = 0
    for a in req.attachments or []:
        try:
            content = base64.b64decode(a.contentBase64, validate=True)
        except (binascii.Error, ValueError) as e:
            raise HTTPException(
                status_code=400,
                detail=f"adjunto '{a.filename}': contentBase64 invalido ({e})",
            )
        if not content:
            raise HTTPException(
                status_code=400, detail=f"adjunto '{a.filename}': contenido vacio"
            )
        total += len(content)
        decoded.append((a.filename, content))

    if total > MAX_ATTACHMENT_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"adjuntos suman {total} bytes, maximo {MAX_ATTACHMENT_BYTES}",
        )

    try:
        account = _account(creds)
        cc = [a.strip() for a in (req.cc or []) if a and a.strip()]
        m = Message(
            account=account,
            subject=req.subject,
            body=HTMLBody(req.bodyHtml),
            to_recipients=[Mailbox(email_address=addr.strip()) for addr in req.to],
            cc_recipients=[Mailbox(email_address=a) for a in cc] or None,
        )
        if decoded:
                                                                                        
                                                                                        
                                                                                  
            m.folder = account.drafts
            m.save()
            for filename, content in decoded:
                m.attach(FileAttachment(name=filename, content=content))
            m.send(save_copy=True, copy_to_folder=account.sent)
        else:
            m.send()
    except UnauthorizedError:
        raise HTTPException(status_code=401, detail="Credenciales EWS rechazadas")
    except ErrorNonExistentMailbox as e:
        raise HTTPException(status_code=404, detail=f"Buzon no encontrado: {e}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"{type(e).__name__}: {e}")

    return {
        "status": "sent",
        "to": req.to,
        "cc": cc,
        "attachments": [f for f, _ in decoded],
        "attachmentBytes": total,
    }


@app.post("/read-mail")
def read_mail(req: ReadMailRequest, creds: HTTPBasicCredentials = Depends(security)):
    """Lee la bandeja de entrada SIN marcar nada como leido. El control de
    duplicados lo lleva quien consume este endpoint, por messageId."""
    try:
        account = _account(creds)
        since = EWSDateTime.now(tz=UTC) - timedelta(hours=req.sinceHours)

        qs = account.inbox.filter(datetime_received__gt=since)
        if req.unreadOnly:
            qs = qs.filter(is_read=False)

        qs = qs.only(
            "message_id", "subject", "sender", "datetime_received", "is_read", "body"
        ).order_by("-datetime_received")

                                                                          
                                                                             
                                                                             
                                                             
        want_from = (req.fromAddress or "").strip().lower()
        want_subj = (req.subjectContains or "").strip().lower()

        out = []
        for item in qs:
            if len(out) >= req.limit:
                break
            sender_addr = ""
            sender_name = ""
            if item.sender is not None:
                sender_addr = (item.sender.email_address or "").lower()
                sender_name = item.sender.name or ""
            subject = item.subject or ""

            if want_from and want_from not in sender_addr:
                continue
            if want_subj and want_subj not in subject.lower():
                continue

            body = _to_text(item.body)
            out.append(
                {
                    "messageId": item.message_id,
                    "sender": sender_addr,
                    "senderName": sender_name,
                    "subject": subject,
                    "received": item.datetime_received.isoformat()
                    if item.datetime_received
                    else None,
                    "isRead": item.is_read,
                    "bodyText": body[: req.bodyMaxChars],
                    "bodyTruncated": len(body) > req.bodyMaxChars,
                }
            )
    except UnauthorizedError:
        raise HTTPException(status_code=401, detail="Credenciales EWS rechazadas")
    except ErrorNonExistentMailbox as e:
        raise HTTPException(status_code=404, detail=f"Buzon no encontrado: {e}")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"{type(e).__name__}: {e}")

    return {"count": len(out), "messages": out}

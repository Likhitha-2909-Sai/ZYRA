import logging
import re
import smtplib
import socket
from typing import List, Tuple

import httpx

logger = logging.getLogger(__name__)

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9.\-]+\.[A-Za-z]{2,24}$")

DISPOSABLE_DOMAINS = {
    "mailinator.com",
    "tempmail.com",
    "temp-mail.org",
    "10minutemail.com",
    "10minutemail.net",
    "yopmail.com",
    "guerrillamail.com",
    "guerrillamail.org",
    "trashmail.com",
    "sharklasers.com",
    "getnada.com",
    "maildrop.cc",
    "dispostable.com",
    "fakeinbox.com",
    "throwawaymail.com",
    "mintemail.com",
    "emailondeck.com",
    "mohmal.com",
    "example.com",
    "example.org",
    "example.net",
    "test.com",
    "invalid",
    "localhost",
}

PUBLIC_DOMAINS = {
    "gmail.com",
    "googlemail.com",
    "yahoo.com",
    "yahoo.in",
    "outlook.com",
    "hotmail.com",
    "live.com",
    "icloud.com",
    "protonmail.com",
    "proton.me",
    "rediffmail.com",
    "aol.com",
}

DUMMY_LOCAL_PARTS = {
    "abc",
    "abcd",
    "abcde",
    "abcdef",
    "xyz",
    "test",
    "test1",
    "test123",
    "testing",
    "fake",
    "fakeemail",
    "dummy",
    "demo",
    "sample",
    "example",
    "asdf",
    "asdfgh",
    "qwerty",
    "user",
    "username",
    "admin123",
    "none",
    "null",
    "noone",
    "nobody",
    "noreply",
    "temp",
    "123",
    "1234",
    "12345",
    "123456",
    "1234567",
}


def _resolve_mx_hosts(domain: str) -> List[str]:
    """Queries live DNS-over-HTTPS for MX mail exchanger records of `domain`."""
    endpoints = [
        f"https://dns.google/resolve?name={domain}&type=MX",
        f"https://cloudflare-dns.com/dns-query?name={domain}&type=MX",
    ]
    for url in endpoints:
        try:
            with httpx.Client(timeout=4.0) as client:
                resp = client.get(url, headers={"Accept": "application/dns-json"})
                if resp.status_code != 200:
                    continue
                data = resp.json()
                status_code = data.get("Status")
                if status_code == 3:  # NXDOMAIN
                    return []
                answers = data.get("Answer") or []
                mx_hosts: List[Tuple[int, str]] = []
                for ans in answers:
                    if ans.get("type") == 15 and ans.get("data"):
                        parts = str(ans["data"]).split()
                        if len(parts) == 2:
                            prio = int(parts[0])
                            host = parts[1].rstrip(".")
                            if host and host != ".":
                                mx_hosts.append((prio, host))
                        elif parts:
                            host = parts[-1].rstrip(".")
                            if host and host != ".":
                                mx_hosts.append((10, host))
                mx_hosts.sort(key=lambda x: x[0])
                if mx_hosts:
                    return [h for _, h in mx_hosts]
                return []
        except Exception as exc:
            logger.debug("DNS MX lookup attempt failed on %s: %s", url, exc)
            continue
    return []


def _smtp_mailbox_probe(email: str, mx_host: str) -> Tuple[bool, str]:
    """
    Best-effort live SMTP RCPT TO handshake against primary MX host.
    Returns (is_rejected_definitively, reason).
    If port 25 is blocked by ISP/network, returns (False, '').
    """
    try:
        server = smtplib.SMTP(host=mx_host, port=25, timeout=3.5)
        try:
            server.ehlo_or_helo_if_needed()
            code_mail, _ = server.mail("verify@zyra-analytics.local")
            if code_mail >= 400:
                return False, ""
            code_rcpt, msg_rcpt = server.rcpt(email)
            msg_text = msg_rcpt.decode("utf-8", errors="ignore") if isinstance(msg_rcpt, bytes) else str(msg_rcpt)
            if code_rcpt in {550, 551, 552, 553, 554}:
                return True, f"Mail server rejected mailbox '{email}': {msg_text[:140]}"
            return False, ""
        finally:
            try:
                server.quit()
            except Exception:
                pass
    except (OSError, smtplib.SMTPException, socket.timeout):
        # Port 25 outbound blocked or transient timeout — rely on DNS MX + inbox verification link
        return False, ""


def validate_real_email(email: str, check_mx: bool = True, check_smtp: bool = True) -> str:
    """
    Validates that `email` belongs to a real existing mail server in the world
    and is not a dummy/disposable address like abc@gmail.com or user@fake123.xyz.
    Returns normalized lowercase email or raises ValueError.
    """
    clean = (email or "").strip().lower()
    if not clean or not EMAIL_REGEX.fullmatch(clean):
        raise ValueError("Please enter a valid email address format.")

    local_part, domain = clean.split("@", 1)

    if domain in DISPOSABLE_DOMAINS or domain.endswith(".invalid") or domain.endswith(".local"):
        raise ValueError(f"Disposable or non-public email domain '{domain}' is not allowed. Please use a real email address.")

    base_local = re.sub(r"[^a-z0-9]", "", local_part.split("+", 1)[0])
    if domain in PUBLIC_DOMAINS:
        if base_local in DUMMY_LOCAL_PARTS or len(set(base_local)) <= 1 or len(base_local) < 4:
            raise ValueError(
                f"Placeholder or dummy email '{clean}' cannot be registered. Please enter your real active email address."
            )

    if not check_mx:
        return clean

    mx_hosts = _resolve_mx_hosts(domain)
    if not mx_hosts:
        raise ValueError(
            f"The email domain '{domain}' does not exist or has no active mail servers (MX records) in global DNS."
        )

    if check_smtp and mx_hosts:
        rejected, reason = _smtp_mailbox_probe(clean, mx_hosts[0])
        if rejected:
            raise ValueError(reason)

    return clean

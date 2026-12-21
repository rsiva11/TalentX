"""Local stdio MCP email server; never expose this transport over HTTP."""
from email.message import EmailMessage

import aiosmtplib
from mcp.server.fastmcp import FastMCP

from app.core.config import get_settings

mcp = FastMCP("TalentX Email")


@mcp.tool()
async def send_candidate_verification_code(email: str, otp: str) -> str:
    """Send a candidate OTP through configured SMTP from a trusted local MCP client."""
    settings = get_settings()
    if not settings.mcp_enabled or not settings.mcp_email_enabled:
        raise RuntimeError("MCP email is not enabled")
    password = settings.smtp_password.get_secret_value() if settings.smtp_password else ""
    if not all((settings.smtp_username, password, settings.smtp_from_email)):
        raise RuntimeError("SMTP email credentials are not configured")
    if len(otp) != settings.otp_length or not otp.isascii() or not otp.isdigit():
        raise ValueError("Invalid OTP format")

    message = EmailMessage()
    message["Subject"] = "TalentX - Verify your candidate email"
    message["From"] = settings.smtp_from_email
    message["To"] = email
    message.set_content(
        f"Your TalentX verification code is: {otp}\n"
        f"This code expires in {settings.otp_expire_minutes} minutes.\n"
        "Do not share this code. If you did not sign up, ignore this email.\n"
    )

    smtp = aiosmtplib.SMTP(
        hostname=settings.smtp_host,
        port=settings.smtp_port,
        start_tls=settings.smtp_use_tls,
        timeout=20,
    )
    async with smtp:
        await smtp.login(settings.smtp_username, password)
        await smtp.send_message(message)
    return "sent"


if __name__ == "__main__":
    mcp.run(transport="stdio")

import asyncio
import ctypes
import os
import re
import sys
import webbrowser
from datetime import datetime
from typing import Optional, Tuple
from urllib.parse import quote
import httpx
from fastapi import APIRouter, BackgroundTasks, File, Form, Query, UploadFile
from app.core.config import settings
from app.core.errors import AppException
from app.core.logging import logger
from app.models.schemas import SOSResponse

router = APIRouter(prefix="/api", tags=["Family SOS Alert"])


def sanitize_phone_digits(phone: str) -> str:
    """Extracts numeric digits from a phone string (preserving country code)."""
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) < 7 or len(digits) > 15:
        raise AppException(
            message="Please provide a valid WhatsApp phone number with country code (7 to 15 digits).",
            code="INVALID_PHONE",
            status_code=400,
        )
    return digits


def build_sos_message(
    contact_name: str,
    summary: str,
    location_url: Optional[str],
    lang: str = "en",
    location_note: Optional[str] = None,
) -> str:
    """Formats a clear WhatsApp alert message with location and scene summary."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    clean_name = (contact_name or "").strip() or ("परिवार" if lang == "hi" else "Family")
    clean_summary = (summary or "").strip() or (
        "आस-पास की जानकारी उपलब्ध नहीं है।" if lang == "hi" else "No recent scene scan available."
    )

    if lang == "hi":
        loc_prefix = f"📍 {location_note}: " if location_note else "📍 लाइव लोकेशन: "
        lines = [
            "🆘 *साथी आपातकालीन अलर्ट*",
            f"{clean_name}, मुझे आपकी मदद की ज़रूरत हो सकती है।",
            f"🕒 समय: {timestamp}",
            f"👁️ आस-पास की स्थिति: {clean_summary}",
            f"{loc_prefix}{location_url}" if location_url else "📍 लोकेशन उपलब्ध नहीं है।",
        ]
        return "\n".join(lines)

    loc_prefix = f"📍 {location_note}: " if location_note else "📍 Live Location: "
    lines = [
        "🆘 *SAATHI EMERGENCY ALERT*",
        f"Hi {clean_name}, I may need assistance.",
        f"🕒 Time: {timestamp}",
        f"👁️ Surroundings: {clean_summary}",
        f"{loc_prefix}{location_url}" if location_url else "📍 GPS Location unavailable.",
    ]
    return "\n".join(lines)


async def _get_approximate_ip_location() -> Tuple[Optional[float], Optional[float], Optional[str]]:
    """
    Falls back to approximate network/IP geolocation when browser GPS is unavailable
    (e.g., indoor desktops or Windows Location Services disabled).
    """
    try:
        async with httpx.AsyncClient(timeout=2.5) as client:
            resp = await client.get("http://ip-api.com/json/?fields=status,lat,lon,city,regionName")
            if resp.status_code == 200:
                data = resp.json()
                if data.get("status") == "success" and data.get("lat") is not None and data.get("lon") is not None:
                    area = ", ".join(p for p in (data.get("city"), data.get("regionName")) if p)
                    return float(data["lat"]), float(data["lon"]), area or None

            resp2 = await client.get("https://ipwho.is/")
            if resp2.status_code == 200:
                data2 = resp2.json()
                if data2.get("success") and data2.get("latitude") is not None and data2.get("longitude") is not None:
                    area2 = ", ".join(p for p in (data2.get("city"), data2.get("region")) if p)
                    return float(data2["latitude"]), float(data2["longitude"]), area2 or None
    except Exception as e:
        logger.debug(f"Approximate IP geolocation fallback failed: {e}")
    return None, None, None


def _has_windows_whatsapp_desktop() -> bool:
    """Checks if the whatsapp:// URI handler (WhatsApp Desktop) is registered on Windows."""
    if sys.platform != "win32":
        return False
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "whatsapp"):
            return True
    except OSError:
        return False


def _focus_whatsapp_and_press_enter(max_wait_sec: float, initial_delay_sec: float) -> bool:
    """
    Waits for the WhatsApp Desktop or WhatsApp Web window to load the pre-filled chat,
    focuses it, and sends the Enter key to dispatch the message automatically.
    """
    if sys.platform != "win32":
        return False

    import time

    time.sleep(initial_delay_sec)
    user32 = ctypes.windll.user32
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def find_whatsapp_hwnd():
        found = []

        def callback(hwnd, _lparam):
            if not user32.IsWindowVisible(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            if "whatsapp" in buf.value.lower():
                found.append(hwnd)
                return False
            return True

        user32.EnumWindows(WNDENUMPROC(callback), 0)
        return found[0] if found else None

    deadline = time.time() + max_wait_sec
    hwnd = None
    while time.time() < deadline:
        hwnd = find_whatsapp_hwnd()
        if hwnd:
            break
        time.sleep(0.5)

    if not hwnd:
        logger.warning("Could not locate an open WhatsApp window to press Enter automatically.")
        return False

    try:
        # Attach thread input so SetForegroundWindow works reliably from background server
        fg_hwnd = user32.GetForegroundWindow()
        fg_tid = user32.GetWindowThreadProcessId(fg_hwnd, None) if fg_hwnd else 0
        target_tid = user32.GetWindowThreadProcessId(hwnd, None)
        curr_tid = ctypes.windll.kernel32.GetCurrentThreadId()

        if fg_tid and fg_tid != curr_tid:
            user32.AttachThreadInput(curr_tid, fg_tid, True)
        if target_tid and target_tid != curr_tid:
            user32.AttachThreadInput(curr_tid, target_tid, True)

        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        user32.SetForegroundWindow(hwnd)
        time.sleep(0.35)

        VK_RETURN = 0x0D
        KEYEVENTF_KEYUP = 0x0002
        user32.keybd_event(VK_RETURN, 0, 0, 0)
        time.sleep(0.05)
        user32.keybd_event(VK_RETURN, 0, KEYEVENTF_KEYUP, 0)

        if fg_tid and fg_tid != curr_tid:
            user32.AttachThreadInput(curr_tid, fg_tid, False)
        if target_tid and target_tid != curr_tid:
            user32.AttachThreadInput(curr_tid, target_tid, False)

        logger.info("Focused WhatsApp window and pressed Enter to send SOS message.")
        return True
    except Exception as e:
        logger.warning(f"Failed to send Enter key to WhatsApp window: {e}")
        return False


async def _launch_and_send_whatsapp(digits: str, alert_text: str) -> None:
    """Opens WhatsApp Desktop (or WhatsApp Web) with the pre-filled alert and presses Enter."""
    encoded = quote(alert_text, safe="")
    use_desktop = _has_windows_whatsapp_desktop()

    try:
        if use_desktop:
            desktop_uri = f"whatsapp://send?phone={digits}&text={encoded}"
            logger.info(f"Opening Windows WhatsApp Desktop for +{digits}...")
            os.startfile(desktop_uri)  # type: ignore[attr-defined]
            await asyncio.to_thread(_focus_whatsapp_and_press_enter, 8.0, 3.5)
        else:
            web_url = f"https://web.whatsapp.com/send?phone={digits}&text={encoded}"
            logger.info(f"Opening WhatsApp Web in browser for +{digits}...")
            webbrowser.open(web_url, new=2)
            await asyncio.to_thread(_focus_whatsapp_and_press_enter, 10.0, 12.0)
    except Exception as e:
        logger.warning(f"WhatsApp auto-launch/send failed: {e}")


@router.post("/sos", response_model=SOSResponse)
async def send_whatsapp_sos(
    background_tasks: BackgroundTasks,
    phone: str = Form(..., description="Family member WhatsApp number with country code"),
    contact_name: str = Form("Family Member", description="Family member name"),
    summary: str = Form("", description="Latest scene/obstacle summary"),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    auto_send: bool = Form(True, description="Automatically open WhatsApp and press Enter to send"),
    lang: str = Query("en", description="Alert message language ('en' or 'hi')"),
    file: Optional[UploadFile] = File(None),
):
    """
    POST /api/sos
    Sends a WhatsApp emergency alert with GPS location and scene context.
    Uses Twilio/CallMeBot if configured; otherwise opens WhatsApp Desktop or
    WhatsApp Web on the host machine and automatically sends the message.
    """
    digits = sanitize_phone_digits(phone)
    in_pytest = bool(os.getenv("PYTEST_CURRENT_TEST"))
    location_note: Optional[str] = None

    if (latitude is None or longitude is None) and not in_pytest:
        ip_lat, ip_lon, area = await _get_approximate_ip_location()
        if ip_lat is not None and ip_lon is not None:
            latitude, longitude = ip_lat, ip_lon
            if lang == "hi":
                location_note = f"अनुमानित लोकेशन ({area})" if area else "अनुमानित लोकेशन"
            else:
                location_note = f"Approximate Location ({area})" if area else "Approximate Location"

    location_url = (
        f"https://maps.google.com/?q={latitude:.6f},{longitude:.6f}"
        if latitude is not None and longitude is not None
        else None
    )
    alert_text = build_sos_message(contact_name, summary, location_url, lang=lang, location_note=location_note)
    whatsapp_url = f"https://wa.me/{digits}?text={quote(alert_text, safe='')}"

    if file is not None:
        await file.read()

    # 1. Optional automated Twilio WhatsApp API
    if settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN and settings.TWILIO_WHATSAPP_FROM:
        try:
            twilio_url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json"
            from_num = (
                settings.TWILIO_WHATSAPP_FROM
                if settings.TWILIO_WHATSAPP_FROM.startswith("whatsapp:")
                else f"whatsapp:{settings.TWILIO_WHATSAPP_FROM}"
            )
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.post(
                    twilio_url,
                    auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN),
                    data={
                        "From": from_num,
                        "To": f"whatsapp:+{digits}",
                        "Body": alert_text,
                    },
                )
            if 200 <= resp.status_code < 300:
                logger.info(f"Automated Twilio WhatsApp SOS sent to +{digits}.")
                return SOSResponse(
                    status="sent",
                    channel="twilio_whatsapp",
                    message=alert_text,
                    whatsapp_url=whatsapp_url,
                    location_url=location_url,
                )
            logger.warning(f"Twilio WhatsApp returned HTTP {resp.status_code}: {resp.text}")
        except Exception as e:
            logger.warning(f"Twilio WhatsApp dispatch failed, falling back: {e}")

    # 2. Optional automated CallMeBot WhatsApp API
    if settings.CALLMEBOT_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(
                    "https://api.callmebot.com/whatsapp.php",
                    params={
                        "phone": f"+{digits}",
                        "text": alert_text,
                        "apikey": settings.CALLMEBOT_API_KEY,
                    },
                )
            if 200 <= resp.status_code < 300:
                logger.info(f"Automated CallMeBot WhatsApp SOS sent to +{digits}.")
                return SOSResponse(
                    status="sent",
                    channel="callmebot_whatsapp",
                    message=alert_text,
                    whatsapp_url=whatsapp_url,
                    location_url=location_url,
                )
            logger.warning(f"CallMeBot WhatsApp returned HTTP {resp.status_code}")
        except Exception as e:
            logger.warning(f"CallMeBot WhatsApp dispatch failed, falling back: {e}")

    # 3. Local Windows WhatsApp Desktop / WhatsApp Web auto-open & auto-send
    in_pytest = bool(os.getenv("PYTEST_CURRENT_TEST")) or os.getenv("DISABLE_WHATSAPP_GUI") == "true"
    if auto_send and sys.platform == "win32" and not in_pytest:
        background_tasks.add_task(_launch_and_send_whatsapp, digits, alert_text)
        return SOSResponse(
            status="sending",
            channel="whatsapp_auto",
            message=alert_text,
            whatsapp_url=whatsapp_url,
            location_url=location_url,
        )

    # 4. Link fallback (non-Windows or testing)
    logger.info(f"Prepared WhatsApp SOS link for +{digits}.")
    return SOSResponse(
        status="ready",
        channel="whatsapp_link",
        message=alert_text,
        whatsapp_url=whatsapp_url,
        location_url=location_url,
    )

"""Admin panel routes for managing users, jobs, applications, and announcements."""

import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, Optional
import urllib.parse

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.concurrency import run_in_threadpool
from fastapi.encoders import jsonable_encoder
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.core.config import settings
from app.core.dependencies import require_role
from app.services.admin_service import AdminService
from app.services.email_service import EmailResult, EmailService, email_test_rate_limiter

logger = logging.getLogger("app.api.admin")

admin_router = APIRouter(
    prefix="/admin",
    tags=["Admin Panel"],
    dependencies=[Depends(require_role("admin"))],
)

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def _is_json_requested(request: Request) -> bool:
    """Detects whether client expects a JSON response."""
    accept = request.headers.get("accept", "").lower()
    content_type = request.headers.get("content-type", "").lower()
    return "application/json" in accept or "application/json" in content_type


async def _extract_payload(request: Request) -> Dict[str, Any]:
    """Safely extracts payload from form or JSON."""
    content_type = request.headers.get("content-type", "").lower()
    if "application/json" in content_type:
        try:
            return await request.json()
        except Exception:
            return {}
    try:
        form = await request.form()
        return dict(form)
    except Exception:
        return {}


# -----------------------------------------------------------------------------
# 1. Dashboard Overview
# -----------------------------------------------------------------------------
@admin_router.get("", response_class=HTMLResponse, summary="Admin Dashboard")
@admin_router.get("/", response_class=HTMLResponse, include_in_schema=False)
async def get_admin_dashboard(
    request: Request,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Renders the admin dashboard with real-time aggregated PostgreSQL statistics."""
    stats = AdminService.get_system_stats()

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder({
                "status": "success",
                "stats": stats,
                "admin": current_admin,
            })
        )

    return templates.TemplateResponse(
        request=request,
        name="admin/dashboard.html",
        context={
            "app_name": settings.APP_NAME,
            "app_title_tr": settings.APP_TITLE_TR,
            "app_description": settings.APP_DESCRIPTION,
            "app_version": settings.APP_VERSION,
            "user": current_admin,
            "csrf_token": current_admin.get("csrf_token"),
            "stats": stats,
        },
    )


# -----------------------------------------------------------------------------
# 2. Users Management
# -----------------------------------------------------------------------------
@admin_router.get("/users", response_class=HTMLResponse, summary="Admin Users List")
async def get_admin_users(
    request: Request,
    search: Optional[str] = Query(None, description="Search by name, email, department"),
    role: Optional[str] = Query(None, description="Filter by role"),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Lists users with search, role filtering, and pagination."""
    result = AdminService.list_users(search=search, role=role, page=page, per_page=per_page)

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder({
                "status": "success",
                **result,
            })
        )

    return templates.TemplateResponse(
        request=request,
        name="admin/users.html",
        context={
            "app_name": settings.APP_NAME,
            "app_title_tr": settings.APP_TITLE_TR,
            "app_description": settings.APP_DESCRIPTION,
            "app_version": settings.APP_VERSION,
            "user": current_admin,
            "csrf_token": current_admin.get("csrf_token"),
            "users": result["users"],
            "total": result["total"],
            "page": result["page"],
            "per_page": result["per_page"],
            "pages": result["pages"],
            "current_role": role,
            "search": search,
        },
    )


@admin_router.post("/users/{user_id}/role", summary="Update User Role")
async def post_update_user_role(
    request: Request,
    user_id: int,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Updates user role with Last Admin Protection guard."""
    data = await _extract_payload(request)
    new_role = data.get("role")
    admin_id = current_admin.get("user_id") or current_admin.get("id")

    try:
        updated = AdminService.update_user_role(
            target_user_id=user_id, new_role=new_role, current_admin_id=admin_id
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder({"status": "success", "message": "Kullanıcı rolü güncellendi.", "user": updated})
        )

    return RedirectResponse(
        url="/admin/users?success=Kullanıcı+rolü+başarıyla+güncellendi.",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@admin_router.post("/users/{user_id}/edit", summary="Update User Details")
async def post_update_user_details(
    request: Request,
    user_id: int,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Updates user details with validation and demotion protection."""
    data = await _extract_payload(request)
    admin_id = current_admin.get("user_id") or current_admin.get("id")

    try:
        updated = AdminService.update_user_details(
            target_user_id=user_id, data=data, current_admin_id=admin_id
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder({"status": "success", "message": "Kullanıcı bilgileri güncellendi.", "user": updated})
        )

    return RedirectResponse(
        url="/admin/users?success=Kullanıcı+bilgileri+başarıyla+güncellendi.",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@admin_router.post("/users/{user_id}/delete", summary="Delete User")
async def post_delete_user(
    request: Request,
    user_id: int,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Deletes user with Self-Deletion and Last Admin Protection guards."""
    admin_id = current_admin.get("user_id") or current_admin.get("id")

    try:
        AdminService.delete_user(target_user_id=user_id, current_admin_id=admin_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder({"status": "success", "message": "Kullanıcı başarıyla silindi."})
        )

    return RedirectResponse(
        url="/admin/users?success=Kullanıcı+başarıyla+silindi.",
        status_code=status.HTTP_303_SEE_OTHER,
    )


# -----------------------------------------------------------------------------
# 3. Job Postings Management
# -----------------------------------------------------------------------------
@admin_router.get("/jobs", response_class=HTMLResponse, summary="Admin Jobs List")
async def get_admin_jobs(
    request: Request,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Lists all job postings with application counts."""
    jobs = AdminService.list_jobs()

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder({"status": "success", "jobs": jobs})
        )

    return templates.TemplateResponse(
        request=request,
        name="admin/jobs.html",
        context={
            "app_name": settings.APP_NAME,
            "app_title_tr": settings.APP_TITLE_TR,
            "app_description": settings.APP_DESCRIPTION,
            "app_version": settings.APP_VERSION,
            "user": current_admin,
            "csrf_token": current_admin.get("csrf_token"),
            "jobs": jobs,
        },
    )


@admin_router.post("/jobs", summary="Create Job Posting")
async def post_create_job(
    request: Request,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Creates a job posting."""
    data = await _extract_payload(request)
    try:
        created = AdminService.create_job(data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder({"status": "success", "message": "İş ilanı oluşturuldu.", "job": created})
        )

    return RedirectResponse(
        url="/admin/jobs?success=İş+ilanı+başarıyla+oluşturuldu.",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@admin_router.post("/jobs/{job_id}/edit", summary="Update Job Posting")
async def post_update_job(
    request: Request,
    job_id: int,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Updates a job posting."""
    data = await _extract_payload(request)
    try:
        updated = AdminService.update_job(job_id, data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder({"status": "success", "message": "İş ilanı güncellendi.", "job": updated})
        )

    return RedirectResponse(
        url="/admin/jobs?success=İş+ilanı+başarıyla+güncellendi.",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@admin_router.post("/jobs/{job_id}/delete", summary="Delete Job Posting")
async def post_delete_job(
    request: Request,
    job_id: int,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Deletes a job posting and its applications."""
    try:
        AdminService.delete_job(job_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder({"status": "success", "message": "İş ilanı silindi."})
        )

    return RedirectResponse(
        url="/admin/jobs?success=İş+ilanı+başarıyla+silindi.",
        status_code=status.HTTP_303_SEE_OTHER,
    )


# -----------------------------------------------------------------------------
# 4. Applications Review & Management
# -----------------------------------------------------------------------------
@admin_router.get("/applications", response_class=HTMLResponse, summary="Admin Applications List")
async def get_admin_applications(
    request: Request,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Lists all candidate applications."""
    applications = AdminService.list_applications()

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder({"status": "success", "applications": applications})
        )

    return templates.TemplateResponse(
        request=request,
        name="admin/applications.html",
        context={
            "app_name": settings.APP_NAME,
            "app_title_tr": settings.APP_TITLE_TR,
            "app_description": settings.APP_DESCRIPTION,
            "app_version": settings.APP_VERSION,
            "user": current_admin,
            "csrf_token": current_admin.get("csrf_token"),
            "applications": applications,
        },
    )


@admin_router.post("/applications/{app_id}/status", summary="Update Application Status")
async def post_update_application_status(
    request: Request,
    app_id: int,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Updates status of a job application."""
    data = await _extract_payload(request)
    new_status = data.get("status")
    try:
        updated = AdminService.update_application_status(app_id, new_status)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder({"status": "success", "message": "Başvuru durumu güncellendi.", "application": updated})
        )

    return RedirectResponse(
        url="/admin/applications?success=Başvuru+durumu+güncellendi.",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@admin_router.post("/applications/{app_id}/delete", summary="Delete Application")
async def post_delete_application(
    request: Request,
    app_id: int,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Deletes an application."""
    try:
        AdminService.delete_application(app_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder({"status": "success", "message": "Başvuru silindi."})
        )

    return RedirectResponse(
        url="/admin/applications?success=Başvuru+silindi.",
        status_code=status.HTTP_303_SEE_OTHER,
    )


# -----------------------------------------------------------------------------
# 5. Announcements Management
# -----------------------------------------------------------------------------
@admin_router.get("/announcements", response_class=HTMLResponse, summary="Admin Announcements List")
async def get_admin_announcements(
    request: Request,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Lists all announcements."""
    announcements = AdminService.list_announcements()

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder({"status": "success", "announcements": announcements})
        )

    return templates.TemplateResponse(
        request=request,
        name="admin/announcements.html",
        context={
            "app_name": settings.APP_NAME,
            "app_title_tr": settings.APP_TITLE_TR,
            "app_description": settings.APP_DESCRIPTION,
            "app_version": settings.APP_VERSION,
            "user": current_admin,
            "csrf_token": current_admin.get("csrf_token"),
            "announcements": announcements,
        },
    )


@admin_router.post("/announcements", summary="Create Announcement")
async def post_create_announcement(
    request: Request,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Creates a new announcement."""
    data = await _extract_payload(request)
    admin_id = current_admin.get("user_id") or current_admin.get("id")
    try:
        created = AdminService.create_announcement(data, admin_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder({"status": "success", "message": "Duyuru yayınlandı.", "announcement": created})
        )

    return RedirectResponse(
        url="/admin/announcements?success=Duyuru+başarıyla+yayınlandı.",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@admin_router.post("/announcements/{ann_id}/edit", summary="Update Announcement")
async def post_update_announcement(
    request: Request,
    ann_id: int,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Updates an announcement."""
    data = await _extract_payload(request)
    try:
        updated = AdminService.update_announcement(ann_id, data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder({"status": "success", "message": "Duyuru güncellendi.", "announcement": updated})
        )

    return RedirectResponse(
        url="/admin/announcements?success=Duyuru+başarıyla+güncellendi.",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@admin_router.post("/announcements/{ann_id}/delete", summary="Delete Announcement")
async def post_delete_announcement(
    request: Request,
    ann_id: int,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Deletes an announcement."""
    try:
        AdminService.delete_announcement(ann_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder({"status": "success", "message": "Duyuru silindi."})
        )

    return RedirectResponse(
        url="/admin/announcements?success=Duyuru+başarıyla+silindi.",
        status_code=status.HTTP_303_SEE_OTHER,
    )


# -----------------------------------------------------------------------------
# 6. Email / SMTP Testing Tool (Admin Only)
# -----------------------------------------------------------------------------
@admin_router.get("/email-test", response_class=HTMLResponse, summary="Admin Email Test Page")
@admin_router.get("/email-test/", response_class=HTMLResponse, include_in_schema=False)
async def get_admin_email_test(
    request: Request,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Displays safe SMTP configuration status and test email form.

    Never sends any email automatically on page load and never exposes SMTP secrets.
    """
    smtp_status = EmailService.get_safe_status()

    if _is_json_requested(request):
        return JSONResponse(
            jsonable_encoder(
                {
                    "status": "success",
                    "smtp_status": smtp_status,
                    "cooldown_seconds": email_test_rate_limiter.cooldown_seconds,
                }
            )
        )

    return templates.TemplateResponse(
        request=request,
        name="admin/email_test.html",
        context={
            "app_name": settings.APP_NAME,
            "app_title_tr": settings.APP_TITLE_TR,
            "app_description": settings.APP_DESCRIPTION,
            "user": current_admin,
            "csrf_token": current_admin.get("csrf_token"),
            "smtp_status": smtp_status,
            "cooldown_seconds": email_test_rate_limiter.cooldown_seconds,
            "recipient_email": "",
            "delivery_result": None,
            "error": None,
            "success": None,
        },
    )


def _get_email_test_overall_timeout() -> float:
    """Returns a bounded wall-clock timeout for admin test email SMTP calls.

    Prevents multi-IP DNS hosts (e.g. Mailtrap Sandbox with 6 A records) from
    multiplying SMTP_TIMEOUT into a 60+ second hang when a port is blocked.
    """
    return float(max(int(settings.SMTP_TIMEOUT), 5) + 5)


@admin_router.post("/email-test", summary="Send Admin Test Email")
@admin_router.post("/email-test/", include_in_schema=False)
async def post_admin_email_test(
    request: Request,
    current_admin: Dict[str, Any] = Depends(require_role("admin")),
):
    """Validates recipient, enforces rate limiting, and sends an SMTP test email."""
    data = await _extract_payload(request)
    raw_recipient = data.get("recipient_email") or data.get("email") or ""
    recipient_email = str(raw_recipient).strip()
    smtp_status = EmailService.get_safe_status()
    is_json = _is_json_requested(request)
    admin_key = current_admin.get("user_id") or current_admin.get("id") or current_admin.get("email") or "admin"

    # Log immediately so incoming POST submissions are visible before SMTP I/O completes
    logger.info(
        "POST /admin/email-test received from admin '%s' (recipient provided: %s)",
        admin_key,
        bool(recipient_email),
    )

    def _render_html(
        *,
        status_code: int = status.HTTP_200_OK,
        delivery_result: Optional[Dict[str, Any]] = None,
        error_msg: Optional[str] = None,
        success_msg: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None,
    ):
        return templates.TemplateResponse(
            request=request,
            name="admin/email_test.html",
            context={
                "app_name": settings.APP_NAME,
                "app_title_tr": settings.APP_TITLE_TR,
                "app_description": settings.APP_DESCRIPTION,
                "user": current_admin,
                "csrf_token": current_admin.get("csrf_token"),
                "smtp_status": smtp_status,
                "cooldown_seconds": email_test_rate_limiter.cooldown_seconds,
                "recipient_email": recipient_email,
                "delivery_result": delivery_result,
                "error": error_msg,
                "success": success_msg,
            },
            status_code=status_code,
            headers=headers,
        )

    # 1. Validate recipient email address before consuming rate-limit quota
    if not EmailService.validate_recipient_email(recipient_email):
        err_msg = "Lütfen geçerli bir alıcı e-posta adresi giriniz."
        if is_json:
            return JSONResponse(
                content={"status": "error", "detail": err_msg, "smtp_status": smtp_status},
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return _render_html(status_code=status.HTTP_400_BAD_REQUEST, error_msg=err_msg)

    # 2. Enforce per-admin rate limit / cooldown protection
    allowed, retry_after = email_test_rate_limiter.check_and_record(admin_key)
    if not allowed:
        err_msg = (
            f"Çok sık test e-postası gönderimi engellendi. "
            f"Lütfen {retry_after} saniye sonra tekrar deneyiniz."
        )
        rate_headers = {"Retry-After": str(retry_after)}
        delivery_info = {
            "state": "rate_limited",
            "success": False,
            "skipped": False,
            "recipient": recipient_email,
            "subject": "Alumni Tracking System - Test Email",
            "retry_after": retry_after,
            "message": err_msg,
        }
        if is_json:
            return JSONResponse(
                content={
                    "status": "error",
                    "detail": err_msg,
                    "retry_after": retry_after,
                    "delivery_result": delivery_info,
                },
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                headers=rate_headers,
            )
        return _render_html(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            delivery_result=delivery_info,
            error_msg=err_msg,
            headers=rate_headers,
        )

    # 3. Trigger clearly identifiable test email off the event loop with a bounded timeout
    triggered_by = current_admin.get("name") or current_admin.get("email") or "Admin"
    overall_timeout = _get_email_test_overall_timeout()
    try:
        result, metadata = await asyncio.wait_for(
            run_in_threadpool(
                EmailService.send_test_email,
                to_email=recipient_email,
                triggered_by=triggered_by,
            ),
            timeout=overall_timeout,
        )
    except asyncio.TimeoutError:
        host_label = smtp_status.get("host") or "SMTP"
        port_label = smtp_status.get("port") or ""
        timeout_err = (
            f"SMTP error communicating with {host_label}:{port_label}: TimeoutError "
            f"(bağlantı {int(overall_timeout)} saniye içinde zaman aşımına uğradı)."
        )
        logger.error(
            "Admin test email timed out for '%s' via %s:%s after %.1fs",
            recipient_email,
            host_label,
            port_label,
            overall_timeout,
        )
        result = EmailResult(
            success=False,
            skipped=False,
            recipient=recipient_email,
            subject="Alumni Tracking System - Test Email",
            error=timeout_err,
        )
        metadata = {
            "test_id": None,
            "sent_at_utc": None,
            "subject": "Alumni Tracking System - Test Email",
            "recipient": recipient_email,
            "is_mailtrap_sandbox": bool(smtp_status.get("is_mailtrap_sandbox")),
        }

    if result.success:
        if metadata.get("is_mailtrap_sandbox"):
            summary_msg = (
                "Test e-postası Mailtrap Sandbox SMTP sunucusuna başarıyla iletildi. "
                "Mesajı gerçek alıcı gelen kutusu yerine Mailtrap kontrol panelindeki Sandbox gelen kutusunda görüntüleyebilirsiniz."
            )
        else:
            summary_msg = "Test e-postası SMTP sunucusuna başarıyla iletildi."
        delivery_info = {
            "state": "sent",
            "success": True,
            "skipped": False,
            "recipient": result.recipient,
            "subject": result.subject,
            "test_id": metadata["test_id"],
            "sent_at_utc": metadata["sent_at_utc"],
            "is_mailtrap_sandbox": metadata["is_mailtrap_sandbox"],
            "message": summary_msg,
            "error": None,
        }
        if is_json:
            return JSONResponse(
                jsonable_encoder(
                    {
                        "status": "success",
                        "message": summary_msg,
                        "delivery_result": delivery_info,
                        "smtp_status": smtp_status,
                    }
                ),
                status_code=status.HTTP_200_OK,
            )
        return _render_html(
            status_code=status.HTTP_200_OK,
            delivery_result=delivery_info,
            success_msg=summary_msg,
        )

    if result.skipped:
        skip_msg = result.error or "SMTP yapılandırması eksik veya devre dışı olduğu için gönderim atlandı."
        delivery_info = {
            "state": "skipped",
            "success": False,
            "skipped": True,
            "recipient": result.recipient,
            "subject": result.subject,
            "test_id": metadata["test_id"],
            "sent_at_utc": metadata["sent_at_utc"],
            "is_mailtrap_sandbox": metadata["is_mailtrap_sandbox"],
            "message": skip_msg,
            "error": result.error,
        }
        if is_json:
            return JSONResponse(
                jsonable_encoder(
                    {
                        "status": "skipped",
                        "message": skip_msg,
                        "delivery_result": delivery_info,
                        "smtp_status": smtp_status,
                    }
                ),
                status_code=status.HTTP_200_OK,
            )
        return _render_html(
            status_code=status.HTTP_200_OK,
            delivery_result=delivery_info,
        )

    fail_msg = result.error or "SMTP sunucusuna bağlanırken bir hata oluştu."
    if (
        "TimeoutError" in fail_msg
        and smtp_status.get("is_mailtrap_sandbox")
        and smtp_status.get("port") == 2525
    ):
        fail_msg = (
            f"{fail_msg} Ağınız veya güvenlik duvarınız 2525 portunu engelliyor olabilir; "
            f".env dosyasında SMTP_PORT=587 (STARTTLS) kullanmayı deneyebilirsiniz."
        )
    delivery_info = {
        "state": "failed",
        "success": False,
        "skipped": False,
        "recipient": result.recipient,
        "subject": result.subject,
        "test_id": metadata["test_id"],
        "sent_at_utc": metadata["sent_at_utc"],
        "is_mailtrap_sandbox": metadata["is_mailtrap_sandbox"],
        "message": fail_msg,
        "error": result.error,
    }
    if is_json:
        return JSONResponse(
            jsonable_encoder(
                {
                    "status": "error",
                    "message": fail_msg,
                    "delivery_result": delivery_info,
                    "smtp_status": smtp_status,
                }
            ),
            status_code=status.HTTP_502_BAD_GATEWAY,
        )
    return _render_html(
        status_code=status.HTTP_200_OK,
        delivery_result=delivery_info,
        error_msg=fail_msg,
    )

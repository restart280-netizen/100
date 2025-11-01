"""Data ingestion endpoints with security features."""
from datetime import datetime
from typing import Dict, Any, Optional

from fastapi import APIRouter, Depends, HTTPException, status, Request, UploadFile, File, Form
from pydantic import BaseModel

from app.security.auth import auth_manager, get_current_user
from app.security.validation import SecureFileUpload, SecurityValidationError
from app.security.audit import audit_logger, AuditEventType
from app.security.antivirus import secure_file_handler, clamav_scanner
from app.security.rate_limiting import ddos_protection

router = APIRouter(prefix="/ingestion", tags=["ingestion"])


class IngestionRequest(BaseModel):
    """Secure ingestion request model."""

    source: str
    content_type: str
    metadata: Optional[Dict[str, Any]] = None


class IngestionResponse(BaseModel):
    """Ingestion response model."""

    status: str
    document_id: Optional[str] = None
    processed_at: str
    file_path: Optional[str] = None


@router.post("/text", response_model=IngestionResponse)
async def ingest_text_data(
    request: IngestionRequest,
    http_request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> IngestionResponse:
    """
    Secure text data ingestion endpoint with validation.
    """
    try:
        # Check for suspicious activity
        if await ddos_protection.check_suspicious_activity(http_request):
            audit_logger.log_security_event(
                event_type=AuditEventType.SUSPICIOUS_ACTIVITY,
                details={"endpoint": "/ingestion/text", "user_id": current_user["user_id"]},
                request=http_request,
                severity="WARNING"
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests"
            )
        
        # Validate input
        if not request.source or len(request.source) > 1000:
            raise SecurityValidationError("Invalid source parameter")
        
        if not request.content_type or len(request.content_type) > 100:
            raise SecurityValidationError("Invalid content type")
        
        # Log the ingestion request
        audit_logger.log_data_operation(
            event_type=AuditEventType.DATA_CREATED,
            user_id=current_user["user_id"],
            resource="text_ingestion",
            details={"source": request.source, "content_type": request.content_type},
            request=http_request
        )
        
        # Process ingestion (placeholder implementation)
        document_id = f"doc_{datetime.utcnow().timestamp()}"
        
        return IngestionResponse(
            status="Text ingestion processed successfully",
            document_id=document_id,
            processed_at=str(datetime.utcnow()),
            file_path=None
        )
        
    except SecurityValidationError as e:
        audit_logger.log_security_event(
            event_type=AuditEventType.VALIDATION_FAILURE,
            details={"error": str(e), "endpoint": "/ingestion/text"},
            request=http_request,
            severity="WARNING"
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid input format"
        )
        
    except Exception as e:
        audit_logger.log_security_event(
            event_type=AuditEventType.ERROR_OCCURRED,
            details={"error": str(e), "endpoint": "/ingestion/text"},
            request=http_request,
            severity="ERROR"
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ingestion failed"
        )


@router.post("/file", response_model=IngestionResponse)
async def ingest_file(
    file: UploadFile = File(...),
    source: str = Form(...),
    metadata: Optional[str] = Form(None),
    http_request: Request = None,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> IngestionResponse:
    """
    Secure file ingestion endpoint with antivirus scanning.
    """
    try:
        # Check for suspicious activity
        if await ddos_protection.check_suspicious_activity(http_request):
            audit_logger.log_security_event(
                event_type=AuditEventType.SUSPICIOUS_ACTIVITY,
                details={"endpoint": "/ingestion/file", "user_id": current_user["user_id"]},
                request=http_request,
                severity="WARNING"
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests"
            )
        
        # Validate file metadata
        secure_file_meta = SecureFileUpload(
            filename=file.filename or "unknown",
            content_type=file.content_type or "application/octet-stream",
            size_bytes=0  # Will be checked during upload
        )
        
        # Log file upload start
        audit_logger.log_file_operation(
            event_type=AuditEventType.FILE_UPLOADED,
            user_id=current_user["user_id"],
            filename=file.filename,
            request=http_request
        )
        
        # Handle secure file upload with antivirus scanning
        file_path = await secure_file_handler.handle_upload(file)
        
        # Log successful upload
        audit_logger.log_file_operation(
            event_type=AuditEventType.FILE_UPLOADED,
            user_id=current_user["user_id"],
            filename=file.filename,
            file_path=file_path,
            request=http_request
        )
        
        # Process file ingestion (placeholder implementation)
        document_id = f"doc_{datetime.utcnow().timestamp()}"
        
        return IngestionResponse(
            status="File ingestion processed successfully",
            document_id=document_id,
            processed_at=str(datetime.utcnow()),
            file_path=file_path
        )
        
    except SecurityValidationError as e:
        audit_logger.log_security_event(
            event_type=AuditEventType.VALIDATION_FAILURE,
            details={"error": str(e), "endpoint": "/ingestion/file"},
            request=http_request,
            severity="WARNING"
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format or parameters"
        )
        
    except HTTPException:
        raise
        
    except Exception as e:
        audit_logger.log_security_event(
            event_type=AuditEventType.ERROR_OCCURRED,
            details={"error": str(e), "endpoint": "/ingestion/file"},
            request=http_request,
            severity="ERROR"
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File ingestion failed"
        )


@router.get("/status/{document_id}")
async def get_ingestion_status(
    document_id: str,
    http_request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get status of ingested document."""
    # Validate document ID
    if not document_id or len(document_id) > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid document ID"
        )
    
    audit_logger.log_authorization_event(
        event_type=AuditEventType.DATA_READ,
        user_id=current_user["user_id"],
        resource=f"ingestion_status:{document_id}",
        request=http_request
    )
    
    # Placeholder implementation
    return {
        "document_id": document_id,
        "status": "processed",
        "created_at": str(datetime.utcnow()),
        "processing_time_seconds": 1.5
    }


@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: str,
    http_request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, str]:
    """Delete an ingested document."""
    # Validate document ID
    if not document_id or len(document_id) > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid document ID"
        )
    
    audit_logger.log_data_operation(
        event_type=AuditEventType.DATA_DELETED,
        user_id=current_user["user_id"],
        resource=f"document:{document_id}",
        request=http_request
    )
    
    # Placeholder implementation
    return {"message": f"Document {document_id} deleted successfully"}

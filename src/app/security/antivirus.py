"""ClamAV antivirus integration for file scanning."""
import os
import tempfile
from typing import Optional

import aiofiles
import pyclamd
from fastapi import UploadFile, HTTPException, status
from loguru import logger

from app.security.secrets import secrets_manager
from app.security.validation import SecurityValidationError


class ClamAVScanner:
    """ClamAV antivirus scanner integration."""

    def __init__(self):
        self._cd = None
        self._socket_path = None

    async def initialize(self):
        """Initialize ClamAV connection."""
        try:
            self._socket_path = secrets_manager.get_clamav_socket()
            
            # Test connection to ClamAV daemon
            self._cd = pyclamd.ClamdUnixSocket(filename=self._socket_path)
            
            # Ping ClamAV to ensure it's running
            if self._cd.ping():
                logger.info(f"ClamAV scanner initialized with socket: {self._socket_path}")
                return True
            else:
                logger.error("ClamAV daemon is not responding")
                return False
                
        except Exception as e:
            logger.error(f"Failed to initialize ClamAV scanner: {e}")
            # Fallback to network socket if Unix socket fails
            try:
                self._cd = pyclamd.ClamdNetworkSocket('localhost', 3310)
                if self._cd.ping():
                    logger.info("ClamAV scanner initialized with network socket")
                    return True
            except Exception as e2:
                logger.error(f"Failed to initialize ClamAV network socket: {e2}")
            
            return False

    async def scan_file(self, file_path: str) -> tuple[bool, Optional[str]]:
        """
        Scan a file for viruses.
        
        Returns:
            tuple: (is_clean, virus_name)
        """
        if not self._cd:
            await self.initialize()
        
        if not self._cd:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Antivirus service is unavailable"
            )

        try:
            # Scan the file
            scan_result = self._cd.scan_file(file_path)
            
            if scan_result is None:
                # No virus found
                logger.info(f"File scan passed: {file_path}")
                return True, None
            else:
                # Virus found
                virus_name = list(scan_result.values())[0]
                logger.warning(f"Virus detected in {file_path}: {virus_name}")
                return False, virus_name
                
        except Exception as e:
            logger.error(f"Error scanning file {file_path}: {e}")
            # In case of scanning error, be conservative and reject the file
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="File scanning failed"
            )

    async def scan_upload(self, upload_file: UploadFile) -> tuple[bool, Optional[str]]:
        """
        Scan an uploaded file for viruses.
        
        Args:
            upload_file: FastAPI UploadFile object
            
        Returns:
            tuple: (is_clean, virus_name)
        """
        # Create temporary file for scanning
        temp_file_path = None
        try:
            # Create temporary file
            with tempfile.NamedTemporaryFile(delete=False) as temp_file:
                temp_file_path = temp_file.name
                
                # Write upload content to temp file
                async with aiofiles.open(temp_file_path, 'wb') as f:
                    content = await upload_file.read()
                    await f.write(content)
                
                # Reset file pointer for potential further processing
                await upload_file.seek(0)
            
            # Scan the temporary file
            return await self.scan_file(temp_file_path)
            
        except Exception as e:
            logger.error(f"Error during file upload scanning: {e}")
            raise SecurityValidationError("File scanning failed")
            
        finally:
            # Clean up temporary file
            if temp_file_path and os.path.exists(temp_file_path):
                try:
                    os.unlink(temp_file_path)
                except Exception as e:
                    logger.warning(f"Failed to clean up temporary file {temp_file_path}: {e}")

    async def scan_buffer(self, content: bytes, filename: str = "buffer") -> tuple[bool, Optional[str]]:
        """
        Scan file content from memory buffer.
        
        Args:
            content: File content as bytes
            filename: Optional filename for logging
            
        Returns:
            tuple: (is_clean, virus_name)
        """
        temp_file_path = None
        try:
            # Create temporary file with content
            with tempfile.NamedTemporaryFile(delete=False, suffix=f"_{filename}") as temp_file:
                temp_file_path = temp_file.name
                temp_file.write(content)
            
            # Scan the temporary file
            return await self.scan_file(temp_file_path)
            
        except Exception as e:
            logger.error(f"Error scanning buffer for {filename}: {e}")
            raise SecurityValidationError("Buffer scanning failed")
            
        finally:
            # Clean up temporary file
            if temp_file_path and os.path.exists(temp_file_path):
                try:
                    os.unlink(temp_file_path)
                except Exception as e:
                    logger.warning(f"Failed to clean up temporary file {temp_file_path}: {e}")

    def get_version(self) -> Optional[str]:
        """Get ClamAV version information."""
        if not self._cd:
            return None
        
        try:
            version = self._cd.version()
            return version
        except Exception as e:
            logger.error(f"Failed to get ClamAV version: {e}")
            return None

    def reload_database(self) -> bool:
        """Reload ClamAV virus database."""
        if not self._cd:
            return False
        
        try:
            result = self._cd.reload()
            if result:
                logger.info("ClamAV database reloaded successfully")
                return True
            else:
                logger.warning("ClamAV database reload failed")
                return False
        except Exception as e:
            logger.error(f"Error reloading ClamAV database: {e}")
            return False


# Global scanner instance
clamav_scanner = ClamAVScanner()


class SecureFileHandler:
    """Secure file handler with antivirus scanning."""

    def __init__(self, upload_dir: str = "uploads"):
        self.upload_dir = upload_dir
        self.scanner = clamav_scanner
        self._ensure_upload_dir()

    def _ensure_upload_dir(self):
        """Ensure upload directory exists."""
        os.makedirs(self.upload_dir, exist_ok=True)

    async def handle_upload(self, upload_file: UploadFile) -> str:
        """
        Handle secure file upload with antivirus scanning.
        
        Args:
            upload_file: FastAPI UploadFile object
            
        Returns:
            str: Path to the saved file
            
        Raises:
            SecurityValidationError: If file fails validation or scanning
            HTTPException: If scanning service is unavailable
        """
        # First scan the file for viruses
        is_clean, virus_name = await self.scanner.scan_upload(upload_file)
        
        if not is_clean:
            raise SecurityValidationError(
                f"File upload rejected: Virus detected ({virus_name})"
            )
        
        # Generate secure filename
        secure_filename = self._generate_secure_filename(upload_file.filename)
        file_path = os.path.join(self.upload_dir, secure_filename)
        
        # Save the file
        try:
            async with aiofiles.open(file_path, 'wb') as f:
                content = await upload_file.read()
                await f.write(content)
            
            logger.info(f"File uploaded successfully: {file_path}")
            return file_path
            
        except Exception as e:
            logger.error(f"Failed to save uploaded file: {e}")
            # Clean up if save failed
            if os.path.exists(file_path):
                os.unlink(file_path)
            raise SecurityValidationError("Failed to save uploaded file")

    def _generate_secure_filename(self, original_filename: str) -> str:
        """Generate a secure filename to prevent overwrites and injection."""
        import uuid
        import time
        
        # Extract file extension
        name, ext = os.path.splitext(original_filename)
        
        # Generate unique filename with timestamp and UUID
        timestamp = int(time.time())
        unique_id = str(uuid.uuid4())[:8]
        
        # Sanitize the original name
        safe_name = "".join(c for c in name if c.isalnum() or c in ('-', '_'))[:50]
        
        return f"{timestamp}_{unique_id}_{safe_name}{ext}"


# Global file handler instance
secure_file_handler = SecureFileHandler()